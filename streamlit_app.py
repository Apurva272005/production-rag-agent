from __future__ import annotations

import html
import json
import logging
import os
import time
from pathlib import Path
from urllib.parse import quote, urlencode

import requests
import streamlit as st
from dotenv import load_dotenv

from ui_components import initials, inject_styles, page_header, role_badge, stat_card, workspace_brand


load_dotenv(dotenv_path=Path(__file__).with_name(".env"))
FASTAPI_BASE_URL = os.getenv("FASTAPI_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
CLERK_SIGN_IN_URL = f"{FASTAPI_BASE_URL}/auth/clerk"
MEMBERSHIP_DENIED_MESSAGE = "You are not a CHARUSAT Member"
logger = logging.getLogger("streamlit_auth")

SESSION_STATE_DEFAULTS = {
    "token": None,
    "user": None,
    "user_email": None,
    "user_role": None,
    "user_department": None,
    "error_message": None,
    "auth_action": None,
    "active_view": "Ask",
    "chat_history": [],
    "indexing_jobs": {},
}
AUTH_STATE_KEYS = ("token", "user", "user_email", "user_role", "user_department", "error_message", "auth_action")


def init_session_state() -> None:
    for key, default in SESSION_STATE_DEFAULTS.items():
        st.session_state.setdefault(key, default)


st.set_page_config(page_title="RAG Institute Assistant", page_icon=":material/auto_stories:", layout="wide")
init_session_state()
inject_styles()


def get_auth_headers() -> dict[str, str]:
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def clear_auth_state() -> None:
    for key in AUTH_STATE_KEYS:
        st.session_state[key] = SESSION_STATE_DEFAULTS[key]
    st.session_state["chat_history"] = []
    st.session_state["indexing_jobs"] = {}
    st.query_params.clear()


def parse_detail(response: requests.Response) -> tuple[str | None, str | None]:
    try:
        detail = response.json().get("detail", {})
    except ValueError:
        return None, None
    if isinstance(detail, dict):
        return detail.get("message"), detail.get("reason")
    return str(detail), None


def load_clerk_session() -> bool:
    token = st.session_state.get("token")
    if not token:
        token = st.query_params.get("clerk_token")
        if token:
            st.session_state["token"] = token
            st.query_params.clear()
    if not st.session_state.get("token"):
        return False
    try:
        response = requests.get(
            f"{FASTAPI_BASE_URL}/auth/me",
            params={"include_sources": "true"},
            headers=get_auth_headers(), timeout=10,
        )
        if response.status_code == 200:
            profile = response.json()
            st.session_state["user"] = profile
            st.session_state["user_email"] = profile.get("email") or profile.get("id")
            st.session_state["user_role"] = profile.get("role", "student")
            st.session_state["user_department"] = profile.get("department")
            st.session_state["error_message"] = None
            return True
        _, reason = parse_detail(response)
        clear_auth_state()
        st.session_state["auth_action"] = "membership_denied" if reason == "domain_not_allowed" else "auth_error"
        if response.status_code == 401 and reason == "session_invalid":
            st.session_state["error_message"] = "Your session expired. Please sign in again."
        elif response.status_code == 403 and reason == "domain_not_allowed":
            st.session_state["error_message"] = MEMBERSHIP_DENIED_MESSAGE
        elif reason in {"email_unverified", "no_email"}:
            st.session_state["error_message"] = "Verify your institute email in Clerk, then sign in again."
        elif response.status_code == 503:
            st.session_state["error_message"] = "Service unavailable, please try again."
        else:
            st.session_state["error_message"] = "Your session is invalid. Please sign in again."
    except requests.RequestException as exc:
        logger.exception("Streamlit could not reach FastAPI at %s: %s: %s", FASTAPI_BASE_URL, type(exc).__name__, str(exc))
        clear_auth_state()
        st.session_state["auth_action"] = "auth_error"
        st.session_state["error_message"] = f"Backend not reachable at {FASTAPI_BASE_URL}. Start FastAPI and try again."
    return False


def forward_clerk_callback() -> bool:
    callback_params = [(key, value) for key, value in st.query_params.items() if key.startswith("__clerk") or key.startswith("_clerk")]
    if not callback_params:
        return False
    callback_url = f"{FASTAPI_BASE_URL}/auth/clerk?{urlencode(callback_params)}"
    st.html(f"<script>window.top.location.replace({json.dumps(callback_url)});</script>", unsafe_allow_javascript=True)
    st.info("Completing secure sign-in...")
    return True


def logout_user(switch_account: bool = False) -> None:
    token = st.session_state.get("token")
    if token:
        try:
            requests.post(f"{FASTAPI_BASE_URL}/auth/logout", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        except requests.RequestException:
            logger.exception("Logout request failed")
    clear_auth_state()
    st.session_state["auth_action"] = "switch" if switch_account else "logout"
    st.rerun()


def login_view() -> None:
    message = st.session_state.get("error_message")
    fresh_session = st.session_state.get("auth_action") is not None
    sign_in_url = f"{CLERK_SIGN_IN_URL}?force=1" if fresh_session else CLERK_SIGN_IN_URL
    with st.container(key="sign_in"):
        details, artwork = st.columns([5, 6], gap="large", vertical_alignment="center")
        with details:
            workspace_brand()
            st.html(
                '<div class="sign-in-copy">'
                '<div class="eyebrow">Campus knowledge base</div>'
                '<h1>RAG Institute<br>Assistant<span>.</span></h1>'
                '<p>Ask about courses, admissions, and institute policies. Follow each citation back to the page it came from.</p>'
                '</div>'
            )
            if message:
                st.error(message)
            st.link_button("Continue with Clerk", sign_in_url, type="primary",
                           icon=":material/lock:", width="stretch")
            st.caption("First time here? You can create an account with your CHARUSAT email.")
        with artwork:
            st.html(
                '<div class="sign-in-art">'
                '<div class="art-label">CHARUSAT <span></span> KNOWLEDGE PORTAL</div>'
                '<div class="art-note"><strong>Answers with sources</strong>'
                '<span>Explore the original pages behind each response.</span></div>'
                '</div>'
            )


def render_sidebar() -> str:
    role = st.session_state.get("user_role") or "student"
    email = st.session_state.get("user_email") or "Unknown user"
    name = email.split("@", 1)[0].replace(".", " ").replace("_", " ").title()
    with st.sidebar:
        workspace_brand()
        choices = ["Ask"] + (["Documents"] if role in {"faculty", "admin"} else []) + (["Admin"] if role == "admin" else [])
        if st.session_state.get("active_view") not in choices:
            st.session_state["active_view"] = "Ask"
        labels = {"Ask": "Ask assistant", "Documents": "Documents", "Admin": "Administration"}
        with st.container(key="workspace_nav"):
            selected = st.radio("Workspace", choices, key="active_view", format_func=labels.__getitem__)
        with st.container(key="workspace_account"):
            st.html(
                f'<div class="profile-card"><span class="profile-avatar">{html.escape(initials(email))}</span>'
                f'<div><div class="profile-name">{html.escape(name)}</div>'
                f'<div class="profile-email">{html.escape(email)}</div>{role_badge(role)}</div></div>'
            )
            if st.button("Sign out", icon=":material/logout:", width="stretch"):
                logout_user()
    return selected


def request_sources() -> list[str]:
    try:
        response = requests.get(f"{FASTAPI_BASE_URL}/sources", headers=get_auth_headers(), timeout=10)
        if response.status_code == 200:
            return ["All documents", *response.json().get("sources", [])]
    except requests.RequestException as exc:
        logger.exception("Failed to load sources: %s", exc)
    return ["All documents"]


def documents_view() -> None:
    role = st.session_state.get("user_role") or "student"
    page_header("Document library", "Manage documents", "Upload institute PDFs and set who can access them.")
    with st.container(border=True, key="document_upload"):
        st.subheader("Add documents")
        ingest_mode = st.segmented_control("Ingestion mode", ["Single document", "Batch documents"], default="Single document")
        visibility_options = ["public", "student", "faculty"] + (["admin"] if role == "admin" else [])
        col_a, col_b = st.columns(2)
        with col_a:
            visibility = st.selectbox("Visibility", visibility_options, format_func=lambda value: {"public": "Public · everyone", "student": "Student · students and above", "faculty": "Faculty · scoped access", "admin": "Admin · administrators only"}[value])
        with col_b:
            department = st.text_input("Department", value=st.session_state.get("user_department") or "", disabled=role == "faculty")
        if ingest_mode == "Single document":
            uploaded = st.file_uploader("Drop a PDF here or browse", type=["pdf"], key="single_pdf")
            source_id = st.text_input("Document identifier", value=os.path.splitext(uploaded.name)[0] if uploaded else "", placeholder="e.g. ai_syllabus_2026")
            if st.button("Ingest document", icon=":material/upload_file:", type="primary", disabled=not (uploaded and source_id)):
                with st.status("Processing document...", expanded=False) as status_box:
                    try:
                        response = requests.post(f"{FASTAPI_BASE_URL}/upload", files={"file": (uploaded.name, uploaded.getvalue(), "application/pdf")}, data={"source_id": source_id, "visibility": visibility, "department": department, "replace_existing": "true"}, headers=get_auth_headers(), timeout=600)
                        if response.status_code in {200, 202}:
                            result = response.json()
                            track_indexing_jobs([result])
                            status_box.update(label="Upload accepted", state="complete")
                            st.toast("Document submitted for indexing")
                        else:
                            status_box.update(label="Ingestion failed", state="error")
                            st.error(response.text)
                    except requests.RequestException as exc:
                        status_box.update(label="Backend unavailable", state="error")
                        st.error(f"Upload failed: {exc}")
        else:
            uploaded_files = st.file_uploader("Drop PDFs here or browse", type=["pdf"], accept_multiple_files=True, key="batch_pdf")
            if st.button("Ingest selected documents", icon=":material/queue_play_next:", type="primary", disabled=not uploaded_files):
                progress = st.progress(0, text="Preparing batch...")
                try:
                    response = requests.post(f"{FASTAPI_BASE_URL}/upload-batch", files=[("files", (file.name, file.getvalue(), "application/pdf")) for file in uploaded_files], data={"visibility": visibility, "department": department, "replace_existing": "true"}, headers=get_auth_headers(), timeout=900)
                    progress.empty()
                    if response.status_code in {200, 202}:
                        results = response.json().get("details", [])
                        track_indexing_jobs(results)
                        for result in results:
                            if result.get("error"):
                                st.error(f"{result.get('source_id')}: {result['error']}")
                    else:
                        st.error(response.text)
                except requests.RequestException as exc:
                    progress.empty()
                    st.error(f"Batch upload failed: {exc}")
    show_indexing_jobs()
    with st.container(border=True, key="document_library"):
        st.subheader("Available documents")
        sources = request_sources()[1:]
        if sources:
            st.dataframe([{"Document": source, "Status": "Ready", "Access": "Role-filtered"} for source in sources], hide_index=True, width="stretch")
            selected = st.selectbox("Select a document to delete", sources, key="delete_source")
            confirm = st.checkbox("I understand this permanently removes the document", key="confirm_delete")
            if st.button("Delete selected document", icon=":material/delete:", disabled=not confirm):
                response = requests.delete(f"{FASTAPI_BASE_URL}/documents/{selected}", headers=get_auth_headers(), timeout=60)
                if response.status_code == 200:
                    st.toast("Document deleted", icon="✅")
                    st.rerun()
                else:
                    st.error(response.text)
        else:
            st.markdown('<div class="empty-state">No documents are visible to your role yet.</div>', unsafe_allow_html=True)


def track_indexing_jobs(results):
    jobs = st.session_state["indexing_jobs"]
    for result in results:
        if result.get("version_id"):
            jobs[result["version_id"]] = result


@st.fragment(run_every=3)
def show_indexing_jobs():
    jobs = st.session_state["indexing_jobs"]
    if not jobs:
        return
    with st.container(border=True):
        st.subheader("Indexing activity")
        for version_id, current in list(jobs.items()):
            if current["status"] in {"queued", "indexing"}:
                try:
                    response = requests.get(f"{FASTAPI_BASE_URL}/documents/versions/{version_id}",
                                            headers=get_auth_headers(), timeout=8)
                    if response.status_code == 200:
                        jobs[version_id] = response.json()
                        if jobs[version_id]["status"] == "ready":
                            st.rerun()
                    elif response.status_code == 404:
                        jobs.pop(version_id, None)
                        continue
                    else:
                        handle_workspace_auth_failure(response)
                except requests.RequestException:
                    pass
            result = jobs[version_id]
            status = result["status"].capitalize()
            if result.get("indexing_mode") == "keyword_only":
                status += " · Keyword search"
            st.write(f"{result['source_id']} · {status}")
            if result.get("error"):
                st.caption(result["error"])


SUGGESTIONS = (
    ("Admission process", "Explain the admission process", ":material/school:"),
    ("Course prerequisites", "What are the prerequisites for this course?", ":material/checklist:"),
    ("Learning outcomes", "What are the key learning outcomes?", ":material/track_changes:"),
    ("Summarize a chapter", "Summarize the error analysis chapter", ":material/description:"),
)


def ask_view() -> None:
    with st.container(key="ask_intro"):
        page_header("Knowledge workspace", "Ask your documents",
                    "Search institute documents and open the cited pages behind each answer.")
    profile = st.session_state.get("user") or {}
    sources = ["All documents", *profile["sources"]] if "sources" in profile else request_sources()
    ask_workspace(sources)


@st.fragment
def ask_workspace(sources: list[str]) -> None:
    with st.container(key="retrieval_settings", border=True):
        scope, settings = st.columns([3, 1.3], gap="medium", vertical_alignment="bottom")
        with scope:
            selected_source = st.selectbox("Document scope", sources)
        with settings:
            with st.popover("Search settings", icon=":material/tune:", width="stretch"):
                top_k = st.slider("Context chunks", 1, 15, 5, help="Maximum number of excerpts to retrieve.")
                if st.button("Refresh documents", icon=":material/refresh:"):
                    st.rerun()

    history = st.session_state["chat_history"]
    conversation = st.container(key="conversation")
    with st.container(key="question_composer", border=True):
        starters = st.empty()
        if not history:
            with starters.container():
                st.html('<div class="eyebrow starter-label">Try a question</div>')
                with st.container(key="question_starters"):
                    for offset in (0, 2):
                        for column, (label, prompt, icon) in zip(st.columns(2), SUGGESTIONS[offset:offset + 2]):
                            with column:
                                st.button(label, icon=icon, width="stretch", on_click=fill_question, args=(prompt,))
        with st.form("ask_form", clear_on_submit=True, border=False):
            question = st.text_input("Your question", key="question_input",
                                     placeholder="Ask about your institute documents…")
            submitted = st.form_submit_button("Ask assistant", icon=":material/send:", type="primary")

    with conversation:
        for index, message in enumerate(history):
            render_message(index, message)
        if submitted and question.strip():
            answer = submit_question(question.strip(), selected_source, top_k)
            if answer is not None:
                history.extend(({"role": "user", "content": question.strip()}, answer))
                starters.empty()
                render_message(len(history) - 1, answer)


def fill_question(question: str) -> None:
    st.session_state["question_input"] = question


def handle_workspace_auth_failure(response: requests.Response) -> None:
    _, reason = parse_detail(response)
    if response.status_code == 401:
        message = "Your session expired. Continue with Clerk to sign in again."
    elif response.status_code == 403 and reason == "domain_not_allowed":
        message = MEMBERSHIP_DENIED_MESSAGE
    elif response.status_code == 403 and reason in {"email_unverified", "no_email"}:
        message = "Verify your institute email in Clerk, then sign in again."
    else:
        return
    clear_auth_state()
    st.session_state["auth_action"] = "auth_error"
    st.session_state["error_message"] = message
    st.rerun()


def submit_question(question: str, selected_source: str, top_k: int) -> dict | None:
    source_id = selected_source if selected_source != "All documents" else None
    with st.chat_message("user"):
        st.markdown(question)
    pending = st.empty()
    pending.info("Searching documents…")
    answer_slot = st.empty()
    state = {"citations": [], "answer": None, "error": None}

    def chunks(response):
        for line in response.iter_lines(chunk_size=64, decode_unicode=True):
            if not line:
                continue
            event = json.loads(line)
            if event["event"] == "sources":
                state["citations"] = event["citations"]
                pending.info("Generating answer…")
            elif event["event"] == "delta":
                pending.empty()
                yield event["text"]
            elif event["event"] == "done":
                state["answer"] = event["answer"]
                return
            elif event["event"] == "error":
                state["error"] = event["message"]
                return

    try:
        with requests.post(f"{FASTAPI_BASE_URL}/ask/stream",
                           json={"question": question, "top_k": top_k, "source_id": source_id},
                           headers=get_auth_headers(), timeout=(8, 90), stream=True) as response:
            if response.status_code != 200:
                handle_workspace_auth_failure(response)
                message, _ = parse_detail(response)
                pending.error(message or "Answer generation failed. Try again shortly.")
                return None
            response.encoding = "utf-8"
            with answer_slot.chat_message("assistant"):
                st.write_stream(chunks(response))
    except (requests.RequestException, ValueError):
        state["error"] = "The answer connection was interrupted. Try again shortly."
    answer_slot.empty()
    if state["answer"] is None:
        pending.error(state["error"] or "The answer stream ended early. Try again shortly.")
        return None
    pending.empty()
    return {"role": "assistant", "content": state["answer"], "citations": state["citations"],
            "question": question, "source_id": source_id}


def render_message(index: int, message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["role"] != "assistant":
            return

        citations = message.get("citations", [])
        excerpt_label = "excerpt" if len(citations) == 1 else "excerpts"
        with st.expander(f"Sources · {len(citations)} {excerpt_label}", icon=":material/library_books:"):
            if not citations:
                st.caption("No source excerpts were returned.")
            for citation_index, cite in enumerate(citations):
                source, page = cite.get("source_id", "unknown"), cite.get("page_number", 1)
                extraction = "OCR extracted" if cite.get("ocr_used") else "Native text"
                st.html(
                    f'<div class="source-card"><div class="source-title">{html.escape(str(source))}</div>'
                    f'<div class="source-meta">Page {html.escape(str(page))} · {extraction}</div>'
                    f'<p>{html.escape(str(cite.get("text", ""))[:350])}</p></div>'
                )
                if st.button("Preview page", key=f"preview_{index}_{citation_index}", icon=":material/preview:"):
                    try:
                        preview = requests.get(
                            f"{FASTAPI_BASE_URL}/preview/{quote(str(source), safe='')}/{page}",
                            headers=get_auth_headers(), timeout=20,
                            params={"version_id": cite["version_id"]} if cite.get("version_id") else None,
                        )
                        if preview.status_code == 200:
                            st.image(preview.content, caption=f"{source} · page {page}", width="stretch")
                        else:
                            handle_workspace_auth_failure(preview)
                            st.error(preview.text)
                    except requests.RequestException as exc:
                        st.error(f"Preview unavailable: {exc}")

        copy, export = st.columns(2)
        with copy:
            with st.popover("Copy answer", icon=":material/content_copy:", width="stretch"):
                st.code(message["content"], language=None, wrap_lines=True)
        with export:
            export_action = st.empty()
            if "pdf" not in message and export_action.button(
                "Export PDF", key=f"export_{index}", icon=":material/picture_as_pdf:", width="stretch",
            ):
                try:
                    response = requests.post(
                        f"{FASTAPI_BASE_URL}/export",
                        json={"question": message.get("question", ""), "answer": message["content"],
                              "citations": citations, "source_id": message.get("source_id") or "All documents"},
                        headers=get_auth_headers(), timeout=30,
                    )
                    if response.status_code == 200:
                        message["pdf"] = response.content
                    else:
                        handle_workspace_auth_failure(response)
                        st.error(response.text)
                except requests.RequestException as exc:
                    st.error(f"Export unavailable: {exc}")
            if "pdf" in message:
                export_action.download_button(
                    "Download PDF", message["pdf"], file_name=f"rag_answer_{int(time.time())}.pdf",
                    mime="application/pdf", icon=":material/download:", key=f"download_{index}",
                    on_click="ignore", width="stretch",
                )


def admin_view() -> None:
    page_header("Access & activity", "Administration", "Review workspace usage, manage Clerk roles, and browse audit logs.")
    try:
        dashboard = requests.get(f"{FASTAPI_BASE_URL}/admin/dashboard", headers=get_auth_headers(), timeout=15)
        users_response = requests.get(f"{FASTAPI_BASE_URL}/admin/users", headers=get_auth_headers(), timeout=15)
        logs_response = requests.get(f"{FASTAPI_BASE_URL}/admin/logs", headers=get_auth_headers(), timeout=15)
        stats = dashboard.json() if dashboard.status_code == 200 else {}
        summary = stats.get("summary", {})
        metrics = st.columns(3)
        for column, (label, key, icon) in zip(metrics, (
            ("Registered users", "total_users", "◎"),
            ("Documents", "total_documents", "▤"),
            ("Queries", "total_queries", "◈"),
        )):
            with column:
                stat_card(label, summary.get(key, 0), icon)
        users = users_response.json() if users_response.status_code == 200 else []
        logs = logs_response.json() if logs_response.status_code == 200 else []
        tab_users, tab_roles, tab_logs = st.tabs(["Users", "Roles", "Logs"])
        with tab_users:
            search = st.text_input("Search users", placeholder="Search by email or user ID")
            filtered = [user for user in users if not search or search.lower() in json.dumps(user).lower()]
            st.dataframe([{"Email": user.get("email") or "Unknown", "User ID": user.get("id"), "Role": (user.get("public_metadata") or {}).get("role", "student")} for user in filtered], hide_index=True, width="stretch")
        with tab_roles:
            if users:
                selected_user = st.selectbox("User", users, format_func=lambda user: user.get("email") or user.get("id", "Unknown"))
                metadata = selected_user.get("public_metadata") or {}
                new_role = st.selectbox("Role", ["student", "faculty", "admin"], index=["student", "faculty", "admin"].index(metadata.get("role", "student")))
                new_department = st.text_input("Department", value=metadata.get("department", ""))
                if st.button("Save role", icon=":material/save:", type="primary"):
                    response = requests.put(f"{FASTAPI_BASE_URL}/admin/roles/{selected_user.get('id')}", json={"role": new_role, "department": new_department or None}, headers=get_auth_headers(), timeout=30)
                    if response.status_code == 200:
                        st.toast("Role updated", icon="✅")
                        st.rerun()
                    else:
                        st.error(response.text)
            else:
                st.info("No users returned from Clerk.")
        with tab_logs:
            st.dataframe(logs, hide_index=True, width="stretch") if logs else st.markdown('<div class="empty-state">No audit events yet.</div>', unsafe_allow_html=True)
    except requests.RequestException as exc:
        logger.exception("Admin dashboard request failed: %s", exc)
        st.error(f"Admin data is unavailable: {exc}")


if forward_clerk_callback():
    st.stop()

if not load_clerk_session():
    login_view()
    st.stop()

active_view = render_sidebar()
if active_view == "Documents":
    documents_view()
elif active_view == "Admin":
    admin_view()
else:
    ask_view()
