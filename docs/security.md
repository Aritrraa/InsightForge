# Authentication & Security Architecture

InsightForge 2.0 enforces defense-in-depth across authentication, secret encryption, multi-tenant authorization, SQL execution, prompt handling, and report exports.

---

## 1. Authentication & Fail-Closed Boot (`backend/auth/auth_handler.py`)

- **Password Hashing:** Uses `passlib.context.CryptContext(schemes=["bcrypt"])` with `pwd_context.dummy_verify()` on nonexistent emails to mitigate timing-based user enumeration. Registration enforces >= 8 non-whitespace characters.
- **JWT Signing:** Uses `HS256` tokens (`python-jose`) carrying `sub` (user UUID) and `exp` claims.
- **Fail-Closed Startup:** Importing `auth_handler.py` raises `RuntimeError` immediately if `SECRET_KEY` is missing or matches an unsafe placeholder. In `ENVIRONMENT=production`, `core/config.py` also verifies `ENCRYPTION_KEY` is configured.

---

## 2. Encrypted API Key Storage & Key Rotation (`backend/utils/encryption.py`)

- User-supplied Groq/Gemini/OpenAI keys are encrypted before database persistence using `cryptography.fernet.Fernet` (`ENCRYPTION_KEY`).
- **Safe Rotation (`backend/scripts/rotate_encryption_key.py`):** Never replace `ENCRYPTION_KEY` directly in `.env` if `api_keys` rows exist. Use the rotation script:
  1. Validate decryption of all stored keys (`--dry-run`, default mode).
  2. Snapshot a pre-rotation backup (`backend/scratch/backups/api_keys_backup_<timestamp>.json`) and re-encrypt inside an atomic SQLAlchemy transaction (`--generate --execute`).
  3. Update `ENCRYPTION_KEY` in `.env` and restart the backend.

---

## 3. Multi-Tenant Authorization & Ownership Isolation

All sensitive resources scope queries strictly to `current_user.id`:
- **Files:** `UploadedFile.user_id == current_user.id` + per-user upload subdirectories (`uploaded_files/<user_id>/`) + per-user SQLite cache (`cache.db`).
- **Investigations, Executions, Evidence, Findings, Reports:** Verified via `Investigation.user_id == current_user.id` or `Execution.user_id == current_user.id` before read, query submission, retry, report generation, or download.
- **Vector Store:** Scoped to `user_<uid_prefix>` collections and authorized `source_ids`.

---

## 4. NL-to-SQL Sandboxing (`backend/services/rag_service.py`)

- **Static Guardrails (`RagService.validate_sql`):**
  - Blocks multi-statement SQL (`;`).
  - Allows only statements starting with `SELECT` or `WITH`.
  - Rejects dangerous keywords (`attach`, `pragma`, `drop`, `delete`, `update`, `insert`, `alter`, `vacuum`, `create`, `replace`, `exec`, `execute`, `load_extension`, `sqlite_master`, `sqlite_schema`, `sqlite_temp_master`, `sqlite_temp_schema`).
  - Requires the authorized table identifier (`file_<uuid>`) to appear in the query.
- **Read-Only Runtime Execution:** Opens SQLite strictly via URI `file:<path>?mode=ro` using `aiosqlite`, paired with a `5.0s` `conn._conn.interrupt` timer.

---

## 5. Prompt Injection, Formula Injection & Rate Limiting

- **Prompt Injection Defense:** Document excerpts and tabular previews injected into LLM prompts (`agents_router.py`, `rag_service.py`, `synthesizer.py`) are wrapped in `<RAW_DATA>...</RAW_DATA>` delimiters with explicit system instructions to treat content strictly as passive data.
- **CSV/Excel Formula Injection Prevention:** `ExcelRenderer` and `CSVRenderer` neutralize cells starting with `=`, `+`, `-`, or `@` to prevent spreadsheet formula execution on download.
- **Security Headers & Rate Limiting:** `SecurityHeadersMiddleware` adds `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`, and `Referrer-Policy`. `SlowAPI` throttles auth endpoints (`30/minute`) and heavy LLM/ML endpoints (`5/minute`).
