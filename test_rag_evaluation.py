"""Synthetic institute corpus, retrieval gates, and durable publication regressions."""
import json
from math import ceil
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import main
import rag_index
from clerk_auth import CurrentUser, get_current_user
from data_loader import EMBEDDING_VERSION, EmbeddingUnavailable
from database import Base, get_db
from models_db import DocumentRecord, DocumentVersion

FIXTURES = json.loads((Path(__file__).parent / "evals" / "institute_synthetic.json").read_text(encoding="utf-8"))
ROLES = {
    "student": CurrentUser("student", "student", None, "student@example.com", {}),
    "engineering": CurrentUser("engineer", "faculty", "engineering", "engineer@example.com", {}),
    "history": CurrentUser("historian", "faculty", "history", "history@example.com", {}),
    "admin": CurrentUser("admin", "admin", None, "admin@example.com", {}),
}


@pytest.fixture
def index(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'index.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False)
    monkeypatch.setattr(rag_index, "SessionLocal", sessions)
    documents = {}

    def load(path):
        return documents[Path(path).read_bytes()]

    def offline(_):
        raise EmbeddingUnavailable("offline fixture")

    monkeypatch.setattr(rag_index, "load_and_chunk_pdf_structured", load)
    monkeypatch.setattr(rag_index, "embed_texts", offline)

    def enqueue(source, text, *, page=1, ocr=False, role="student"):
        content = ("%PDF-fixture " + text).encode()
        documents[content] = [{"page_number": page, "text": text, "ocr_used": ocr}]
        visibility = {"student": "student", "engineering": "faculty", "admin": "admin"}[role]
        department = "engineering" if role == "engineering" else None
        with sessions() as db:
            version = rag_index.queue_version(db, tmp_path, source, f"{source}.pdf", content, "author",
                                              visibility, department, "author")
            return version.id

    yield SimpleNamespace(sessions=sessions, queue=enqueue, root=tmp_path)
    engine.dispose()


@pytest.fixture
def corpus(index):
    version = index.queue("attendance", "The obsolete minimum attendance is 70 percent.", page=1)
    assert rag_index.process_version(version)
    for page in FIXTURES["pages"]:
        version = index.queue(page["source"], page["text"], page=page["page"], ocr=page["ocr"], role=page["viewer"])
        assert rag_index.process_version(version)
    return index


def evaluate(rerank):
    total_labeled = page_hits = supported = prohibited = abstentions = total_unanswerable = 0
    timings = []
    for case in FIXTURES["cases"]:
        start = perf_counter()
        result = rag_index.retrieve(case["question"], case.get("scope"), 3, ROLES[case["viewer"]],
                                    rerank=rerank, dense=False)
        timings.append((perf_counter() - start) * 1000)
        permitted = {page["source"] for page in FIXTURES["pages"]
                     if page["viewer"] == "student" or case["viewer"] == "admin" or page["viewer"] == case["viewer"]}
        prohibited += sum(item["source_id"] not in permitted for item in result)
        if case["expected"] is None:
            abstentions += not result
            total_unanswerable += 1
            continue
        total_labeled += 1
        if not result:
            continue
        first = result[0]
        if [first["source_id"], first["page_number"]] == case["expected"]:
            page_hits += 1
            supported += case["evidence"] in first["text"] and first["ocr_used"] == case["ocr"] and bool(first["version_id"])
    return {"cases": len(timings), "top_page_accuracy": page_hits / total_labeled,
            "citation_support": supported / total_labeled, "forbidden_hits": prohibited,
            "correct_abstention": abstentions / total_unanswerable,
            "p95_ms": round(sorted(timings)[ceil(len(timings) * .95) - 1], 2)}


def test_institute_fixture_quality_and_latency(corpus):
    assert len(FIXTURES["cases"]) >= 50
    baseline = evaluate(False)
    reranked = evaluate(True)
    print(f"BM25 baseline: {baseline}; BM25 with reranking: {reranked}")
    assert reranked["top_page_accuracy"] >= max(.95, baseline["top_page_accuracy"])
    assert reranked["citation_support"] >= .95
    assert reranked["forbidden_hits"] == baseline["forbidden_hits"] == 0
    assert reranked["correct_abstention"] == 1


def test_failed_replacement_preserves_previous_citation_and_reuses_chunk_ids(index, monkeypatch):
    old = index.queue("handbook", "Scholarship threshold is 60 percent.")
    assert rag_index.process_version(old)
    new = index.queue("handbook", "Scholarship threshold is 85 percent.")
    monkeypatch.setattr(rag_index, "embed_texts", lambda texts: [[1.0] + [0.0] * 383 for _ in texts])
    calls = []

    def index_attempt(job, rows, vectors):
        calls.append([row.id for row in rows])
        if len(calls) == 1:
            raise OSError("temporary write failure")

    monkeypatch.setattr(rag_index, "index_vectors", index_attempt)
    assert not rag_index.process_version(new)
    with index.sessions() as db:
        assert db.get(DocumentRecord, "handbook").active_version_id == old
        db.get(DocumentVersion, new).lease_until = rag_index.utcnow()
        db.commit()
    assert rag_index.process_version(new)
    assert len(calls) == 2 and calls[0] == calls[1]
    assert not rag_index.process_version(new)
    with index.sessions() as db:
        assert db.get(DocumentRecord, "handbook").active_version_id == new
        assert db.get(DocumentVersion, new).embedding_model == EMBEDDING_VERSION
        assert Path(db.get(DocumentVersion, old).file_path).read_bytes().endswith(b"60 percent.")
    result = rag_index.retrieve("Scholarship threshold", "handbook", 1, ROLES["student"], dense=False)
    assert result[0]["version_id"] == new


def test_stream_returns_versioned_sources_deltas_and_timings(corpus, monkeypatch):
    monkeypatch.setenv("RAG_INDEX_WORKER", "false")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    def scoped_db():
        with corpus.sessions() as db:
            yield db

    class CompletionStream:
        def __aiter__(self):
            return self.generate()

        async def generate(self):
            for text in ("Minimum attendance is ", "80 percent. [1]"):
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text))])

        async def close(self):
            pass

    provider = AsyncMock(return_value=CompletionStream())
    monkeypatch.setitem(main.app.dependency_overrides, get_current_user, lambda: ROLES["student"])
    monkeypatch.setitem(main.app.dependency_overrides, get_db, scoped_db)
    with TestClient(main.app) as client:
        main.app.state.openrouter = SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=provider),
        ))
        response = client.post("/ask/stream", json={"question": "Minimum attendance?", "top_k": 1})
        assert response.status_code == 200
        events = [json.loads(line) for line in response.iter_lines()]
        assert [event["event"] for event in events] == ["sources", "delta", "delta", "done"]
        assert events[0]["citations"][0]["version_id"]
        assert events[-1]["answer"] == "Minimum attendance is 80 percent. [1]"
        assert provider.await_args.kwargs["stream"] is True
        assert {"auth", "retrieval", "first_token", "total"} <= main.timing_summary().keys()
        assert client.get("/admin/rag/timings").status_code == 403
        no_answer = client.post("/ask/stream", json={"question": "Unlisted kayaking?"})
        assert [json.loads(line)["event"] for line in no_answer.iter_lines()] == ["sources", "done"]
        provider.assert_awaited_once()


