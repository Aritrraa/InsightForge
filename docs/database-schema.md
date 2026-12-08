# Database Schema & Migrations

InsightForge 2.0 stores relational entities and vector embeddings in **PostgreSQL (`pgvector`)** via SQLAlchemy 2.0 ORM (`backend/database/models.py`), and uses per-user **SQLite** databases (`uploaded_files/<user_id>/cache.db`) as an ephemeral analytical query cache for uploaded CSV/Excel datasets.

---

## Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ api_keys : owns
    users ||--o{ uploaded_files : uploads
    users ||--o{ investigations : owns
    users ||--o{ reports : generates
    users ||--o{ chat_sessions : owns
    users ||--o{ forecast_results : runs
    users ||--o{ sentiment_results : runs
    users ||--o{ anomaly_results : runs

    investigations ||--o{ investigation_sources : attaches
    uploaded_files ||--o{ investigation_sources : attached_as
    investigations ||--o{ messages : contains
    investigations ||--o{ executions : runs
    investigations ||--o{ steps : tracks
    investigations ||--o{ findings : produces
    investigations ||--o{ evidence : collects
    investigations ||--o{ reports : exports

    executions ||--o{ steps : owns
    steps ||--o{ tool_runs : dispatches
    tool_runs ||--o{ evidence : produces
    uploaded_files ||--o{ evidence : referenced_by

    findings ||--o{ finding_evidence : cites
    evidence ||--o{ finding_evidence : cited_in

    chat_sessions ||--o{ chat_messages : contains
```

---

## Table Catalog

### 1. Authentication & File Management
- **`users`**: `id` (UUID PK), `email` (unique indexed), `name`, `hashed_password`, `role` (`admin` | `user` | `viewer`), `is_active`, `created_at`, `updated_at`.
- **`api_keys`**: `id` (UUID PK), `user_id` (FK → `users.id`), `provider` (`groq` | `gemini` | `openai`), `encrypted_key` (Fernet ciphertext), `is_active`, `created_at`.
- **`uploaded_files`**: `id` (UUID PK), `user_id` (FK), `original_name`, `stored_name`, `file_type` (`csv` | `excel` | `pdf` | `docx`), `file_size`, `file_path`, `row_count`, `column_count`, `columns` (JSON metadata), `data_quality_score`, `preprocessing_metadata` (JSON), `is_processed`, `cache_status` (`ready` | `rebuilding` | `failed`), `created_at`.

### 2. Investigation Workspace (InsightForge 2.0 Core)
- **`investigations`**: `id` (UUID PK), `user_id` (FK), `title`, `status` (`active` | `archived`), `summary`, `created_at`, `updated_at`.
- **`investigation_sources`**: Composite PK (`investigation_id`, `source_id`), `role_label`, `is_active`, `attached_at`.
- **`messages`**: `id`, `investigation_id`, `role` (`user` | `assistant` | `system`), `content`, `created_at`.
- **`executions`**: `id`, `investigation_id`, `user_id`, `query`, `status` (`RECEIVED` | `PLANNING` | `EXECUTING` | `PARTIAL` | `COMPLETED` | `FAILED`), `started_at`, `completed_at`, `warnings` (JSON), `error_metadata` (JSON), `finding_id` (FK → `findings.id`), `idempotency_key` (indexed).
- **`steps`**: `id`, `investigation_id`, `execution_id` (FK → `executions.id`), `sequence_order`, `step_type` (`planning` | `tool_execution` | `synthesis`), `status`, `error_message_safe`, `started_at`, `completed_at`, `created_at`.
- **`tool_runs`**: `id`, `step_id` (FK), `investigation_id` (FK), `tool_id`, `status`, `input_json`, `output_summary_json`, `error_metadata`, `started_at`, `completed_at`, `latency_ms`.
- **`evidence`**: `id`, `investigation_id`, `tool_run_id` (FK), `source_id` (FK), `evidence_type`, `content_excerpt`, `artifact_reference`, `location_json`, `metadata_json`, `created_at`.
- **`findings`**: `id`, `investigation_id`, `title`, `body`, `finding_type`, `status`, `created_at`, `updated_at`.
- **`finding_evidence`**: Composite PK (`finding_id`, `evidence_id`) linking claims to supporting evidence.

### 3. Reports & Standalone Analytics
- **`reports`**: `id`, `investigation_id` (nullable FK), `user_id` (FK), `title`, `report_type` (`pdf` | `excel` | `csv` | `pptx`), `status`, `file_path`, `file_size`, `report_version`, `generation_error`, `configuration` (JSON including deduplication `fingerprint`), `extra_data`, `created_at`, `completed_at`.
- **`forecast_results`**, **`sentiment_results`**, **`anomaly_results`**, **`chat_sessions`**, **`chat_messages`**: Persisted outputs for standalone module pages.

### 4. Vector Store Table (`pgvector` — Managed by `PgVectorAdapter`)
Created automatically by `PgVectorAdapter._ensure_table_exists()` (`CREATE EXTENSION IF NOT EXISTS vector`):
- **`document_embeddings`**: `id` (VARCHAR PK), `user_id` (UUID indexed), `collection_name` (indexed), `source_id` (indexed), `document` (TEXT), `metadata_json` (JSONB), `embedding_provider`, `embedding_model`, `dimension` (INT), `embedding` (`vector`), `created_at`.

---

## Alembic Migrations

Migrations live in `backend/alembic/versions/` and run cleanly on both brand-new databases and pre-existing deployments via idempotent schema inspection:

1. `17ddbc08eef8_initial_baseline_with_foreign_key_.py` — Creates base legacy tables (if missing) and foreign-key indexes.
2. `aa21d82f50ce_phase_1_foundation.py` — Creates Investigation Workspace tables (`investigations`, `findings`, `investigation_sources`, `messages`, `steps`, `tool_runs`, `evidence`, `finding_evidence`).
3. `52458c42db26_add_executions_and_execution_id_to_steps.py` — Creates `executions` table (if missing) and adds `steps.execution_id` + index + FK.
4. `64b6b4bb49a9_add_idempotency_key.py` — Adds `executions.idempotency_key` + index.
5. `9f4a2e1c7b03_sync_report_columns.py` — Syncs v1 `reports` metadata columns (`investigation_id`, `status`, `file_size`, `report_version`, `generation_error`, `configuration`, `completed_at`).

Run migrations from `backend/`:

```bash
alembic upgrade head
```
