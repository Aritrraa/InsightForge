# InsightForge 2.0

**An Evidence-Backed Cognitive Business Intelligence & Multi-Agent AI Investigation Platform**

InsightForge 2.0 unifies deterministic machine learning, read-only Natural Language-to-SQL analytics, vector RAG retrieval architecture, and a 5-node **LangGraph** multi-agent pipeline inside a security-hardened full-stack web application.

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)](#technology-stack)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20Vite%205-61DAFB)](#technology-stack)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C)](#ai--ml-engineering-deep-dive)
[![PostgreSQL pgvector](https://img.shields.io/badge/Database-PostgreSQL%20%2B%20pgvector-4169E1)](#database-schema--migrations-summary)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[Visual Gallery (18 Screenshots)](docs/SCREENSHOT_GALLERY.md) • [Technical Overview](docs/TECHNICAL_OVERVIEW.md) • [Architecture Diagrams](docs/architecture/01-system-architecture.md) • [API Reference](docs/api-reference.md) • [Local Setup](docs/local-development.md)

---

## Demo & Walkthrough

**Full project walkthrough coming soon.**

A structured 14-chapter recording script mapping live screens directly to backend modules is available in [docs/VIDEO_WALKTHROUGH_PLAN.md](docs/VIDEO_WALKTHROUGH_PLAN.md).

---

## Problem Statement & Solution

Conventional business intelligence tools stop at **descriptive dashboards**: analysts still jump manually between spreadsheets, forecasting notebooks, anomaly scripts, document search tools, and slide decks—and generic LLM wrappers often hallucinate numbers or fabricate citations.

InsightForge 2.0 separates **deterministic execution** from **grounded synthesis**:
- **Deterministic Analytics & ML:** Aggregations run via read-only SQLite SQL queries (`mode=ro`), forecasts via `XGBoost` with chronological 80/20 holdout evaluation (`MAE`, `RMSE`, `MAPE`), and outlier scans via scikit-learn `IsolationForest`.
- **Unified Investigation Workspace:** Users attach CSV, Excel, PDF, and DOCX sources to an investigation, submit analytical questions, track asynchronous executions over SSE (with 3-second polling fallback), and export compiled findings into multi-format reports.
- **Anti-Hallucination Citation Validation:** `FindingEvidence` database links are validated strictly against UUIDs actually produced by the execution's `ToolRun`s inside `synthesize_node`.

---

## Core Capabilities & Implementation Status

To stay completely accurate against the codebase and showcase verification, features are grouped honestly by observed implementation and verification status:

### Fully Demonstrated
- **JWT Auth & Encrypted BYOK Key Settings:** Bcrypt registration/login (`POST /api/auth/register`, `/login`) and Fernet-encrypted API key storage for implemented providers (`groq`, `gemini` via `backend/utils/encryption.py`, `/settings`).
- **Secure File Ingestion & Profiling:** CSV/Excel/PDF/DOCX uploads (`POST /api/files/upload`), path-traversal & formula-injection sanitization, missing-value quality scoring, and per-user SQLite cache tables.
- **Automated Analytics Explorer:** KPI cards, data-quality indicators, time-series charts, numeric histograms (`np.histogram`), and category breakdowns (`/analytics`).
- **XGBoost Forecasting:** Calendar, lag (`lag_1`, `lag_7`), and rolling-mean features, holdout evaluation (`MAE`, `RMSE`, `MAPE`), and recursive multi-step predictions with 95% bounds (`backend/services/forecast_service.py`, `/forecast`).
- **Isolation Forest Anomaly Detection:** StandardScaler + `IsolationForest` outlier detection capped to 5,000 sampled rows (`backend/anomaly/anomaly_router.py`, `/anomaly`).
- **Resilient Batched Async Sentiment Analysis:** Single-text and batch CSV review classification via Groq Chat Completions with configurable batch throttling, bounded exponential backoff (`Retry-After` aware), and explicit partial-failure tracking (`backend/providers/llm/groq_resilience.py`, `backend/sentiment/sentiment_router.py`, `/sentiment`).
- **Collaborative AI Agent Team:** Multi-persona executive analysis synthesis via validated Groq/Gemini providers (`POST /api/agents/analyze`, `/agents`).
- **Investigation Workspace & Multi-Format Reporting:** Canonical API/UI finding & evidence serialization (`FindingResponse.summary`/`key_points`/`limitations`/`body`, `EvidenceResponse.investigation_id`/`source_name`/`tool_used`/`location_json`), strict investigation-scoped `EvidencePanel` filtering, deterministic PDF generation, and persistent Report History across `/investigations` and `/reports`.

### Implemented / Not Live-Tested
- **Google Gemini RAG Vector Ingestion & Retrieval:** `GeminiEmbeddings` (`gemini-embedding-2` fail-fast client), `PgVectorAdapter`, `ChromaAdapter`, `/api/rag/ingest`, and `DocumentRetrievalTool` are implemented and covered by unit/integration tests, but were **not** exercised against live Gemini APIs during showcase capture because no `GEMINI_API_KEY` was configured locally.
- **Private Supabase Object Storage:** `STORAGE_BACKEND=supabase` adapters (`backend/utils/storage.py`, `backend/reporting/storage.py`) are implemented for cloud object storage, while local verification ran with `STORAGE_BACKEND=local`.

### Partially Implemented
- **Prophet Forecasting Preset:** `ForecastService.prophet_sync` safely delegates to `xgboost_sync` because `prophet` is omitted to stay within ~512MB container RAM limits (`ForecastPage.jsx` defaults to `xgboost` and labels the `prophet` preset clearly as delegating to XGBoost).

### Planned
- **OpenAI Provider Adapter:** Displayed as `PLANNED` (save disabled) in `/settings` and rejected explicitly with HTTP `400` on backend routes until an OpenAI adapter is added to `backend/providers/llm/factory.py`.
- Full recorded video walkthrough (`docs/VIDEO_WALKTHROUGH_PLAN.md`), controlled cloud deployment (Render, Vercel, Neon PostgreSQL `pgvector`, private Supabase buckets), and an optional high-memory container profile.

---

## Visual Product Showcase

All **18** screenshots were captured live on a running local InsightForge 2.0 instance (`1440x900` desktop viewport) using synthetic sample datasets. Browse complete annotations in the [Screenshot Gallery](docs/SCREENSHOT_GALLERY.md).

### Landing Experience, Auth & Populated Dashboard

| Editorial Landing Page | Populated Analytics Dashboard |
| :---: | :---: |
| ![Landing Page](docs/screenshots/01-authentication/landing.png) | ![Dashboard Overview](docs/screenshots/02-dashboard/dashboard-overview.png) |

| Console Login | Researcher Registration |
| :---: | :---: |
| ![Console Login](docs/screenshots/01-authentication/login.png) | ![Account Registration](docs/screenshots/01-authentication/register.png) |

### Data Ingestion & Automated Profiling

| Uploaded Datasets Catalog | KPI Explorer & Time-Series Trends |
| :---: | :---: |
| ![Uploaded Datasets](docs/screenshots/03-data-ingestion/uploaded-datasets.png) | ![Analytics Dashboard](docs/screenshots/04-data-analytics/analytics-dashboard.png) |

### Machine Learning Pipelines (XGBoost & Isolation Forest)

| XGBoost Forecasting & Holdout Metrics | Isolation Forest Anomaly Detection |
| :---: | :---: |
| ![XGBoost Forecast](docs/screenshots/08-forecasting/xgboost-forecast.png) | ![Anomaly Detection](docs/screenshots/09-anomaly-detection/isolation-forest-anomalies.png) |

### Sentiment Classification, AI Agent Team & RAG Interface

| Sentiment Analysis Results | Multi-Agent Team Executive Summary |
| :---: | :---: |
| ![Sentiment Analysis](docs/screenshots/10-sentiment-analysis/sentiment-results.png) | ![AI Agent Team](docs/screenshots/06-agent-workflow/ai-agents-results.png) |

### Investigation Workspace & Standalone Reports Generator

| Investigation Workspace & Findings Shell | Investigation Report History |
| :---: | :---: |
| ![Investigation Workspace](docs/screenshots/11-investigations/investigation-workspace.png) | ![Investigation Report History](docs/screenshots/11-investigations/investigation-report-history.png) |

| Standalone Report Generator Configuration | Generated Report History & Downloads |
| :---: | :---: |
| ![Reports Configuration](docs/screenshots/12-reports/reports-configuration.png) | ![Reports Generated History](docs/screenshots/12-reports/reports-generated-history.png) |

> [!NOTE]
> - An additional screenshot of the RAG Chatbot UI ([rag-chat-interface.png](docs/screenshots/05-ai-assistant/rag-chat-interface.png)) shows the conversational interface and source-scoping checkboxes; it is intentionally **not** presented as proof of live Gemini vector ingestion or retrieval because no Google Gemini API key was configured during local capture.
> - Preserved captures ([investigation-workspace.png](docs/screenshots/11-investigations/investigation-workspace.png) and [api-key-settings.png](docs/screenshots/13-settings/api-key-settings.png)) predate the subsequent Phase 3–5 Investigation schema, OpenAI `PLANNED` label, and Groq resilience fixes verified by the test suites.

---

## System Architecture

InsightForge 2.0 is built as a **modular monolith** to minimize runtime footprint and eliminate microservice RPC complexity while preserving strict module boundaries.

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (React 18 + Vite 5)"]
        Pages["Workspace & Module Pages"]
        State["Zustand Stores & Axios / SSE Client"]
    end

    subgraph Backend["FastAPI Modular Monolith (backend/main.py)"]
        Middleware["SecurityHeaders, CorrelationId, CORS, GZip, SlowAPI"]
        Routers["Domain Routers (/api/* & /api/v1/*)"]
        Orch["LangGraph StateGraph (Route -> Plan -> Execute -> Assemble -> Synthesize)"]
        Tools["Modular Tools (SQL, Retrieval, Forecast, Anomaly, Sentiment)"]
        Reports["Deterministic Reporting Engine (PDF, Excel, CSV, PPTX)"]
    end

    subgraph Storage["Data & AI Layer"]
        PG[("PostgreSQL + pgvector")]
        SQLite[("Per-User SQLite Cache (mode=ro)")]
        Files["Storage Backend (Local Disk / Private Supabase)"]
        LLM["External AI APIs (Groq & Gemini)"]
    end

    Pages --> State
    State --> Middleware
    Middleware --> Routers
    Routers --> Orch
    Orch --> Tools
    Routers --> Tools
    Routers --> Reports
    Tools --> SQLite
    Tools --> PG
    Tools --> LLM
    Routers --> PG
    Routers --> Files
    Reports --> Files
```

Explore all **9 detailed Mermaid architecture diagrams** in [`docs/architecture/`](docs/architecture/01-system-architecture.md):
1. [Overall System Architecture](docs/architecture/01-system-architecture.md)
2. [Frontend-to-Backend Request Lifecycle](docs/architecture/02-request-lifecycle.md)
3. [LangGraph Multi-Agent Workflow](docs/architecture/03-langgraph-workflow.md)
4. [RAG Ingestion & Retrieval Pipeline](docs/architecture/04-rag-pipeline.md)
5. [NL-to-SQL Analytics Workflow](docs/architecture/05-nl-to-sql-workflow.md)
6. [Time-Series Forecasting Pipeline](docs/architecture/06-forecasting-pipeline.md)
7. [Anomaly Detection Pipeline](docs/architecture/07-anomaly-pipeline.md)
8. [Investigation & Report Workflow](docs/architecture/08-investigation-reporting-workflow.md)
9. [Database Entity-Relationship Diagram](docs/architecture/09-database-er-diagram.md)

---

## AI & ML Engineering Deep Dive

- **Memory-Conscious Model Strategy (~512MB Target):** Heavy neural dependencies (`torch`, `transformers`, `prophet`) are excluded from `backend/requirements.txt`. Forecasting executes via `XGBoost`, anomaly detection via `scikit-learn` (`IsolationForest`), and semantic/sentiment workloads delegate to Groq and Google Gemini APIs with bounded concurrency.
- **Fail-Fast Embeddings & Dimension Safety (`backend/rag/gemini_embeddings.py`, `backend/vector_store/`):** Missing keys or embedding API errors immediately raise `GeminiEmbeddingError` (`HTTP 502`) rather than indexing silent `[0.0]` vectors. `PgVectorAdapter` and `ChromaAdapter` validate embedding dimensions across collections (`EmbeddingIncompatibleError`).
- **Source-Gated Multi-Tool Execution (`backend/orchestration/`):** Queries pass deterministic domain filtering (`OUT_OF_DOMAIN_PATTERNS`), independent per-tool matching + source-type validation (`TOOL_SOURCE_REQUIREMENTS`), parallel execution under `asyncio.Semaphore(3)`, and strict citation validation in `synthesize_node`.
- **Deep Technical Reference:** Read [docs/TECHNICAL_OVERVIEW.md](docs/TECHNICAL_OVERVIEW.md), [docs/agent-workflow.md](docs/agent-workflow.md), [docs/rag-pipeline.md](docs/rag-pipeline.md), and [docs/ml-pipelines.md](docs/ml-pipelines.md).

---

## Technology Stack

| Layer | Technologies Used |
|---|---|
| **Frontend** | React 18, React Router DOM 6, Vite 5, Tailwind CSS, Zustand, Axios, Chart.js / `react-chartjs-2`, React Dropzone, Lucide React |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Alembic, SlowAPI, `asgi-correlation-id` |
| **AI & Orchestration** | LangGraph, LangChain Core & Text Splitters, Groq Chat Completions API, Google Gemini API & `gemini-embedding-2` |
| **ML & Data Processing** | Pandas, NumPy, XGBoost, scikit-learn (`IsolationForest`, `StandardScaler`), PyMuPDF (`fitz`), `python-docx` |
| **Databases & Storage** | PostgreSQL with `pgvector` (`psycopg2-binary`, `pgvector`), Per-User SQLite (`mode=ro`), ChromaDB (optional local/test vector store), Local / Supabase Storage |
| **Document Export** | ReportLab (PDF), `openpyxl` (Excel), `python-pptx` (PowerPoint), CSV |
| **Security & Auth** | `python-jose` (HS256 JWT), `passlib[bcrypt]`, `cryptography` (Fernet) |
| **Testing & Tooling** | Pytest, `pytest-asyncio`, HTTPX, Vitest, React Testing Library, JSDOM, GitHub Actions |

---

## Project Structure

```text
InsightForge/
├── backend/
│   ├── main.py                  # FastAPI entry point, middleware, router mounting
│   ├── core/                    # Typed configuration & error envelope handlers
│   ├── auth/                    # JWT auth, bcrypt hashing, BYOK key management
│   ├── uploads/                 # Secure upload validation, storage, SQLite cache builder
│   ├── analytics/               # Automated KPI, histogram, and time-series endpoints
│   ├── forecast/ & services/    # XGBoost regression & recursive horizon forecasting
│   ├── anomaly/                 # Isolation Forest outlier detection routes
│   ├── sentiment/               # Batched async Groq sentiment endpoints
│   ├── rag/ & vector_store/     # Gemini embeddings, PgVectorAdapter & ChromaAdapter
│   ├── agents/                  # Standalone collaborative agent team endpoint
│   ├── orchestration/           # LangGraph 5-node StateGraph, router, planner, executor, synthesizer
│   ├── tools/                   # Modular BaseTool registry (SQL, Retrieval, Forecast, Anomaly, Sentiment)
│   ├── reporting/ & reports/    # ReportAssembler & PDF/Excel/CSV/PPTX renderers
│   ├── api/v1/                  # Investigation workspace, execution, SSE & report APIs
│   ├── alembic/                 # Database schema migrations
│   └── tests/                   # Integration and unit test suites
├── frontend/
│   ├── src/pages/               # Landing, Auth, Workspace, Dashboard & module pages
│   ├── src/components/          # Investigation UI, evidence inspector, layout, charts
│   ├── src/store/               # Zustand auth & workspace stores
│   ├── src/utils/               # Axios interceptors, SSE + polling stream client
│   └── src/__tests__/           # Vitest component & client integration tests
├── docs/                        # Architecture Mermaid diagrams, technical docs & 18 screenshots
├── sample_data/                 # Synthetic CSV/PDF test fixtures
└── .github/                     # CI workflows & issue templates
```

---

## Local Installation & Setup Guide

### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and `npm`
- **PostgreSQL 15+** with the `pgvector` extension enabled (`CREATE EXTENSION IF NOT EXISTS vector;`)
- A **Groq API key** (`DEFAULT_GROQ_API_KEY` or entered via Settings BYOK) and optionally a **Google Gemini API key** (for RAG embeddings/chat)

### 1. Clone & Configure Backend

```bash
git clone https://github.com/Aritrraa/InsightForge.git
cd InsightForge/backend

python -m venv venv
# Windows: .\venv\Scripts\activate
# Linux/macOS: source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Set at minimum these variables inside `backend/.env`:
- `DATABASE_URL` — PostgreSQL connection string (`postgresql://...`)
- `SECRET_KEY` — Strong random JWT signing key (32+ bytes)
- `ENCRYPTION_KEY` — Valid 32-byte URL-safe base64 Fernet key (generate via `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`)
- `DEFAULT_GROQ_API_KEY` / `DEFAULT_GEMINI_API_KEY` — Optional server fallback keys (or configure per-user in Settings)
- `VECTOR_STORE=pgvector` and `STORAGE_BACKEND=local`

### 2. Run Migrations & Start Backend

```bash
alembic upgrade head
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Verify the API docs at `http://127.0.0.1:8000/docs` or health probe at `http://127.0.0.1:8000/health`.

### 3. Configure & Start Frontend

```bash
cd ../frontend
npm install
cp .env.example .env
npm run dev
```

Open the application at `http://127.0.0.1:5173` (or Vite's configured local port, ensuring `ALLOWED_ORIGINS` in `backend/.env` matches it). See [docs/local-development.md](docs/local-development.md) for detailed configuration options.

---

## Sample Data & Walkthrough Workflow

Synthetic datasets live in `sample_data/` (`sales.csv`, `customer_reviews.csv`, `market_report.pdf`, and `transactions.csv`):
1. Register or sign in on `/register` -> `/login`.
2. Add a Groq/Gemini API key on `/settings` (unless server defaults are set in `.env`).
3. Upload `sales.csv` and `customer_reviews.csv` on `/files`.
4. Explore descriptive metrics on `/analytics`, forecast sales on `/forecast`, scan outliers on `/anomaly`, and classify reviews on `/sentiment`.
5. Launch multi-tool investigations on `/investigations` and export PDF/Excel/CSV/PPTX reports.

Follow the full step-by-step tutorial in [docs/walkthrough-guide.md](docs/walkthrough-guide.md).

---

## Database Schema & Migrations Summary

Relational tables (`users`, `api_keys`, `uploaded_files`, `investigations`, `investigation_sources`, `messages`, `executions`, `steps`, `tool_runs`, `evidence`, `findings`, `finding_evidence`, `reports`, `forecast_results`, `sentiment_results`, `anomaly_results`, `chat_sessions`, `chat_messages`) are managed via SQLAlchemy ORM (`backend/database/models.py`) and 5 idempotent migrations in `backend/alembic/versions/`. Vector embeddings reside in `document_embeddings` managed by `PgVectorAdapter` (`backend/vector_store/pgvector_adapter.py`).

Read the full schema catalog and ER diagram in [docs/database-schema.md](docs/database-schema.md) and [docs/architecture/09-database-er-diagram.md](docs/architecture/09-database-er-diagram.md).

---

## Security & Privacy Architecture

- **Authentication & Authorization:** Passwords hashed via `passlib[bcrypt]`; stateless HS256 JWT tokens validated on every protected route; user ownership (`user_id == current_user.id`) enforced across files, chats, investigations, executions, evidence, and reports.
- **Credential Protection:** User-provided LLM keys encrypted at rest with Fernet (`backend/utils/encryption.py`) and excluded from serialized responses; non-destructive key rotation helper available in `backend/scripts/rotate_encryption_key.py`.
- **Execution & Export Hardening:** SQL queries forced through read-only SQLite URI (`mode=ro`) + query validation; CSV/Excel exports escaped against formula injection (`backend/utils/sanitization.py`); OWASP response headers, SlowAPI rate limiting, and explicit error envelopes prevent stack-trace or environment secret leaks.

Read [docs/security.md](docs/security.md) for the complete security threat-model and controls reference.

---

## Testing & Verification

InsightForge 2.0 includes automated backend, frontend, and CI checks configured in [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

```bash
# Backend integration & unit tests
cd backend
python -m pytest tests/ -v

# Frontend mocked Vitest unit tests & production Vite build
cd ../frontend
npx vitest run
npm run build
```

- **Backend suite (`backend/tests/`):** Covers authentication/RBAC/IDOR isolation, prompt & SQL injection defense, formula sanitization, vector user/source/dimension isolation, LangGraph routing/source gating/citation checks, sentiment batch processing, storage failure, and report assembly/fingerprinting.
- **Frontend suite (`frontend/src/__tests__/`):** Mocked unit/component tests verifying auth store initialization, Axios interceptors, SSE + polling stream fallback behavior, workspace state synchronization, and UI controls.

---

## Roadmap & Future Improvements

- **Live End-to-End Investigation & RAG Walkthrough Media:** Align `FindingDisplay` / `EvidencePanel` field schemas and capture live vector ingestion demonstrations once Google Gemini credentials are provisioned alongside Groq.
- **Controlled Cloud Deployment:** Finalize optional cloud hosting wiring for Render (FastAPI), Vercel (React SPA), Neon PostgreSQL (`pgvector`), and private Supabase Storage.
- **Expanded Model Profiles:** Optional containerized ML extra profile (`prophet`, local sentence embeddings) for dedicated high-memory environments.

---

## Contributing & License

Contributions, bug reports, and feature proposals are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and use the templates in [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/bug_report.md) before opening an issue or pull request.

Distributed under the **MIT License**. See [LICENSE](LICENSE) for full terms.