def test_real_pdf_upload_publishes_and_keeps_historical_pdf(index, monkeypatch):
    from io import BytesIO
    from pypdf import PdfReader
    from reportlab.pdfgen import canvas
    from data_loader import load_and_chunk_pdf_structured

    monkeypatch.setattr(rag_index, "load_and_chunk_pdf_structured", load_and_chunk_pdf_structured)
    monkeypatch.setattr(main, "STORAGE_DIR", str(index.root))
    monkeypatch.setitem(main.app.dependency_overrides, get_current_user, lambda: ROLES["admin"])

    def scoped_db():
        with index.sessions() as db:
            yield db

    def pdf(text):
        file = BytesIO()
        page = canvas.Canvas(file)
        page.drawString(30, 720, text)
        page.save()
        return file.getvalue()

    monkeypatch.setitem(main.app.dependency_overrides, get_db, scoped_db)
    client = TestClient(main.app)
    old = client.post("/upload", files={"file": ("guide.pdf", pdf("Refunds are available for 14 days."))})
    assert old.status_code == 202
    version = old.json()["version_id"]
    assert client.get("/sources").json()["sources"] == []
    assert rag_index.process_version(version)
    assert client.get("/sources").json()["sources"] == ["guide"]
    assert client.get(f"/documents/versions/{version}").json()["status"] == "ready"

    newer = client.post("/upload", files={"file": ("guide.pdf", pdf("Refunds are available for 21 days."))})
    assert newer.status_code == 202
    assert rag_index.process_version(newer.json()["version_id"])
    with index.sessions() as db:
        original_pdf = db.get(DocumentVersion, version).file_path
    assert "14 days" in PdfReader(original_pdf).pages[0].extract_text()
    assert rag_index.retrieve("Refunds available", "guide", 1, ROLES["student"], dense=False)[0]["version_id"] == newer.json()["version_id"]
    if main.pymupdf is not None:
        preview = client.get(f"/preview/guide/1?version_id={version}")
        assert preview.status_code == 200
        assert preview.content.startswith(bytes.fromhex("89504e47"))


