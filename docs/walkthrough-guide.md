# YouTube Project Walkthrough & Demo Guide

This guide is prepared for recording a structured, technically accurate developer walkthrough and live demonstration of **InsightForge 2.0** running locally.

---

## 1. Pre-Recording Checklist (Local Environment)

1. Ensure PostgreSQL (`pgvector`) is reachable and `alembic upgrade head` has completed in `backend/`.
2. Ensure valid **Groq** and **Google Gemini** API keys are configured (either in `backend/.env` or added inside the UI **Settings** page after logging in).
3. Generate fresh sample datasets:
   ```bash
   cd sample_data && python generate_samples.py
   ```
   Also prepare a sample PDF/DOCX report (or use `backend/evaluation/fixtures/market_report.pdf` + `sales.csv` + `reviews.csv`).
4. Start the backend (`127.0.0.1:8000`) and frontend (`127.0.0.1:3000`).
5. Verify `http://127.0.0.1:8000/health` returns `{"status": "healthy"}`.

---

## 2. Recommended Video Structure & Demonstration Sequence

### Segment 1: The Problem & What Makes InsightForge 2.0 Different (~2 mins)
- **Hook:** Business questions span both spreadsheets (`sales.csv`, `reviews.csv`) and unstructured documents (`market_report.pdf`). Conventional BI dashboards cannot answer cross-source "why" questions with verifiable citations.
- **Visual:** Open the Landing Page (`/`) and log in / register (`/login`, `/register`).

### Segment 2: Security, BYOK & Data Ingestion (~2 mins)
- **Show:** Navigate to **Settings** (`/settings`) and enter Groq + Gemini API keys. Explain how `backend/auth/auth_router.py` encrypts keys at rest with Fernet (`backend/utils/encryption.py`) rather than storing plaintext keys.
- **Show:** Navigate to **Files** (`/files`) and upload `sales.csv`, `reviews.csv`, and `market_report.pdf`. Explain background preprocessing (`backend/uploads/upload_router.py`): data quality scoring, column profiling, and per-user `cache.db` SQLite table creation.
- **Show:** Click/trigger RAG ingestion (`POST /api/rag/ingest`) for the PDF and show chunks stored via `PgVectorAdapter` (`document_embeddings` in PostgreSQL).

### Segment 3: Core Feature — The Investigation Workspace (~4 mins)
- **Show:** Open **Investigations** (`/investigations`), create a new investigation (e.g., *"Q3 Revenue & Customer Sentiment Investigation"*), and attach multiple sources (`sales.csv`, `reviews.csv`, `market_report.pdf`) using `SourceManager`.
- **Example Multi-Tool Query:**
  > *"Why did revenue decline, what are customers saying in reviews, and what is the sales forecast?"*
- **Explain Live Telemetry:** Point out `ExecutionProgress` streaming via SSE (`/api/v1/executions/{id}/events`) with automatic polling fallback.
- **Inspect Results:**
  1. Show `ToolRun` cards (`structured_sql`, `document_retrieval`, `sentiment_analysis`, `forecast`).
  2. Open `EvidencePanel` (`SqlTableEvidence`, document chunk excerpts).
  3. Show `FindingDisplay` with explicit clickable/linked evidence citations (`FindingEvidence`).

### Segment 4: Report Export & Formula Injection Safety (~1.5 mins)
- **Show:** Open `ExportMenu` inside the Investigation Workspace and generate a **PDF** and **Excel** report (`/api/v1/investigations/{id}/reports`).
- **Explain:** Show `ReportHistory`, explain SHA-256 fingerprint deduplication (`backend/reporting/service.py`), and note how Excel/CSV renderers escape leading `=`, `+`, `-`, `@` characters against formula injection.

### Segment 5: Standalone ML & Analytics Pages (~2 mins)
- Briefly tour the dedicated pages sharing the same authenticated data layer:
  - **Analytics (`/analytics`):** Auto-generated KPIs, trend charts, histograms, and category breakdowns.
  - **Forecast (`/forecast`):** Recursive `XGBoost` forecast with 95% confidence bounds and `MAE`/`RMSE`/`MAPE` metrics.
  - **Anomaly (`/anomaly`):** `IsolationForest` outlier detection over numerical columns.
  - **Sentiment (`/sentiment`):** Batched Groq review classification.

### Segment 6: Code & Architecture Deep Dive (~3 mins)
Walk viewers through these exact files in your editor:
1. `backend/main.py` — FastAPI modular monolith entrypoint, lifespan stale-execution recovery, security headers, rate limiting.
2. `backend/orchestration/graph.py` & `router.py` — 5-node LangGraph `StateGraph` and hybrid multi-intent deterministic + LLM router.
3. `backend/orchestration/executor.py` — `asyncio.Semaphore(3)` bounded parallel tool execution and `PARTIAL` status transparency.
4. `backend/services/rag_service.py` — `validate_sql` guardrails + read-only SQLite URI (`?mode=ro`) + 5-second `conn._conn.interrupt` timeout.
5. `backend/vector_store/pgvector_adapter.py` — PostgreSQL `pgvector` similarity search and dimension validation.
6. `frontend/src/services/sse/executionStream.js` — SSE client with automatic HTTP polling fallback.

---

## 3. Known Limitations to Disclose Honestly in the Video

Always be transparent with viewers about current engineering boundaries:
1. **Local Execution Phase:** Cloud deployment (Render/Vercel/Supabase Object Storage) is separate; by default locally, files and reports save to local disk (`STORAGE_BACKEND=local`).
2. **External LLM Keys Required:** Live routing fallback, NL-to-SQL, sentiment analysis, synthesis, and Gemini document embeddings require user-supplied Groq and Gemini API keys (no bundled local HuggingFace/PyTorch models, keeping memory footprint ~225–230 MB RSS).
3. **SQLite Cache Scope:** Structured NL-to-SQL executes against a per-user local SQLite analytical cache rebuilt from uploaded CSV/Excel files rather than querying PostgreSQL directly.
4. **In-Process Background Workers:** Investigation runs execute inside FastAPI `BackgroundTasks` (capped at 3 concurrent executions per user) rather than a distributed Celery/Redis queue.
5. **Test Mocking:** Frontend Vitest suites mock API/SSE layers rather than running live browser-to-backend E2E automation, and backend DB integration tests require a reachable PostgreSQL instance.
