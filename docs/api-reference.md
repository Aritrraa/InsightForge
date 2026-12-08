# API Reference & Examples

Interactive OpenAPI/Swagger documentation is served automatically when the backend is running at **`http://127.0.0.1:8000/docs`**.

---

## Base Endpoints & Health

| Method | Path | Auth | Description |
| :--- | :--- | :---: | :--- |
| `GET` | `/` | No | Service status metadata |
| `GET` | `/health` | No | Liveness probe (`{"status": "healthy"}`) |
| `GET` | `/api/v1/health` | No | Versioned health endpoint |

---

## Authentication & API Keys (`/api/auth`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register user (`name`, `email`, `password` >= 8 chars); returns JWT + profile |
| `POST` | `/api/auth/login` | Authenticate via OAuth2 form (`username`, `password`) or JSON; returns Bearer JWT |
| `GET` | `/api/auth/me` | Fetch current authenticated user profile |
| `POST` | `/api/auth/api-keys` | Encrypt (Fernet) and store user `groq` / `gemini` / `openai` key |
| `GET` | `/api/auth/api-keys` | List stored providers (returns metadata only, never plaintext keys) |
| `DELETE` | `/api/auth/api-keys/{provider}` | Remove stored API key |

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=analyst@example.com&password=YourStrongPassword123"
```

---

## Files (`/api/files`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/api/files/upload` | Multipart upload (`.csv`, `.xlsx`, `.xls`, `.pdf`, `.docx`), triggers background profiling + SQLite cache build |
| `GET` | `/api/files/` | List authenticated user's uploaded files |
| `GET` | `/api/files/{file_id}` | Get file metadata and `preprocessing_metadata` |
| `GET` | `/api/files/{file_id}/status` | Check SQLite cache readiness (`ready`, `rebuilding`, `failed`) |
| `GET` | `/api/files/{file_id}/download` | Authenticated download (reconstructs missing local file from object store if configured) |
| `DELETE` | `/api/files/{file_id}` | Delete DB record, local files, SQLite cache table, and remote object |

---

## Investigation Workspace (`/api/v1`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/investigations/` | Create investigation (`title`, optional `summary`) |
| `GET` | `/api/v1/investigations/` | List active investigations for current user |
| `GET` | `/api/v1/investigations/{id}` | Get investigation details |
| `PATCH` | `/api/v1/investigations/{id}` | Update title/summary |
| `DELETE` | `/api/v1/investigations/{id}` | Soft-archive investigation (`status="archived"`) |
| `POST` | `/api/v1/investigations/{id}/sources` | Attach an authorized `UploadedFile` (`source_id`) |
| `POST` | `/api/v1/investigations/{id}/queries` | Submit question (`query`, `provider`, optional `idempotency_key`); max 3 active runs/user |
| `GET` | `/api/v1/executions/{execution_id}` | Poll execution status (`RECEIVED`..`COMPLETED`/`PARTIAL`/`FAILED`) |
| `GET` | `/api/v1/executions/{execution_id}/steps` | List orchestration steps |
| `GET` | `/api/v1/executions/{execution_id}/tool_runs` | List per-tool latency, inputs, outputs, and errors |
| `GET` | `/api/v1/executions/{execution_id}/events?token=<jwt>` | SSE stream of execution transitions |
| `POST` | `/api/v1/executions/{execution_id}/retry` | Retry a `FAILED` or `PARTIAL` execution |
| `GET` | `/api/v1/investigations/{id}/evidence` | List collected evidence items |
| `GET` | `/api/v1/investigations/{id}/findings` | List synthesized findings and cited `evidence_ids` |
| `POST` | `/api/v1/investigations/{id}/reports` | Generate `pdf`, `excel`, or `csv` report (fingerprint-deduplicated) |
| `GET` | `/api/v1/investigations/{id}/reports` | List reports for investigation |
| `GET` | `/api/v1/reports/{report_id}/download` | Download generated report bytes |

```bash
curl -X POST http://127.0.0.1:8000/api/v1/investigations/<INV_ID>/queries \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"query":"Why did revenue drop and what do customer reviews say?","provider":"groq"}'
```

---

## Standalone Tool & Legacy Endpoints

- **Analytics (`/api/analytics`):** `GET /dashboard/{file_id}`, `GET /kpis/{file_id}`, `GET /chart/{file_id}`
- **Forecasting (`/api/forecast`):** `POST /run`, `GET /history`, `GET /{id}`
- **Anomaly (`/api/anomaly`):** `POST /run`, `GET /history`, `GET /{id}`
- **Sentiment (`/api/sentiment`):** `POST /run`, `POST /analyze-text`, `GET /history`
- **RAG & Chat (`/api/rag`):** `POST /ingest`, `POST /chat`, `GET /sessions`, `GET /sessions/{id}/messages`, `DELETE /sessions/{id}`
- **Multi-Agent (`/api/agents`):** `POST /analyze`
- **Standalone Reports (`/api/reports`):** `POST /pdf`, `POST /pptx`, `GET /history`, `GET /download/{report_id}`
