from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import main
from clerk_auth import CurrentUser, get_current_token, get_current_user
from custom_types import IngestResult
from database import get_db


PERMISSIONS = {
    "POST /upload": {"admin", "faculty"},
    "POST /ingest": {"admin", "faculty"},
    "DELETE /documents/{id}": {"admin", "faculty"},
    "POST /ask": {"admin", "faculty", "student"},
    "GET /sources": {"admin", "faculty", "student"},
    "GET /admin/users": {"admin"},
    "PUT /admin/roles/{id}": {"admin"},
    "GET /admin/logs": {"admin"},
    "POST /auth/logout": {"admin", "faculty", "student"},
}


@pytest.mark.parametrize("role", ["admin", "faculty", "student"])
def test_permission_matrix_is_explicit(role):
    expected = {
        endpoint: role in allowed
        for endpoint, allowed in PERMISSIONS.items()
    }
    assert expected["POST /ask"] is True
    assert expected["GET /admin/users"] is (role == "admin")
    assert expected["POST /upload"] is (role in {"admin", "faculty"})


def test_protected_routes_return_401_without_clerk_token():
    client = TestClient(main.app)
    assert client.get("/sources").status_code == 401
    assert client.post("/ask", json={"question": "hello"}).status_code == 401
    assert client.get("/admin/logs").status_code == 401


def test_root_forwards_clerk_callback_to_streamlit(monkeypatch):
    monkeypatch.setenv("STREAMLIT_URL", "http://127.0.0.1:8501")
    response = TestClient(main.app).get(
        "/?__clerk_handshake=abc&__clerk_status=complete",
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert response.headers["location"] == (
        "http://127.0.0.1:8501/?__clerk_handshake=abc&__clerk_status=complete"
    )


def test_root_without_clerk_callback_remains_json():
    response = TestClient(main.app).get("/", follow_redirects=False)
    assert response.status_code == 200
    assert response.json()["service"] == "RAG Institute Assistant API"


@pytest.mark.parametrize("role", ["student", "faculty"])
def test_admin_route_returns_403_for_non_admin(role):
    user = CurrentUser(f"{role}_1", role, "cs", f"{role}@example.com", {})
    main.app.dependency_overrides[get_current_user] = lambda: user
    try:
        response = TestClient(main.app).get("/admin/logs")
        assert response.status_code == 403
    finally:
        main.app.dependency_overrides.clear()


def test_student_upload_returns_403_before_file_processing():
    user = CurrentUser("student_1", "student", None, "student@example.com", {})
    main.app.dependency_overrides[get_current_user] = lambda: user
    try:
        response = TestClient(main.app).post(
            "/upload",
            files={"file": ("document.pdf", b"not a real pdf", "application/pdf")},
        )
        assert response.status_code == 403
    finally:
        main.app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("record", "expected_status"),
    [
        (None, 404),
        (SimpleNamespace(visibility="faculty", owner_id="faculty_1", department="cs"), 403),
    ],
)
def test_preview_requires_an_accessible_document_record(record, expected_status, tmp_path, monkeypatch):
    user = CurrentUser("student_1", "student", None, "student@example.com", {})
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = record
    (tmp_path / "source.pdf").write_bytes(b"a local file exists")
    monkeypatch.setattr(main, "STORAGE_DIR", str(tmp_path))
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        response = TestClient(main.app).get("/preview/source/1")
        assert response.status_code == expected_status
    finally:
        main.app.dependency_overrides.clear()


def test_ask_returns_document_and_page_citations(monkeypatch):
    user = CurrentUser("student_1", "student", None, "student@charusat.edu.in", {})
    db = MagicMock()
    store = MagicMock()
    store.search.return_value = {
        "contexts": ["Example passage"],
        "sources": ["sample"],
        "matches": [{"source_id": "sample", "page_number": 7, "text": "Example passage", "ocr_used": False}],
    }
    completion = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="Example answer [1]."))])
    llm = MagicMock()
    llm.chat.completions.create.return_value = completion
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only")
    monkeypatch.setattr(main, "embed_texts", lambda _: [[0.0] * 384])
    monkeypatch.setattr(main, "get_qdrant_storage", lambda: store)
    monkeypatch.setattr(main, "enforce_query_rate_limit", lambda *_: None)
    monkeypatch.setattr(main, "get_openrouter_models", lambda: ["test-model"])
    monkeypatch.setattr(main, "OpenAI", lambda **_: llm)
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        response = TestClient(main.app).post("/ask", json={"question": "Example?", "top_k": 5})
        assert response.status_code == 200
        result = response.json()
        assert result["answer"] == "Example answer [1]."
        assert result["citations"][0]["source_id"] == "sample"
        assert result["citations"][0]["page_number"] == 7
        assert store.search.call_args.kwargs["access_filter"] is not None
    finally:
        main.app.dependency_overrides.clear()


