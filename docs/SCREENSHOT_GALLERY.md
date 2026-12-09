# InsightForge 2.0 — Visual Screenshot Gallery

All **18** screenshots below were captured live from a running local instance of **InsightForge 2.0** (`1440x900` desktop viewport, zero DevTools) using synthetic sample datasets (`sales.csv`, `customer_reviews.csv`, and `market_report.pdf`) and a synthetic demo account (`Demo Analyst`).

> [!IMPORTANT]
> - **RAG Vector Ingestion / Retrieval Scope:** `rag-chat-interface.png` shows the live RAG Chatbot UI and source-selection checkboxes only. Live document embedding (`/api/rag/ingest` -> `GeminiEmbeddings`) and semantic PDF retrieval (`DocumentRetrievalTool`) were **not** executed during screenshot capture because no Google Gemini API key (`GEMINI_API_KEY`) was configured in this local environment.
> - **Preserved Capture Note:** `investigation-workspace.png` and `api-key-settings.png` were preserved cleanly from the live local UI capture prior to the final pre-release schema/provider parity fixes (`FindingResponse.summary`/`key_points`, `EvidenceResponse.investigation_id`, and marking OpenAI explicitly `PLANNED` on `/settings`), which are verified by subsequent backend and frontend regression suites.

---

## 1. Landing Page & Authentication (`01-authentication/`)

### Editorial Landing Page
![InsightForge Landing Page](screenshots/01-authentication/landing.png)
- **What this screen shows:** Product positioning, value proposition, and a static preview of multi-agent investigation synthesis.
- **User action:** Browse capabilities and navigate to Login (`/login`) or Registration (`/register`).
- **Frontend component:** `frontend/src/pages/LandingPage.jsx`.

### Console Login
![Console Login](screenshots/01-authentication/login.png)
- **What this screen shows:** JWT-backed email/password sign-in console (`SIGN IN TO CONSOLE`).
- **User action:** Authenticate with registered credentials.
- **Backend flow:** `POST /api/auth/login` validates bcrypt password hashes and issues HS256 JWT tokens (`backend/auth/auth_router.py`, `backend/auth/auth_handler.py`).

### Account Registration
![Account Registration](screenshots/01-authentication/register.png)
- **What this screen shows:** New researcher account registration form with password complexity rules.
- **User action:** Register a new workspace user and receive an initial session token.
- **Backend flow:** `POST /api/auth/register` validates `EmailStr`, password complexity, and creates a `User` row in PostgreSQL.

---

## 2. Executive Dashboard (`02-dashboard/`)

### Populated Workspace Dashboard
![Populated Dashboard](screenshots/02-dashboard/dashboard-overview.png)
- **What this screen shows:** Top-level telemetry (`3` Data Files, `1` Forecasts Run, `1` Anomaly Scans) and navigation cards across workspace modules.
- **User action:** Launch into Data Files, Analytics, Forecasting, Sentiment, Anomaly Detection, RAG Chatbot, AI Agents, or Reports.
- **Backend flow:** Aggregates counts via authenticated endpoints (`/api/files/`, `/api/forecast/history`, `/api/sentiment/history`, `/api/anomaly/history`).

---

## 3. Data Ingestion & Management (`03-data-ingestion/`)

### Dataset Upload Dropzone
![Upload Interface](screenshots/03-data-ingestion/upload-interface.png)
- **What this screen shows:** Drag-and-drop file upload interface supporting `.csv`, `.xlsx`, `.xls`, `.pdf`, and `.docx` files.
- **User action:** Select or drop files to upload and trigger automated schema/quality preprocessing.
- **Backend flow:** `POST /api/files/upload` validates MIME/file size, sanitizes CSV formula prefixes (`utils/sanitization.py`), persists storage, profiles columns, and creates per-user SQLite cache tables (`backend/uploads/upload_router.py`).

### Uploaded Datasets Catalog
![Uploaded Datasets](screenshots/03-data-ingestion/uploaded-datasets.png)
- **What this screen shows:** Active dataset inventory displaying `market_report.pdf`, `customer_reviews.csv` (`1,000 rows`, `100%` data quality), and `sales.csv` (`912 rows`, `99.7%` data quality) all marked `Ready`, with chat-ingestion and deletion controls.
- **User action:** Inspect schema readiness, trigger chat indexing (`ADD TO CHAT`, requires Gemini API key), or delete files.
- **Backend flow:** `GET /api/files/` returns user-scoped `UploadedFile` metadata; `DELETE /api/files/{id}` deletes stored files and vector chunks cleanly.