def test_scanned_pdf_reports_page_and_ocr(tmp_path, monkeypatch):
    import data_loader

    pymupdf = pytest.importorskip("pymupdf")
    file_path = tmp_path / "scanned.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.save(file_path)
    monkeypatch.setattr(data_loader, "_HAS_PYTESSERACT", True)
    monkeypatch.setattr(data_loader, "_try_ocr_page_image", lambda _: "Scanned policy states that exams start on Monday.")
    chunks = data_loader.load_and_chunk_pdf_structured(str(file_path))
    assert chunks == [{"text": "Scanned policy states that exams start on Monday.", "page_number": 1, "ocr_used": True}]


def test_hybrid_search_excludes_foreign_and_unpublished_vectors(index, monkeypatch):
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams
    from vector_db import COLLECTION_NAME

    vector = [1.0] + [0.0] * 383
    store = QdrantClient(":memory:")
    store.create_collection(COLLECTION_NAME, vectors_config=VectorParams(size=384, distance=Distance.COSINE))
    monkeypatch.setattr(rag_index, "get_qdrant_storage", lambda: SimpleNamespace(client=store))
    monkeypatch.setattr(rag_index, "embed_texts", lambda texts: [vector for _ in texts])
    monkeypatch.setattr(rag_index, "embed_query", lambda _: vector)
    try:
        first = index.queue("guide", "Obsolete CANARY eligibility.")
        assert rag_index.process_version(first)
        active = index.queue("guide", "Current CANARY application eligibility.")
        assert rag_index.process_version(active)
        private = index.queue("internal", "Confidential CANARY eligibility.", role="admin")
        assert rag_index.process_version(private)
        result = rag_index.retrieve("CANARY eligibility", None, 5, ROLES["student"])
        assert [item["version_id"] for item in result] == [active]
        assert set(item["version_id"] for item in rag_index.retrieve("CANARY eligibility", None, 5, ROLES["admin"])) == {
            active, private,
        }
    finally:
        store.close()


def test_answer_evaluation_checks_claim_and_its_referenced_citation():
    from evals.check_answers import score_answer

    sample = FIXTURES["cases"][0]
    citation = {"source_id": "course_catalog", "page_number": 3, "index": 1, "text": sample["evidence"]}
    assert score_answer(sample, {"answer": "You must take MATH110 [1].", "citations": [citation]})
    assert not score_answer(sample, {"answer": "You must take MATH999 [1].", "citations": [citation]})
    assert not score_answer(sample, {"answer": "You must take MATH110 [2].", "citations": [citation]})
