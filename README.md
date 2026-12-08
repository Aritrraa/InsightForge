# InsightForge AI — Multi-Agent Business Intelligence & Investigation Workspace

> **Project Status: `In Development` (Active Local Modular Monolith — Open-Source Source Code Release on [Aritrraa/InsightForge](https://github.com/Aritrraa/InsightForge))**

InsightForge AI is a modular monolith business intelligence and data investigation platform designed to unify structured dataset analysis (CSV/Excel SQL queries, forecasting, anomaly detection) and unstructured document RAG (PDF/DOCX) inside a single evidence-tracked workspace.

**Future Evolution (`InsightForge AI 2.0`):** *InsightForge AI 2.0* represents the planned next-stage evolution and release hardening roadmap of InsightForge AI (expanded automated evaluation, production queuing, and cloud deployment), **not** a separate completed product.

---

## Problem Statement

Business analysts and operations teams frequently split investigations across disconnected SQL clients, spreadsheet scripts, BI dashboards, and document search tools. InsightForge AI brings uploaded structured tables and unstructured documents into one investigation session so multi-step queries produce auditable tool evidence and exportable reports instead of ungrounded LLM chat responses.

---

## Architecture Overview

The local codebase (`C:\Users\KIIT\Desktop\InsightForge`) implements a React + Vite SPA talking via REST and Server-Sent Events (SSE) to a FastAPI modular monolith backed by PostgreSQL (`pgvector`), per-user read-only SQLite analytical caches, and a 5-node `LangGraph` orchestration graph.

```mermaid
flowchart LR
    UI[React 18 + Vite + Tailwind\nInvestigation Workspace & Tools] -->|REST + SSE| API[FastAPI Backend\nAuth, Security Headers, Rate Limit]
    API --> Graph[LangGraph StateGraph\nroute -> plan -> execute_tools -> assemble -> synthesize]
    Graph --> Tools[ToolRegistry + Semaphore=3]
    Tools --> SQL[SQL Tool\nRead-Only SQLite URI + Allowlist]
    Tools --> RAG[Retrieval Tool\nGemini Embeddings + pgvector / Chroma]
    Tools --> ML[Analytics Tools\nXGBoost, IsolationForest, Groq Sentiment]
    Graph --> PG[(PostgreSQL + pgvector\nSQLAlchemy + Alembic)]
    API --> Rep[Report Exports\nReportLab PDF, python-pptx, openpyxl, CSV]
```

---

## Technology Stack (Implemented Locally vs. Planned)

| Layer | Implemented in Local Workspace | Planned / Roadmap (`InsightForge AI 2.0` Evolution) |
| :--- | :--- | :--- |
| **Frontend** | React `18.3.1`, Vite `5.2`, Tailwind CSS `3.4`, Zustand `4.5`, React Router `6`, Axios, Recharts, Chart.js, Vitest | ESLint/Prettier CI checks, Playwright live browser E2E suite |
| **Backend** | Python `3.12`, FastAPI `0.111`, Uvicorn, Pydantic v2, SlowAPI | Dedicated background task queue (Celery / ARQ) replacing in-process `BackgroundTasks` |
| **Databases & Vector Stores** | PostgreSQL (`asyncpg`, `psycopg2-binary`), Alembic `1.13`, `pgvector` adapter, ChromaDB `0.5.0` adapter/QA cache, SQLite (`aiosqlite` read-only cache) | Direct external DB connectors (read-only PostgreSQL/MySQL/Snowflake); remove legacy Chroma cache |
| **AI & Orchestration** | `langgraph==0.1.1`, `langchain==0.2.1`, `langchain-groq`, `langchain-google-genai` (Gemini `gemini-embedding-2` & chat) | Verified live multi-provider evaluation once valid API keys are provisioned |
| **ML & Reporting** | `xgboost==2.0.3`, `scikit-learn==1.4.2` (`IsolationForest`), `pandas`, `numpy`, `pymupdf`, `python-docx`, `openpyxl`, `reportlab==4.1.0`, `python-pptx==0.6.23`, `matplotlib` | Optional `Prophet` runtime support (removed from `requirements.txt` to stay under 512 MB RAM; `forecast_service.py` retains a fallback stub) |
| **Storage & Hosting** | Local disk upload/report storage + `SupabaseStorageClient` adapter, `Dockerfile` & `docker-compose.yml` | Cloud hosting on Render / Vercel (`render.yaml` / `DEPLOYMENT.md` prepared; **not deployed live**) |

*(Note: Sentiment analysis was shifted from heavy local transformer models to Groq LLM API calls in `tools/sentiment_tool.py` to conserve RAM; DistilBERT is not part of `backend/requirements.txt`.)*

---

## Feature Breakdown (Implemented vs. In Progress vs. Planned)

### Implemented Locally (Verified in Source & Local Unit/Component Tests)
- **Data Ingestion:** CSV, Excel (`.xlsx`/`.xls`), PDF (`pymupdf`), and DOCX (`python-docx`) upload pipelines (`uploads/upload_router.py`, `utils/dataframe_loader.py`).
- **Read-Only NL-to-SQL Agent Tool:** Per-user SQLite cache opened in read-only URI mode (`mode=ro`) with `sqlite_*` schema blocking, table allowlists, and 5s timeout guards (`services/rag_service.py`, `tools/sql_tool.py`).
- **LangGraph Multi-Agent Orchestration:** 5-node `StateGraph` (`route -> plan -> execute_tools -> assemble_context -> synthesize`) with bounded `asyncio.Semaphore(3)` concurrency (`orchestration/graph.py`, `executor.py`).
- **Classical ML & Analytics Modules:** Data profiling/analytics (`/api/analytics`), `XGBRegressor` forecasting (`/api/forecast`, `services/forecast_service.py`), `IsolationForest` anomaly detection (`/api/anomaly`), Groq-based sentiment endpoint (`/api/sentiment`), and interactive Recharts/Chart.js frontend views.
- **Automated Report Export:** PDF (`reportlab`), PowerPoint `.pptx` (`python-pptx`), Excel `.xlsx` (`openpyxl`), and CSV generators with spreadsheet formula-injection sanitization (`_sanitize_cell`) in `reporting/` and `reports/reports_router.py`.
- **Auth & Tenant Isolation:** JWT (`python-jose` HS256), `passlib[bcrypt]`, and Fernet-encrypted BYOK user API keys.

### In Progress / Pending
- **Cloud Deployment:** Live cloud hosting (Render/Vercel) and persistent Supabase Object Storage are intentionally deferred to a separate deployment phase.
- **Live End-to-End LLM Verification:** Full automated LLM E2E tests in CI require valid Groq/Gemini keys configured in repository/environment secrets.
- **Database Integration Testing Note:** Full backend integration tests require a reachable PostgreSQL (`pgvector`) instance configured in `DATABASE_URL`.

### Planned (`InsightForge AI 2.0` Roadmap)
- Live cloud deployment with persistent Supabase object storage and PostgreSQL/`pgvector`.
- Dedicated worker queue (Celery/ARQ), direct external SQL connectors, and full-stack Playwright E2E CI.

---

## Proposed Multi-Agent & Ingestion Workflow

1. **Ingestion (`uploads/` & `preprocessing/`):** Validates file size/type, parses tabular files into per-tenant SQLite caches (`cache.db`) and documents into chunked embeddings via `GeminiEmbeddings` and `VectorRepository` (`pgvector` / `chroma`).
2. **Routing & Planning (`orchestration/router.py`, `planner.py`):** Maps user prompts and attached source types (`TOOL_SOURCE_REQUIREMENTS`) to an execution plan (`sql`, `retrieval`, `forecast`, `anomaly`, `sentiment`).
3. **Bounded Parallel Execution (`orchestration/executor.py`):** Runs selected tools under `asyncio.Semaphore(3)`, streaming step progress over SSE (`/api/v1/executions/:id/events`) and downgrading gracefully to `PARTIAL` if an external LLM call fails.
4. **Evidence Assembly & Reporting (`synthesizer.py`, `reporting/`):** Persists `Evidence` + `Finding` records in PostgreSQL and renders downloadable PDF, `.pptx`, `.xlsx`, or `.csv` deliverables.

---

## Local Setup Instructions (Working Local Paths Only)

> **Prerequisite Note:** Follow these steps inside the cloned `InsightForge` workspace with a running PostgreSQL (`pgvector`) instance and valid Groq / Gemini API keys.

### 1. Backend (FastAPI)
```bash
cd InsightForge/backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Set DATABASE_URL, SECRET_KEY, ENCRYPTION_KEY, and valid GROQ_API_KEY / GEMINI_API_KEY
alembic upgrade head
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Vite)
```bash
cd ../frontend
npm ci
cp .env.example .env
npm run dev -- --host 127.0.0.1 --port 3000
```

---

## Screenshots *(Placeholders — No Screenshots Committed Yet)*

No application screenshots are currently committed inside `InsightForge`. Add verified local captures before publishing:

- `docs/screenshots/investigation-workspace.png` *(Pending — Investigation chat, tool telemetry, and evidence panel)*
- `docs/screenshots/analytics-forecast.png` *(Pending — Analytics dashboard & XGBoost forecast view)*
- `docs/screenshots/report-export.png` *(Pending — Generated PDF / PPTX / Excel export preview)*

---

## Testing & Verification Status

Executed locally prior to initial GitHub publication:
- **Full Backend Test Suite (`backend/venv/Scripts/python.exe -m pytest tests/ -v`):** **`48 passed`**, 187 warnings in `196.04s` against live Neon PostgreSQL (`tests/integration/` + `tests/unit/`).
- **Frontend Unit/Component Tests (`npx vitest run`):** **`6` test files passed, `17` tests passed** in `11.41s` *(uses mocked `services/api/workspace` & `services/sse/executionStream`)*.
- **Frontend Production Build (`npm run build`):** **`vite build` succeeded** in `15.94s`.
- **Live Cloud Deployment & Container Build:** **Not deployed / Not verified** (Docker is not installed locally; cloud deployment is out of scope for this phase).

---

## Roadmap (`InsightForge AI 2.0` Next Steps)

1. Keep `backend/.env`, `malicious.db`, `uploaded_files/`, `chroma_db/`, `generated_reports/`, and `backend/scratch/` excluded via `.gitignore`.
2. Provision valid Groq/Gemini credentials and execute full integration + PostgreSQL/`pgvector` + Docker Compose tests.
3. Capture and commit real UI screenshots, add frontend linting CI, and evaluate Celery/ARQ worker extraction for `InsightForge AI 2.0`.

---

## License

Licensed under the [MIT License](LICENSE).