---

## 4. Automated Data Analytics (`04-data-analytics/`)

### KPI Summary & Time-Series Explorer
![Analytics Dashboard](screenshots/04-data-analytics/analytics-dashboard.png)
- **What this screen shows:** Automated dataset KPI cards, missing-value data quality bar, and interactive time-series trend rendered with Chart.js on `sales.csv`.
- **User action:** Switch uploaded tabular datasets to inspect metric totals, means, and temporal trends.
- **Backend flow:** `GET /api/analytics/dashboard/{file_id}` profiles numeric/datetime columns in Python/Pandas (`backend/analytics/analytics_router.py`).

### Numeric Histograms & Categorical Distributions
![Analytics Distributions](screenshots/04-data-analytics/analytics-distributions.png)
- **What this screen shows:** Histogram buckets (`np.histogram`, 10 bins) and categorical value distributions below the primary KPI panel.
- **User action:** Inspect feature skew, numeric spread, and category frequency breakdowns.
- **Backend flow:** Returned within `/api/analytics/dashboard/{file_id}` alongside numeric/categorical summary statistics.

---

## 5. Time-Series Forecasting (`08-forecasting/`)

### XGBoost Regression & Holdout Evaluation
![XGBoost Forecast](screenshots/08-forecasting/xgboost-forecast.png)
- **What this screen shows:** Forecast configuration paired with 80/20 chronological holdout evaluation (`MAE: 2,298.85`, `RMSE: 2,575.15`, `MAPE: 11.61`, `Next Period: 16,708.55`) and projected series with 95% confidence bounds (`Chart.js`).
- **User action:** Choose dataset, date column, target metric column, and horizon periods (`30`), then run prediction.
- **Backend/ML module:** `POST /api/forecast/run` (`backend/services/forecast_service.py`) engineers calendar, lag (`lag_1`, `lag_7`), and rolling-mean features and fits `xgb.XGBRegressor`.

---

## 6. Multivariate Anomaly Detection (`09-anomaly-detection/`)

### Isolation Forest Outlier Scan
![Isolation Forest Anomalies](screenshots/09-anomaly-detection/isolation-forest-anomalies.png)
- **What this screen shows:** Anomaly detection scan across `912` records flagging `46` outliers (`5.04%` at contamination `0.05`) along with a sortable anomalous-records inspection table.
- **User action:** Adjust contamination threshold (`0.01`-`0.20`), toggle numeric feature columns, and run scan.
- **Backend/ML module:** `POST /api/anomaly/run` (`backend/anomaly/anomaly_router.py`) caps to 5,000 sampled rows, median-imputes, standardizes via `StandardScaler`, and executes `sklearn.ensemble.IsolationForest`.

---

## 7. Sentiment Classification (`10-sentiment-analysis/`)

### Single-Text & Bulk Review Classification
![Sentiment Results](screenshots/10-sentiment-analysis/sentiment-results.png)
- **What this screen shows:** Live Quick Text Analyzer output (`POSITIVE`, `95.0% confidence`) plus Bulk File Analysis over `customer_reviews.csv` (`50` reviews: `62%` Positive, `16%` Neutral, `22%` Negative) rendered as a Doughnut chart and sample prediction rows.
- **User action:** Test ad-hoc review copy or score batch CSV text columns via Groq Chat Completions.
- **Backend/AI module:** `POST /api/sentiment/analyze-text` and `POST /api/sentiment/run` (`backend/sentiment/sentiment_router.py`).

---

## 8. Multi-Agent Executive Analysis (`06-agent-workflow/`)

### Collaborative AI Agent Team Output
![AI Agents Results](screenshots/06-agent-workflow/ai-agents-results.png)
- **What this screen shows:** Live Groq-generated `CEO EXECUTIVE SUMMARY` JSON response anchored alongside five analyst persona cards (`Data Analyst`, `Forecast Agent`, `Sentiment Agent`, `Anomaly Agent`, `CEO Advisor`).
- **User action:** Select provider and target datasets, choose a prompt, and run collaborative synthesis.
- **Backend/AI module:** `POST /api/agents/analyze` (`backend/agents/agents_router.py`).

---

## 9. RAG Chatbot Interface (`05-ai-assistant/`)

