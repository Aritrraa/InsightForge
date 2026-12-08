# Local Development Guide

This guide walks through setting up InsightForge 2.0 from scratch on a fresh development machine (Linux, macOS, or Windows).

---

## 1. Prerequisites

- **Python:** `3.12` (recommended to match CI and `backend/Dockerfile`)
- **Node.js:** `20.x` LTS + `npm`
- **PostgreSQL:** `15+` or `16` with the **`pgvector`** extension installed
  - Option A: Local PostgreSQL with `pgvector` (or local `docker-compose up -d db` using `pgvector/pgvector:pg16` / `ankane/pgvector:v0.5.1`)
  - Option B: Free cloud PostgreSQL on [Neon](https://neon.tech) (has `pgvector` pre-enabled)

---

## 2. Backend Setup

```bash
cd backend
python -m venv venv

# Activate virtual environment:
# Linux / macOS:
source venv/bin/activate
# Windows PowerShell:
# .\venv\Scripts\Activate.ps1

pip install -r requirements.txt
pip install pytest   # Needed for running local backend tests
```

Create `backend/.env` from the template:

```bash
cp .env.example .env   # Windows: copy .env.example .env
```

Generate `SECRET_KEY` and `ENCRYPTION_KEY`:

```bash
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"
python -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```

Edit `backend/.env`:
- Set `DATABASE_URL` to your PostgreSQL connection string (e.g., `postgresql://postgres:password@localhost:5432/insightforge`).
- Paste the generated `SECRET_KEY` and `ENCRYPTION_KEY`.
- Set `STORAGE_BACKEND=local` and `VECTOR_STORE=pgvector`.
- Optionally set `DEFAULT_GROQ_API_KEY` and `DEFAULT_GEMINI_API_KEY` (or leave empty and configure per user in the Settings page).

---

## 3. Database Initialization

Make sure your target PostgreSQL database exists and run Alembic migrations from `backend/`:

```bash
cd backend
alembic upgrade head
```

This creates all 18 relational tables and runs all incremental schema migrations cleanly. `PgVectorAdapter` automatically creates `CREATE EXTENSION IF NOT EXISTS vector` and `document_embeddings` on first vector operation.

---

## 4. Frontend Setup

```bash
cd frontend
cp .env.example .env   # Windows: copy .env.example .env
npm ci
```

Verify `frontend/.env` points to your local backend:

```env
VITE_API_URL=http://localhost:8000
```

---

## 5. Starting Both Servers

**Terminal 1 (Backend):**
```bash
cd backend
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 (Frontend):**
```bash
cd frontend
npm run dev -- --host 127.0.0.1 --port 3000
```

Visit **`http://127.0.0.1:3000`** (Frontend) and **`http://127.0.0.1:8000/docs`** (FastAPI Swagger UI).

---

## 6. Generating Sample Data & Running Tests

Generate synthetic CSV test datasets (`sample_data/*.csv`):

```bash
cd sample_data
python generate_samples.py
```

Run backend and frontend tests:

```bash
# Backend (from backend/)
python -m pytest tests/ -v

# Frontend (from frontend/)
npm test -- --run
npm run build
```

---

## 7. Windows Troubleshooting Notes

- If PowerShell blocks `Activate.ps1`, run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`.
- On Windows, if `pytest.exe` fails due to an absolute interpreter shebang path, invoke pytest directly via Python: `.\venv\Scripts\python.exe -m pytest tests/`.
- See [WINDOWS_SETUP.md](../WINDOWS_SETUP.md) for additional Windows PowerShell helpers.
