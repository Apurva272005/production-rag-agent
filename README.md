# RAG Institute Assistant

[Open the hosted CampusQuery workspace](https://campusquery-charusat.onrender.com/)

The Institute Assistant uses FastAPI, Qdrant, Streamlit, and Clerk to answer questions from institute PDFs with page citations. The database stores published document versions, the keyword index, and durable indexing jobs. Qdrant stores semantic vectors for compatible document versions.

## Setup

1. Create and activate a virtual environment (recommended):

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

For scanned PDFs, install Tesseract OCR on the host and make it available on PATH. The embedding runtime downloads one pinned model revision into `.cache/embeddings` when an indexing job first needs it.

## Environment variables
Create a `.env` file at the repo root or export these in your shell:

- `OPENROUTER_API_KEY` — required for the LLM completion calls.
- `QDRANT_URL` — optional: Qdrant Cloud URL (if using remote Qdrant).
- `QDRANT_API_KEY` — optional: API key for Qdrant Cloud.
- `QDRANT_LOCAL_PATH` — optional: local path for qdrant persistence (default `./qdrant_db`).
- `INNGEST_SIGNING_KEY` — optional: when set, Inngest will not run in dev mode.
- `INNGEST_DEV_EVENT_URL` — optional: URL for the Inngest dev event endpoint (default `http://127.0.0.1:8288/e/local`).
- `FASTAPI_BASE_URL` — optional: used by the Streamlit UI (default `http://127.0.0.1:8000`).

## Run locally

1. Start the FastAPI app (development):

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

2. (Optional) Start Inngest dev server for event-driven ingestion:

```bash
npx inngest-cli@latest dev
```

3. Start the Clerk-authenticated Streamlit UI:

```bash
streamlit run streamlit_app.py
```

Now open: `http://localhost:8501` to use the UI.

## Document indexing and migration

- Uploads return HTTP 202 with a document version ID. The indexing worker stores the original PDF under `storage/versions`, builds the keyword and semantic indexes, and publishes the version only after durable indexing succeeds. Retrying an upload with identical content and scope reuses its version. An older indexing job cannot overwrite a newer published version.
- The FastAPI process runs the durable indexing worker by default. Inngest can also process a stored version through `rag/ingest_pdf` with an approved `version_id`. Use shared PDF storage and Qdrant server mode when the worker and API run on different hosts.
- Rebuild legacy documents from their stored PDFs after installing the pinned dependencies. Run the first command to preview the work. The second queues the rebuild without deleting the legacy vectors or PDFs. Legacy chunks with unknown provenance are excluded from search until rebuilt. The same command can upgrade keyword-only documents after the dense model becomes available.

  ```bash
  python scripts/reindex_documents.py
  python scripts/reindex_documents.py --apply
  ```

- The faculty and admin workspace shows indexing state. The version-status API is available at `/documents/versions/{version_id}`. Preview requests accept `version_id` so older citations continue to open the original PDF while it is retained.

## Retrieval and answer streaming

- BM25 ranks matching terms against the currently published, authorized corpus. Dense retrieval uses Qdrant with the same publication and permission scope. Reciprocal rank fusion combines both rankings before passage deduplication. Enable the optional passage reranker with `RAG_RERANK_ENABLED=true` after evaluating it on your documents.
- Semantic vectors carry the immutable embedding artifact revision. If the embedding model is unavailable, ingestion can explicitly publish a keyword-only version and queries can fall back to BM25. If vector writes fail after embeddings have been created, publication waits for a successful retry.
- `POST /ask/stream` sends NDJSON source metadata, answer deltas, and a final answer or error. `POST /ask` still returns JSON. Weak or absent evidence produces an explicit qualification or abstention. Both paths use a bounded OpenRouter request when generation is needed.
- `GET /admin/rag/timings` reports rolling p50 and p95 timings for authentication, retrieval, first streamed token, and total response time. These process-local timings reset on restart. Structured timing logs contain no questions, excerpts, or credentials.

## Docker (quick local Qdrant)

If you want to run a local Qdrant instance via Docker, use the provided `docker-compose.yml`:

```bash
docker compose up -d qdrant
```

This starts Qdrant on `http://localhost:6333` and persists data to a Docker volume named `qdrant_data`.

After Qdrant is up, set `QDRANT_URL`/`QDRANT_API_KEY` (if using cloud) or ensure `QDRANT_LOCAL_PATH` is set if you prefer a local on-disk path.

## Example `.env`

Copy `.env.example` to `.env` and fill in values:

```bash
cp .env.example .env
# edit .env with your API keys
```

## Tests

Run the unit tests:

```bash
pytest -q
```

## RAG evaluation

`pytest -q -s test_rag_evaluation.py` runs a 60-question synthetic institute corpus. It checks top-page retrieval, citation support against labeled passages, abstention, and forbidden hits. It compares BM25 with and without reranking and reports p95 retrieval time. The fixture suite simulates labeled scan text and does not call a live model. For generated answers captured against those cases, `python evals/check_answers.py predictions.json` checks whether each answer contains the expected facts and references a supporting citation. Use institution-approved documents and reviewed questions before treating these scores as production quality targets.

## Clerk RBAC

The production authentication source is Clerk. Set `CLERK_SECRET_KEY`, `CLERK_PUBLISHABLE_KEY`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_AUTHORIZED_PARTIES`, and `CLERK_JWT_TEMPLATE` in `.env`. Roles and optional faculty departments are read only from verified Clerk `public_metadata` claims. See [docs/clerk_rbac.md](docs/clerk_rbac.md) for dashboard setup, migration, role assignment, and the permission matrix.

Run the Clerk-specific tests with:

```bash
uv run pytest -q test_clerk_rbac.py
```

If you'd like, I can update `requirements.txt` to pin versions or add a `docker-compose.yml` for a full reproducible local stack.