def test_faculty_upload_returns_processing_result(tmp_path, monkeypatch):
    user = CurrentUser("faculty_1", "faculty", "cs", "faculty@charusat.org", {})
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None
    monkeypatch.setattr(main, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(main, "write_audit", lambda *_: None)
    ingest = MagicMock(return_value=IngestResult(
        status="success", source_id="sample", chunks_ingested=2, visibility="student", department="cs"
    ))
    monkeypatch.setattr(main, "ingest_pdf_file", ingest)
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        response = TestClient(main.app).post(
            "/upload",
            files={"file": ("sample.pdf", b"test", "application/pdf")},
            data={"source_id": "sample", "visibility": "student", "department": "cs"},
        )
        assert response.status_code == 200
        result = response.json()
        assert (result["status"], result["source_id"], result["chunks_ingested"]) == ("success", "sample", 2)
        assert ingest.call_args.kwargs["replace_existing"] is False
    finally:
        main.app.dependency_overrides.clear()


@pytest.mark.parametrize("endpoint", ["/upload", "/upload-batch", "/ingest"])
def test_faculty_cannot_replace_another_users_document(endpoint, tmp_path, monkeypatch):
    user = CurrentUser("faculty_1", "faculty", "cs", "faculty@charusat.org", {})
    document = SimpleNamespace(owner_id="other_faculty", department="it", visibility="faculty")
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = document
    original = tmp_path / "sample.pdf"
    original.write_bytes(b"original document")
    process = MagicMock()
    monkeypatch.setattr(main, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(main, "ingest_pdf_file", process)
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(main.app)
        if endpoint == "/ingest":
            response = client.post(endpoint, json={"source_id": "sample", "pdf_path": str(original), "visibility": "faculty"})
        elif endpoint == "/upload-batch":
            response = client.post(endpoint, files={"files": ("sample.pdf", b"replacement", "application/pdf")}, data={"visibility": "faculty"})
        else:
            response = client.post(endpoint, files={"file": ("sample.pdf", b"replacement", "application/pdf")}, data={"source_id": "sample", "visibility": "faculty"})
        if endpoint == "/upload-batch":
            assert response.status_code == 200
            assert response.json()["details"][0]["status"] == "failed"
        else:
            assert response.status_code == 403
        assert original.read_bytes() == b"original document"
        process.assert_not_called()
    finally:
        main.app.dependency_overrides.clear()


def test_ingest_rejects_document_ids_with_path_components(tmp_path):
    user = CurrentUser("faculty_1", "faculty", "cs", "faculty@charusat.org", {})
    db = MagicMock()
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        response = TestClient(main.app).post(
            "/ingest", json={"source_id": "../outside", "pdf_path": str(tmp_path / "source.pdf")}
        )
        assert response.status_code == 400
        db.query.assert_not_called()
    finally:
        main.app.dependency_overrides.clear()


def test_faculty_cannot_replace_a_file_without_an_access_record(tmp_path, monkeypatch):
    user = CurrentUser("faculty_1", "faculty", "cs", "faculty@charusat.org", {})
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None
    original = tmp_path / "sample.pdf"
    original.write_bytes(b"original document")
    monkeypatch.setattr(main, "STORAGE_DIR", str(tmp_path))
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        response = TestClient(main.app).post(
            "/upload", files={"file": ("sample.pdf", b"replacement", "application/pdf")}
        )
        assert response.status_code == 409
        assert original.read_bytes() == b"original document"
    finally:
        main.app.dependency_overrides.clear()


@pytest.mark.parametrize("endpoint", ["/upload", "/upload-batch"])
def test_empty_faculty_upload_does_not_leave_an_unmanageable_file(endpoint, tmp_path, monkeypatch):
    user = CurrentUser("faculty_1", "faculty", "cs", "faculty@charusat.org", {})
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None
    monkeypatch.setattr(main, "STORAGE_DIR", str(tmp_path))
    monkeypatch.setattr(main, "write_audit", lambda *_: None)
    monkeypatch.setattr(main, "ingest_pdf_file", lambda **_: IngestResult(
        status="empty", source_id="sample", chunks_ingested=0, visibility="student"
    ))
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_db] = lambda: db
    try:
        files = {"files" if endpoint == "/upload-batch" else "file": ("sample.pdf", b"test", "application/pdf")}
        response = TestClient(main.app).post(endpoint, files=files, data={"visibility": "student"})
        assert response.status_code == 200
        assert not (tmp_path / "sample.pdf").exists()
    finally:
        main.app.dependency_overrides.clear()


def test_authenticated_logout_revokes_session_and_returns_success():
    user = CurrentUser(
        "student_1",
        "student",
        None,
        "student@example.com",
        {"sid": "sess_test", "exp": 4102444800},
    )
    main.app.dependency_overrides[get_current_user] = lambda: user
    main.app.dependency_overrides[get_current_token] = lambda: "test-token-for-logout"
    try:
        with patch("main.revoke_session") as revoke:
            response = TestClient(main.app).post("/auth/logout")
            revoke.assert_called_once_with("sess_test")
        assert response.status_code == 200
        assert response.json()["status"] == "logged_out"
    finally:
        main.app.dependency_overrides.clear()
