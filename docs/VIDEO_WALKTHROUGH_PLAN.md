# InsightForge 2.0 — End-to-End Video Walkthrough Plan

Structured recording script (~12–15 minutes) designed for presenting **InsightForge 2.0** to engineers, technical recruiters, and contributors. Each chapter maps directly to implemented source files and live UI screens in [docs/SCREENSHOT_GALLERY.md](SCREENSHOT_GALLERY.md).

| # | Chapter | Duration | Key Files & Routes Highlighted | Visual Cue / Live Action |
|---|---|---|---|---|
| 1 | **Problem & Product Vision** | 0:45 | `frontend/src/pages/LandingPage.jsx`, `README.md` | Show landing page (`landing.png`) contrasting static BI dashboards vs evidence-backed AI investigations. |
| 2 | **Repository & Architecture Tour** | 1:15 | `docs/architecture/01-system-architecture.md`, `backend/main.py` | Walk through modular monolith layout, PostgreSQL (`pgvector`), per-user SQLite cache, and SSE + polling design. |
| 3 | **Authentication & BYOK Key Security** | 1:00 | `backend/auth/auth_router.py`, `backend/utils/encryption.py`, `SettingsPage.jsx` | Show login/register (`login.png`), explain JWT + bcrypt + Fernet encryption on `/settings` (`api-key-settings.png`). |
| 4 | **Data Ingestion & Sanitization** | 1:15 | `backend/uploads/upload_router.py`, `backend/utils/sanitization.py`, `FilesPage.jsx` | Upload `sales.csv` & `customer_reviews.csv` (`uploaded-datasets.png`), point out MIME validation, quality score, and SQLite cache creation. |
| 5 | **Automated Data Profiling & Analytics** | 1:00 | `backend/analytics/analytics_router.py`, `AnalyticsPage.jsx` | Inspect KPIs, missingness bar, time-series plot, and numeric histograms (`analytics-dashboard.png`, `analytics-distributions.png`). |
| 6 | **XGBoost Forecasting Pipeline** | 1:15 | `backend/services/forecast_service.py`, `ForecastPage.jsx` | Explain lag/rolling features + 80/20 holdout MAE/RMSE/MAPE (`xgboost-forecast.png`). |
| 7 | **Isolation Forest Anomaly Detection** | 1:00 | `backend/anomaly/anomaly_router.py`, `AnomalyPage.jsx` | Adjust contamination threshold and inspect ranked outlier records (`isolation-forest-anomalies.png`). |
| 8 | **Batched Async Sentiment Analysis** | 1:00 | `backend/sentiment/sentiment_router.py`, `SentimentPage.jsx` | Demo Quick Text Analyzer + 50-row bulk classification (`sentiment-results.png`) without local PyTorch RAM overhead. |
| 9 | **Collaborative AI Agent Team** | 1:00 | `backend/agents/`, `AgentsPage.jsx` | Trigger executive synthesis across 5 analyst personas (`ai-agents-results.png`). |
| 10 | **RAG Pipeline & PgVector Adapter** | 1:15 | `backend/rag/gemini_embeddings.py`, `backend/vector_store/pgvector_adapter.py`, `ChatPage.jsx` | Show context checkboxes (`rag-chat-interface.png`), explain fail-fast `GeminiEmbeddingError`, dimension checks, and user scoping. |
| 11 | **LangGraph Multi-Agent Investigation Deep Dive** | 1:45 | `backend/orchestration/{graph,router,planner,executor,synthesizer}.py`, `InvestigationWorkspacePage.jsx` | Trace `route_node -> plan_node -> execute_tools_node (Semaphore=3) -> assemble_context_node -> synthesize_node` + UUID citation verification. |
| 12 | **Deterministic Reporting Engine** | 0:50 | `backend/reporting/{service,assembler}.py`, `ReportsPage.jsx` | Show fingerprint deduplication and PDF / Excel / CSV / PPTX rendering. |
| 13 | **Security Controls & Test Suite** | 1:00 | `backend/tests/integration/test_security_audit.py`, `.github/workflows/ci.yml` | Run pytest (`tests/`) + Vitest (`npx vitest run`) highlighting IDOR isolation, SQLite `mode=ro`, and OWASP headers. |
| 14 | **Summary & Roadmap** | 0:30 | `README.md` | Recap verified capabilities and point viewers to clone, run locally, and explore issues/contributing guide. |
