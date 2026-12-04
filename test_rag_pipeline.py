import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import main
from clerk_auth import CurrentUser, get_current_user
from rag_retrieval import CONTEXT_CHAR_LIMIT, query_terms, select_context
from rbac_filters import build_access_filter
from vector_db import EMBEDDING_DIM, QdrantStorage


def test_keyword_pass_recovers_an_exact_code_without_crossing_permissions(monkeypatch):
    monkeypatch.delenv("QDRANT_URL", raising=False)
    monkeypatch.setattr(QdrantStorage, "_instance", None)
    store = QdrantStorage(db_path=":memory:")
    primary = [1.0, 0.0] + [0.0] * (EMBEDDING_DIM - 2)
    distant = [0.0, 1.0] + [0.0] * (EMBEDDING_DIM - 2)
    try:
        store.upsert_chunks("guide", ["General campus information", "CS214 requires discrete mathematics."],
                            [primary, distant])
        store.upsert_chunks("staff", ["CS214 has a private review note."], [primary], visibility="faculty",
                            department="history", owner_id="other")
        store.upsert_chunks("other-guide", ["CS214 is taught in the winter."], [primary])
        terms = query_terms("What are the prerequisites for CS214?")
        student = CurrentUser("test_student", "student", None, "student@example.com", {})
        filters = build_access_filter(student)

        dense = store.search(primary, top_k=1, source_id="guide", access_filter=filters)
        assert dense["contexts"] == ["General campus information"]

        hybrid = store.search(primary, top_k=1, source_id="guide", access_filter=filters, keywords=terms)
        contexts = select_context(hybrid["matches"], terms, top_k=1)
        assert [item["text"] for item in contexts] == ["CS214 requires discrete mathematics."]
        visible = store.search(primary, top_k=10, access_filter=filters, keywords=terms)
        assert set(visible["sources"]) == {"guide", "other-guide"}

        def unavailable(*args, **kwargs):
            raise RuntimeError("mock unavailable Qdrant")

        monkeypatch.setattr(store.client, "query_batch_points", unavailable)
        monkeypatch.setattr(store.client, "query_points", unavailable)
        store._in_memory_store = [
            {"vector": primary, "payload": {"source_id": "staff", "visibility": "faculty", "text": "Private"}}
        ]
        assert store.search(primary, access_filter=filters, keywords=terms)["matches"] == []
    finally:
        store.client.close()


def test_context_budget_deduplicates_overlapping_passages():
    duplicate = {"source_id": "handbook", "page_number": 2, "text": "Enrollment opens in August."}
    long_passages = [
        {"source_id": "handbook", "page_number": page, "text": "Admission details " * 90}
        for page in range(3, 12)
    ]
    selected = select_context([duplicate, duplicate, *long_passages], ("enrollment",), top_k=20)
    assert sum(item["page_number"] == 2 for item in selected) == 1
    assert len(main.build_context_block(selected)) <= CONTEXT_CHAR_LIMIT
    assert len(selected) < len(long_passages) + 1


def test_ask_calls_provider_once_and_skips_it_when_there_are_no_sources(monkeypatch):
    user = CurrentUser("rag_pipeline_test", "student", None, "student@example.com", {})
    monkeypatch.setitem(main.app.dependency_overrides, get_current_user, lambda: user)
    monkeypatch.setattr(main, "enforce_query_rate_limit", lambda *_: None)
    monkeypatch.setattr(main, "embed_query", lambda _: [1.0] * EMBEDDING_DIM)
    hits = [{"source_id": "guide", "page_number": 3, "ocr_used": True, "text": "CS214 requires MATH110."}]
    store = SimpleNamespace(uses_remote=False, search=lambda **kwargs: {"matches": hits})
    monkeypatch.setattr(main, "get_qdrant_storage", lambda: store)
    monkeypatch.setenv("OPENROUTER_MODEL", "example/primary:free")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    completion = AsyncMock(return_value=SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Take MATH110 first [1]."))],
    ))

    with TestClient(main.app) as client:
        main.app.state.openrouter = SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=completion),
        ))
        response = client.post("/ask", json={"question": "What does CS214 require?"})
        assert response.status_code == 200
        body = response.json()
        assert body["answer"] == "Take MATH110 first [1]."
        assert body["num_contexts"] == 1
        assert body["citations"][0]["page_number"] == 3
        assert body["citations"][0]["ocr_used"]
        assert body["sources"] == ["guide"]
        completion.assert_awaited_once()
        options = completion.await_args.kwargs
        assert options["extra_body"]["models"][0] == "example/primary:free"
        assert "[1] Source: guide (Page 3 [OCR])" in options["messages"][1]["content"]

        hits.clear()
        response = client.post("/ask", json={"question": "A missing topic"})
        assert response.status_code == 200
        assert response.json()["citations"] == []
        completion.assert_awaited_once()


def test_provider_timeout_does_not_start_more_requests():
    completion = AsyncMock(side_effect=asyncio.TimeoutError)
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=completion)))
    with pytest.raises(HTTPException) as error:
        asyncio.run(main.generate_answer(client, []))
    assert error.value.status_code == 504
    completion.assert_awaited_once()
