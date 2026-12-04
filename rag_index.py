"""Durable document versions and permission-scoped hybrid retrieval."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import logging
import math
from pathlib import Path
from threading import RLock
from uuid import NAMESPACE_URL, uuid4, uuid5

from qdrant_client.models import FieldCondition, Filter, MatchAny, MatchValue, PointStruct
from sqlalchemy import and_, func, or_, select, update

from data_loader import EMBEDDING_VERSION, EmbeddingUnavailable, embed_query, embed_texts, load_and_chunk_pdf_structured
from database import SessionLocal
from models_db import ChunkTerm, DocumentRecord, DocumentVersion, IndexedChunk
from rag_retrieval import query_terms, select_context, tokenize
from rbac_filters import build_access_filter
from vector_db import COLLECTION_NAME, get_qdrant_storage

logger = logging.getLogger(__name__)
_vector_lock = RLock()
MAX_ATTEMPTS = 3


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def accessible_documents(user):
    if user.role == "admin":
        return True
    ordinary = DocumentRecord.visibility.in_(("public", "student"))
    if user.role != "faculty":
        return ordinary
    same_scope = DocumentRecord.owner_id == user.id
    if user.department:
        same_scope = or_(same_scope, DocumentRecord.department == user.department)
    return or_(ordinary, and_(DocumentRecord.visibility == "faculty", same_scope))


def queue_version(db, root: Path, source: str, name: str, content: bytes, actor: str,
                  visibility: str, department: str | None, owner: str | None,
                  replace: bool = True, rebuild: bool = False) -> DocumentVersion:
    checksum = sha256(content).hexdigest()
    record = db.get(DocumentRecord, source, with_for_update=True)
    active = db.get(DocumentVersion, record.active_version_id) if record and record.active_version_id else None
    if active and not replace:
        raise FileExistsError(source)
    pending = db.query(DocumentVersion).filter(
        DocumentVersion.source_id == source,
        DocumentVersion.status.in_(("queued", "indexing")),
        DocumentVersion.checksum == checksum,
        DocumentVersion.visibility == visibility,
        DocumentVersion.department == department,
        DocumentVersion.owner_id == owner,
    ).order_by(DocumentVersion.created_at.desc()).first()
    if pending:
        return pending
    if active and not rebuild and (active.checksum, active.visibility, active.department, active.owner_id) == (
        checksum, visibility, department, owner,
    ):
        return active
    version_id = str(uuid4())
    directory = root / "versions"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{version_id}.pdf"
    with target.open("xb") as file:
        file.write(content)
    job = DocumentVersion(id=version_id, source_id=source, file_name=name, file_path=str(target),
                          checksum=checksum, uploaded_by=actor, owner_id=owner,
                          visibility=visibility, department=department)
    if record is None:
        db.add(DocumentRecord(source_id=source, file_name=name, uploaded_by=actor, owner_id=owner,
                              visibility=visibility, department=department, doc_id=source))
    db.add(job)
    try:
        db.commit()
    except Exception:
        db.rollback()
        target.unlink(missing_ok=True)
        raise
    return job


def claim_version(db, version_id: str | None = None):
    now = utcnow()
    claimable = and_(
        DocumentVersion.status.in_(("queued", "indexing")),
        or_(DocumentVersion.lease_until.is_(None), DocumentVersion.lease_until <= now),
    )
    candidates = db.query(DocumentVersion.id, DocumentVersion.attempts).filter(claimable)
    if version_id:
        candidates = candidates.filter(DocumentVersion.id == version_id)
    row = candidates.order_by(DocumentVersion.created_at).first()
    if row is None:
        return None
    token = str(uuid4())
    status = "failed" if row.attempts >= MAX_ATTEMPTS else "indexing"
    changed = db.execute(
        update(DocumentVersion).where(DocumentVersion.id == row.id, claimable).values(
            status=status, lease_token=token, attempts=row.attempts + 1,
            lease_until=now + timedelta(minutes=15),
            error="Indexing worker timed out" if status == "failed" else None,
        )
    ).rowcount
    db.commit()
    return (row.id, token) if changed and status == "indexing" else None


def index_vectors(job: DocumentVersion, rows: list[IndexedChunk], vectors: list[list[float]]):
    with _vector_lock:
        store = get_qdrant_storage()
        points = [
            PointStruct(id=row.id, vector=vector, payload={
                "version_id": job.id, "embedding_model": EMBEDDING_VERSION, "source_id": job.source_id,
                "visibility": job.visibility, "owner_id": job.owner_id, "department": job.department,
            })
            for row, vector in zip(rows, vectors, strict=True)
        ]
        for offset in range(0, len(points), 64):
            store.client.upsert(COLLECTION_NAME, points[offset:offset + 64], wait=True)


def process_version(version_id: str | None = None) -> bool:
    with SessionLocal() as db:
        claim = claim_version(db, version_id)
        if claim is None:
            return False
        version_id, token = claim
        job = db.get(DocumentVersion, version_id)
        db.expunge(job)
        db.rollback()
        try:
            chunks = load_and_chunk_pdf_structured(job.file_path)
            if not chunks:
                raise ValueError("PDF has no extractable text")
            rows = []
            postings = []
            for index, chunk in enumerate(chunks):
                chunk_id = str(uuid5(NAMESPACE_URL, f"{job.id}:{index}"))
                counts = Counter(word[:100] for word in tokenize(chunk["text"]))
                rows.append(IndexedChunk(id=chunk_id, version_id=job.id, page_number=chunk["page_number"],
                                         ocr_used=chunk["ocr_used"], text=chunk["text"], token_count=sum(counts.values())))
                postings.extend(ChunkTerm(term=term, chunk_id=chunk_id, frequency=count) for term, count in counts.items())
            model = None
            try:
                vectors = embed_texts([row.text for row in rows])
            except EmbeddingUnavailable:
                logger.warning("Published document version will use keyword search until reindexed")
            else:
                index_vectors(job, rows, vectors)
                model = EMBEDDING_VERSION
            record = db.get(DocumentRecord, job.source_id, with_for_update=True)
            claimed = db.query(DocumentVersion).filter_by(id=job.id, status="indexing", lease_token=token).first()
            if record is None or claimed is None:
                return False
            active = db.get(DocumentVersion, record.active_version_id) if record.active_version_id else None
            if active is not None and (active.created_at, active.id) > (job.created_at, job.id):
                claimed.status = "superseded"
                db.commit()
                return True
            # The SQLite claim update also obtains a write lock. Recheck the claim after acquiring it.
            updated = db.execute(update(DocumentVersion).where(
                DocumentVersion.id == job.id, DocumentVersion.lease_token == token,
                DocumentVersion.status == "indexing",
            ).values(status="ready", embedding_model=model, chunks_count=len(rows),
                     lease_until=None, lease_token=None)).rowcount
            if not updated:
                db.rollback()
                return False
            latest = select(DocumentVersion.id).where(
                DocumentVersion.id == DocumentRecord.active_version_id,
                or_(DocumentVersion.created_at > job.created_at,
                    and_(DocumentVersion.created_at == job.created_at, DocumentVersion.id > job.id)),
            ).correlate(DocumentRecord)
            published = db.execute(update(DocumentRecord).where(
                DocumentRecord.source_id == job.source_id, ~latest.exists(),
            ).values(active_version_id=job.id, file_path=job.file_path, file_name=job.file_name,
                     visibility=job.visibility, department=job.department, owner_id=job.owner_id,
                     uploaded_by=job.uploaded_by, uploaded_at=utcnow(), chunks_count=len(rows))).rowcount
            if published:
                db.add_all(rows + postings)
            else:
                db.execute(update(DocumentVersion).where(DocumentVersion.id == job.id).values(status="superseded"))
            db.commit()
            return True
        except Exception as exc:
            db.rollback()
            logger.exception("Document indexing attempt failed for version %s", job.id)
            terminal = (isinstance(exc, ValueError) and str(exc) == "PDF has no extractable text") or job.attempts >= MAX_ATTEMPTS
            db.execute(update(DocumentVersion).where(
                DocumentVersion.id == job.id, DocumentVersion.status == "indexing",
                DocumentVersion.lease_token == token,
            ).values(status="failed" if terminal else "queued", lease_token=None,
                     lease_until=utcnow() + timedelta(seconds=2 ** job.attempts),
                     error="PDF has no extractable text" if isinstance(exc, ValueError)
                     and str(exc) == "PDF has no extractable text" else "Indexing could not complete"))
            db.commit()
            return False


def bm25(db, scoped, terms, limit):
    if not terms:
        return []
    count, avg = db.query(func.count(), func.avg(scoped.c.token_count)).one()
    if not count or not avg:
        return []
    hits = db.query(ChunkTerm.term, ChunkTerm.chunk_id, ChunkTerm.frequency, scoped.c.token_count).join(
        scoped, scoped.c.id == ChunkTerm.chunk_id,
    ).filter(ChunkTerm.term.in_(terms)).all()
    df = Counter(row.term for row in hits)
    scores = defaultdict(float)
    matched_terms = defaultdict(set)
    for term, chunk, tf, length in hits:
        idf = math.log1p((count - df[term] + .5) / (df[term] + .5))
        scores[chunk] += idf * (2.2 * tf) / (tf + 1.2 * (.25 + .75 * length / avg))
        matched_terms[chunk].add(term)
    minimum = math.ceil(len(terms) / 4)
    eligible = (
        chunk for chunk, matched in matched_terms.items()
        if len(matched) >= minimum or any(term.isalnum() and any(c.isdigit() for c in term)
                                          and any(c.isalpha() for c in term) for term in matched)
    )
    return sorted(eligible, key=lambda chunk: (-scores[chunk], chunk))[:limit]


def dense_candidates(question, version_ids, user, limit):
    if not version_ids:
        return []
    try:
        vector = embed_query(question)
        filters = [
            FieldCondition(key="version_id", match=MatchAny(any=version_ids)),
            FieldCondition(key="embedding_model", match=MatchValue(value=EMBEDDING_VERSION)),
        ]
        access = build_access_filter(user)
        if access is not None:
            filters.append(access)
        with _vector_lock:
            points = get_qdrant_storage().client.query_points(
                COLLECTION_NAME, query=vector, query_filter=Filter(must=filters),
                limit=limit, score_threshold=.65, with_payload=False,
            ).points
        return [str(point.id) for point in points]
    except EmbeddingUnavailable:
        logger.info("Semantic model unavailable; using authorized BM25 retrieval")
    except Exception:
        logger.warning("Dense retrieval unavailable; using authorized BM25 retrieval", exc_info=True)
    return []


def fuse_rankings(*rankings):
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] += 1 / (60 + rank)
    return sorted(scores, key=lambda item: -scores[item])


def retrieve(question, source_id, top_k, user, *, rerank=True, dense=True):
    terms = query_terms(question)
    limit = min(40, max(12, top_k * 3))
    with SessionLocal() as db:
        documents = db.query(DocumentRecord.source_id, DocumentRecord.active_version_id, DocumentVersion.embedding_model).join(
            DocumentVersion, DocumentVersion.id == DocumentRecord.active_version_id,
        ).filter(accessible_documents(user))
        if source_id:
            documents = documents.filter(DocumentRecord.source_id == source_id)
        visible = documents.all()
        if not visible:
            return []
        versions = {row.active_version_id: row.source_id for row in visible}
        scoped = db.query(IndexedChunk.id, IndexedChunk.token_count).filter(
            IndexedChunk.version_id.in_(versions),
        ).subquery()
        lexical = bm25(db, scoped, terms, limit)
        semantic_versions = [row.active_version_id for row in visible if row.embedding_model == EMBEDDING_VERSION]
        semantic = dense_candidates(question, semantic_versions, user, limit) if dense else []
        ranking = fuse_rankings(lexical, semantic)
        if not ranking:
            return []
        rows = db.query(IndexedChunk).join(DocumentRecord, DocumentRecord.active_version_id == IndexedChunk.version_id).filter(
            IndexedChunk.id.in_(ranking), accessible_documents(user),
        ).all()
        payloads = {row.id: {"source_id": versions[row.version_id], "version_id": row.version_id,
                             "page_number": row.page_number, "ocr_used": row.ocr_used, "text": row.text}
                    for row in rows if row.version_id in versions}
        return select_context([payloads[key] for key in ranking if key in payloads], terms if rerank else (), top_k)
