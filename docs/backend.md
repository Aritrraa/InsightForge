# Backend Architecture

The backend is a FastAPI application rooted at `backend/main.py`.

---

## Application Entrypoint & Lifecycle (`backend/main.py`)

### Lifespan Startup & Shutdown
During startup (`@asynccontextmanager async def lifespan(app: FastAPI)`):
1. Initializes `app.state.chroma_client = chromadb.PersistentClient(path="./chroma_db")` for optional semantic QA caching (and `VECTOR_STORE=chroma` fallback).
2. Runs **Abandoned Execution Recovery**: any `Execution` stuck in `RECEIVED`, `PLANNING`, `RUNNING`, `EXECUTING`, `COLLECTING_EVIDENCE`, or `SYNTHESIZING` for more than 5 minutes is marked `FAILED` with `{"errors": ["EXECUTION_INTERRUPTED"]}`.
3. Runs **Stale Report Recovery**: any `Report` stuck in `GENERATING` for more than 5 minutes is marked `FAILED` with `GENERATION_INTERRUPTED_BY_SERVER_RESTART`.

### Middleware Stack
- **`CorrelationIdMiddleware` (`asgi-correlation-id`):** Attaches a unique `request_id` to every response and log record.
- **`SecurityHeadersMiddleware`:** Injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, and `Referrer-Policy: strict-origin-when-cross-origin`.
- **`CORSMiddleware`:** Restricts origins using `ALLOWED_ORIGINS` (`settings.get_allowed_origins()`).
- **`GZipMiddleware`:** Compresses payloads >= 1,000 bytes.
- **`SlowAPI` Limiter:** Rate-limits auth (`30/minute`) and compute/LLM endpoints (`5/minute`).

### Global Exception Contract
Validation, HTTP, and unhandled exceptions return a standardized JSON envelope:

```json
{
  "error": {
    "code": "HTTP_ERROR | VALIDATION_ERROR | INTERNAL_ERROR",
    "message": "Human-readable error summary",
    "details": {},
    "request_id": "<correlation-id>"
  }
}
```

---

## Module Breakdown

| Directory | Responsibility | Key Files |
| :--- | :--- | :--- |
| `core/` | Pydantic v2 settings validation (`Settings`) and logging setup | `config.py`, `logger.py` |
| `auth/` | Registration, login, JWT creation/verification, encrypted API key CRUD | `auth_handler.py`, `auth_router.py` |
| `database/` | SQLAlchemy engine (`pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`), ORM models | `connection.py`, `models.py` |
| `uploads/` | Multipart upload streaming to disk, background preprocessing, SQLite cache build, authenticated download/delete | `upload_router.py` |
| `preprocessing/` | CSV/Excel cleaning, column type profiling, quality score, PDF/DOCX extraction | `preprocessor.py` |
| `api/v1/` | Investigation CRUD, source attachment, async query execution, SSE streaming, v1 report generation | `investigations.py`, `executions.py`, `evidence.py`, `sse.py`, `investigation_reports.py`, `health.py`, `schemas.py` |
| `orchestration/` | LangGraph `StateGraph`, hybrid router, planner, bounded executor, context assembler, citation synthesizer | `graph.py`, `router.py`, `planner.py`, `executor.py`, `context_assembler.py`, `evidence_builder.py`, `synthesizer.py`, `state.py` |
| `tools/` | `BaseTool` contract, `ToolRegistry`, and 5 analytical tools | `base.py`, `registry.py`, `sql_tool.py`, `retrieval_tool.py`, `forecast_tool.py`, `anomaly_tool.py`, `sentiment_tool.py` |
| `services/` | `RagService` (NL-to-SQL sandbox, vector retrieval, semantic cache) and `ForecastService` | `rag_service.py`, `forecast_service.py` |
| `vector_store/` | Pluggable vector persistence (`VectorRepository`, `PgVectorAdapter`, `ChromaAdapter`) | `base.py`, `factory.py`, `pgvector_adapter.py`, `chroma_adapter.py`, `migrate_vectors.py` |
| `providers/llm/` | Async HTTP wrappers for Groq and Google Gemini with `tenacity` retry backoff | `base.py`, `factory.py`, `groq.py`, `gemini.py` |
| `reporting/` | Evidence-backed PDF, Excel, CSV rendering and `ReportStorage` abstraction | `assembler.py`, `service.py`, `pdf_renderer.py`, `excel_renderer.py`, `csv_renderer.py`, `chart_renderer.py`, `storage.py` |
| `analytics/`, `forecasting/`, `anomaly/`, `sentiment/`, `rag/`, `agents/`, `reports/` | Legacy/standalone REST routers powering dedicated feature pages | `*_router.py` |
| `utils/` | Shared helpers: DataFrame loader, Fernet crypto, SlowAPI limiter, Supabase HTTP storage client | `dataframe_loader.py`, `encryption.py`, `llm.py`, `rate_limiter.py`, `supabase_storage.py` |

---

## Configuration (`backend/core/config.py`)

`Settings` reads environment variables from `.env` (`case_sensitive=True`). When `ENVIRONMENT=production`, startup explicitly validates that `SECRET_KEY` is not the unsafe default and `ENCRYPTION_KEY` is non-empty. Similarly, `backend/auth/auth_handler.py` fails closed if `SECRET_KEY` is missing on module import.