### Context-Scoped Conversational UI (Interface Only)
![RAG Chat Interface](screenshots/05-ai-assistant/rag-chat-interface.png)
- **What this screen shows:** Multi-session sidebar, LLM provider dropdown, active context-file checkboxes (`market_report.pdf`, `customer_reviews.csv`, `sales.csv`), and conversational prompt composer. **This screen shows UI layout only—live Gemini embeddings/retrieval were not executed without a `GEMINI_API_KEY`.**
- **User action:** Check context files and submit conversational questions when provider keys are configured.
- **Backend module:** `POST /api/rag/chat` (`backend/rag/rag_router.py`) backed by `VectorRepository` (`PgVectorAdapter` / `ChromaAdapter`) and `GeminiEmbeddings`.

---

## 10. Investigation Workspace (`11-investigations/`)

### Opened Investigation, Findings & Evidence Inspector
![Investigation Workspace](screenshots/11-investigations/investigation-workspace.png)
- **What this screen shows:** Left Investigations sidebar list, opened `"New Investigation 12/9/2026"` with `Export` button, submitted query (`"What is total revenue by region?"`), rendered `Analysis Finding` card with `[Ref 1]` citation link, and `Evidence Inspector` panel (`investigation-workspace.png` preserves the live capture prior to the Phase 3 API/UI alignment where `FindingResponse` added parsed `summary`/`key_points`/`limitations` and `EvidenceResponse` added `investigation_id`, `source_name`, `tool_used`).
- **User action:** Create investigations, attach sources, submit multi-tool prompts, inspect findings, and export reports.
- **Backend flow:** `/api/v1/investigations`, `/api/v1/investigations/{id}/queries`, `/api/v1/investigations/{id}/executions`, `/api/v1/investigations/{id}/findings`, and `/api/v1/investigations/{id}/evidence`.

### Investigation Report History
![Investigation Report History](screenshots/11-investigations/investigation-report-history.png)
- **What this screen shows:** Investigations workspace displaying the populated `Report History` drawer at bottom right (`Investigation Report — PDF`, `Generated: 12/8/2026`, `Download` action).
- **User action:** Generate and download compiled PDF/Excel/CSV/PPTX reports bound to the active investigation.
- **Backend flow:** `POST /api/v1/investigations/{id}/reports` and `GET /api/v1/investigations/{id}/reports` (`backend/api/v1/investigation_reports.py`, `backend/reporting/`).

---

## 11. Standalone Reports Generator (`12-reports/`)

### Report Generator Configuration
![Reports Configuration](screenshots/12-reports/reports-configuration.png)
- **What this screen shows:** Standalone `/reports` interface displaying `REPORT TITLE *` (`Q3 Business Performance Brief`), optional dataset selector (`DATA FILE`), optional `AI INSIGHTS` textarea, and `DOWNLOAD PDF` / `DOWNLOAD POWERPOINT` actions.
- **User action:** Configure report metadata, optionally link a dataset and agent summary, and trigger document export.
- **Backend module:** `POST /api/reports/generate-pdf` and `POST /api/reports/generate-pptx` (`backend/reports/reports_router.py`).

### Generated Reports & Download History
![Reports Generated History](screenshots/12-reports/reports-generated-history.png)
- **What this screen shows:** Post-generation state on `/reports` with `REPORT HISTORY` populated (`Q3 Business Performance Brief` PDF and `Investigation Report` PDF), active `PDF` badges, and download triggers with zero spinners or errors.
- **User action:** Re-download previously compiled PDF exports from user-scoped history.
- **Backend module:** `GET /api/reports/history` and `GET /api/reports/download/{report_id}`.

---

## 12. BYOK API Key Settings (`13-settings/`)

### Encrypted Provider Key Management
![Settings BYOK](screenshots/13-settings/api-key-settings.png)
- **What this screen shows:** Clean Bring-Your-Own-Key configuration cards for saving and deleting personal provider keys without exposing stored values in browser responses. *(Note: Preserved screenshot from initial UI capture; `/settings` was subsequently updated to label OpenAI as `PLANNED` with saving disabled until an OpenAI adapter is implemented.)*
- **User action:** Paste a provider API key, save it encrypted, or revoke saved keys.
- **Security module:** `POST /api/auth/api-keys` encrypts submitted keys at rest via Fernet (`backend/utils/encryption.py`).
