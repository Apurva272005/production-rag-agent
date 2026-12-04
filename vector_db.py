import logging
import os
import uuid
from typing import List, Dict, Any, Optional, Union
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    MatchText,
    MatchAny,
    PayloadSchemaType,
    TextIndexParams,
    TokenizerType,
)

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

COLLECTION_NAME = "rag_documents"
EMBEDDING_DIM = 384  # Matches BAAI/bge-small-en-v1.5 output dimension
UPSERT_BATCH_SIZE = 50
logger = logging.getLogger(__name__)


class QdrantStorage:
    _instance: Optional["QdrantStorage"] = None

    def __new__(cls, *args, **kwargs):
        db_path = kwargs.get("db_path") or os.getenv("QDRANT_LOCAL_PATH", "./qdrant_db")
        if cls._instance is None:
            cls._instance = super(QdrantStorage, cls).__new__(cls)

            qdrant_url = os.getenv("QDRANT_URL")
            qdrant_api_key = os.getenv("QDRANT_API_KEY")

            cls._instance.uses_remote = bool(qdrant_url and qdrant_api_key and qdrant_api_key.strip())
            if cls._instance.uses_remote:
                cls._instance.client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key, timeout=60)
            else:
                cls._instance.client = QdrantClient(path=db_path, force_disable_check_same_thread=True)

            cls._instance._ensure_collection()
        return cls._instance

    def _ensure_collection(self):
        try:
            collections = self.client.get_collections().collections
            exists = any(c.name == COLLECTION_NAME for c in collections)
            if not exists:
                self.client.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
                )
            try:
                self.client.create_payload_index(
                    collection_name=COLLECTION_NAME,
                    field_name="source_id",
                    field_schema=PayloadSchemaType.KEYWORD,
                )
                self.client.create_payload_index(
                    collection_name=COLLECTION_NAME,
                    field_name="visibility",
                    field_schema=PayloadSchemaType.KEYWORD,
                )
                for field_name in ("owner_id", "department", "doc_id", "version_id", "embedding_model"):
                    self.client.create_payload_index(
                        collection_name=COLLECTION_NAME,
                        field_name=field_name,
                        field_schema=PayloadSchemaType.KEYWORD,
                    )
                if self.uses_remote:
                    self.client.create_payload_index(
                        collection_name=COLLECTION_NAME,
                        field_name="text",
                        field_schema=TextIndexParams(type="text", tokenizer=TokenizerType.WORD, lowercase=True),
                    )
            except Exception:
                pass
        except Exception:
            pass

    def delete_source(self, source_id: str) -> None:
        if not source_id:
            return
        try:
            self.client.delete(
                collection_name=COLLECTION_NAME,
                points_selector=Filter(
                    must=[FieldCondition(key="source_id", match=MatchValue(value=source_id))]
                ),
            )
        except Exception:
            pass

    def list_sources(self, visibility: Optional[str] = None, access_filter: Optional[Filter] = None) -> List[str]:
        try:
            filters = []
            if visibility:
                filters.append(FieldCondition(key="visibility", match=MatchValue(value=visibility)))
            if access_filter:
                filters.append(access_filter)
            scroll_filter = Filter(must=filters) if filters else None
            scroll_res, _ = self.client.scroll(
                collection_name=COLLECTION_NAME,
                scroll_filter=scroll_filter,
                limit=500,
                with_payload=["source_id", "visibility"] if visibility else ["source_id"],
                with_vectors=False,
            )
            sources = set()
            for point in scroll_res:
                if point.payload and "source_id" in point.payload:
                    if visibility and point.payload.get("visibility") != visibility:
                        continue
                    sources.add(point.payload["source_id"])
            return sorted(list(sources))
        except Exception:
            if access_filter is None and hasattr(self, "_in_memory_store"):
                sources = set()
                for item in self._in_memory_store:
                    p = item.get("payload", {})
                    if visibility and p.get("visibility") != visibility:
                        continue
                    if "source_id" in p:
                        sources.add(p["source_id"])
                return sorted(list(sources))
            return []

    def upsert_chunks(
        self,
        source_id: str,
        chunks: List[Union[str, Dict[str, Any]]],
        vectors: List[List[float]],
        visibility: str = "public",
        owner_id: Optional[str] = None,
        department: Optional[str] = None,
        doc_id: Optional[str] = None,
    ) -> int:
        if not chunks or not vectors:
            return 0
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")

        points = []
        for chunk_item, vector in zip(chunks, vectors):
            point_id = str(uuid.uuid4())
            if isinstance(chunk_item, dict):
                text = chunk_item.get("text", "")
                page_number = chunk_item.get("page_number", 1)
                ocr_used = chunk_item.get("ocr_used", False)
            else:
                text = str(chunk_item)
                page_number = 1
                ocr_used = False

            payload = {
                "text": text,
                "source_id": source_id,
                "visibility": visibility,
                "owner_id": owner_id,
                "department": department,
                "doc_id": doc_id or source_id,
                "page_number": page_number,
                "ocr_used": ocr_used,
            }

            points.append(
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            )

        total_upserted = 0
        for i in range(0, len(points), UPSERT_BATCH_SIZE):
            batch = points[i : i + UPSERT_BATCH_SIZE]
            if hasattr(self.client, "upsert"):
                try:
                    self.client.upsert(collection_name=COLLECTION_NAME, points=batch)
                    total_upserted += len(batch)
                except Exception:
                    # In-memory fallback
                    if not hasattr(self, "_in_memory_store"):
                        self._in_memory_store = []
                    for p in batch:
                        self._in_memory_store.append({"id": p.id, "vector": p.vector, "payload": p.payload})
                    total_upserted += len(batch)
            else:
                if not hasattr(self, "_in_memory_store"):
                    self._in_memory_store = []
                for p in batch:
                    self._in_memory_store.append({"id": p.id, "vector": p.vector, "payload": p.payload})
                total_upserted += len(batch)

        return total_upserted

    def search(
        self,
        query_vector: List[float],
        top_k: int = 5,
        source_id: Optional[str] = None,
        visibility: Optional[str] = None,
        access_filter: Optional[Filter] = None,
        keywords: tuple[str, ...] = (),
    ) -> Dict[str, Any]:
        filter_conditions = []
        if source_id and source_id.strip() and source_id.strip() != "All documents":
            filter_conditions.append(FieldCondition(key="source_id", match=MatchValue(value=source_id.strip())))
        if visibility:
            filter_conditions.append(FieldCondition(key="visibility", match=MatchValue(value=visibility.strip())))
        if access_filter is not None:
            filter_conditions.append(access_filter)
        query_filter = Filter(must=filter_conditions) if filter_conditions else None

        points = self._search_points(query_vector, top_k, query_filter, keywords)
        if points is not None:
            return self._search_result(point.payload for point in points if point.payload)

        # The legacy Python fallback cannot enforce a Qdrant access filter.
        if access_filter is not None:
            return self._search_result(())
        if not hasattr(self, "_in_memory_store") or not self._in_memory_store:
            return self._search_result(())

        def _cosine(a, b):
            import math
            dot = sum(x * y for x, y in zip(a, b))
            na = math.sqrt(sum(x * x for x in a))
            nb = math.sqrt(sum(y * y for y in b))
            if na == 0 or nb == 0:
                return 0.0
            return dot / (na * nb)

        scored = []
        for item in self._in_memory_store:
            payload = item.get("payload", {})
            matched_source = payload.get("source_id")
            matched_vis = payload.get("visibility", "public")

            if source_id and source_id.strip() and source_id.strip() != "All documents":
                if matched_source != source_id.strip():
                    continue
            if visibility and matched_vis != visibility:
                continue

            vec = item.get("vector")
            score = _cosine(query_vector, vec)
            scored.append((score, item))

        scored.sort(key=lambda x: x[0], reverse=True)
        return self._search_result(item["payload"] for _, item in scored[:top_k])

    def _search_points(self, query_vector, limit, query_filter, keywords):
        if keywords:
            # Local Qdrant matches substrings with case sensitivity.
            variants = keywords if self.uses_remote else tuple(dict.fromkeys(
                variant for keyword in keywords for variant in (keyword, keyword.title(), keyword.upper())
            ))
            keyword_filter = Filter(
                must=[query_filter] if query_filter is not None else None,
                should=[FieldCondition(key="text", match=MatchText(text=word)) for word in variants],
            )
            combined = self._batch_search(query_vector, limit, query_filter, keyword_filter)
            if combined is not None:
                return combined

        if hasattr(self.client, "query_points"):
            try:
                return self.client.query_points(
                    collection_name=COLLECTION_NAME,
                    query=query_vector,
                    query_filter=query_filter,
                    limit=limit,
                    with_payload=True,
                ).points
            except Exception:
                logger.warning("Qdrant vector query failed", exc_info=True)

        if hasattr(self.client, "search"):
            try:
                return self.client.search(
                    collection_name=COLLECTION_NAME,
                    query_vector=query_vector,
                    query_filter=query_filter,
                    limit=limit,
                )
            except Exception:
                logger.warning("Qdrant legacy vector query failed", exc_info=True)
        return None

    def _batch_search(self, query_vector, limit, query_filter, keyword_filter):
        filters = (query_filter, keyword_filter)
        try:
            if hasattr(self.client, "query_batch_points"):
                from qdrant_client.models import QueryRequest

                responses = self.client.query_batch_points(
                    collection_name=COLLECTION_NAME,
                    requests=[QueryRequest(query=query_vector, filter=scope, limit=limit, with_payload=True)
                              for scope in filters],
                )
                groups = [response.points for response in responses]
            elif hasattr(self.client, "search_batch"):
                from qdrant_client.models import SearchRequest

                groups = self.client.search_batch(
                    collection_name=COLLECTION_NAME,
                    requests=[SearchRequest(vector=query_vector, filter=scope, limit=limit, with_payload=True)
                              for scope in filters],
                )
            else:
                return None
            return list({point.id: point for group in groups for point in group}.values())
        except Exception:
            logger.debug("Qdrant batch retrieval unavailable; using vector search", exc_info=True)
            return None

    @staticmethod
    def _search_result(payloads):
        matches = [
            {
                "source_id": payload.get("source_id") or "unknown",
                "text": payload["text"],
                "page_number": payload.get("page_number", 1),
                "ocr_used": payload.get("ocr_used", False),
                "visibility": payload.get("visibility", "public"),
                "owner_id": payload.get("owner_id"),
                "department": payload.get("department"),
            }
            for payload in payloads if payload.get("text")
        ]
        return {
            "contexts": [match["text"] for match in matches],
            "sources": list(dict.fromkeys(match["source_id"] for match in matches)),
            "matches": matches,
        }


def get_qdrant_storage() -> QdrantStorage:
    return QdrantStorage()
