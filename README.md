# RAG Institute Assistant

A document assistant for the CHARUSAT community. The React frontend uses Clerk sign-in and connects to the FastAPI backend for answers with source and page citations. Faculty and administrators can upload documents within their access scope.

## Local setup

1. Install the Python dependencies and configure the backend:

   ```bash
   uv sync
   cp .env.example .env
   ```

   Set the OpenRouter, Qdrant, and Clerk values in `.env`. Configure the four CHARUSAT domains and, if needed, one exact `ADMIN_EXCEPTION_EMAILS` address. Include the React origin in `CORS_ALLOWED_ORIGINS` and `CLERK_AUTHORIZED_PARTIES`.

2. Configure the React frontend:

   ```bash
   cd frontend-react
   npm install
   cp .env.example .env
   ```

   Set `VITE_API_BASE_URL`, `VITE_CLERK_PUBLISHABLE_KEY`, and `VITE_CLERK_JWT_TEMPLATE`. Set `VITE_ADMIN_EXCEPTION_EMAIL` to the same address as the backend exception, if configured.

## Run locally

Start the backend from the repository root:

```bash
uv run uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```bash
cd frontend-react
npm run dev
```

Open [the React app](http://127.0.0.1:5173/) or [the API documentation](http://127.0.0.1:8000/docs). The earlier Streamlit files remain available for rollback but are not required by the React app.

## Access and document processing

The backend verifies Clerk identities on protected requests and accepts only `charusat.edu.in`, `edu.charusat.org`, `charusat.org`, and `charusat.ac.in`, plus the single configured admin exception. Students can ask questions; faculty and admins can upload PDFs within their permitted scope. Upload processing is synchronous, so the frontend shows the request as processing until the backend responds.

Answers use the existing `/ask` response, including its source and page citations. The frontend also uses `/auth/me`, `/sources`, `/upload`, `/preview`, and `/export`. The API URL is set through `VITE_API_BASE_URL`.

## Validation

```bash
cd frontend-react && npm run build
cd .. && uv run pytest -q test_clerk_rbac.py test_clerk_email_resolution.py test_admin_exception.py test_rbac_endpoints.py
```

See [the Clerk RBAC notes](docs/clerk_rbac.md) for Clerk setup, roles, and department configuration.
