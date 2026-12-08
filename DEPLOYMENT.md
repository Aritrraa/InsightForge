# InsightForge 2.0 Deployment Guide

This document describes how to deploy the InsightForge 2.0 modular monolith architecture to cloud providers or run it locally via Docker Compose.

## 1. Target Deployment Architecture
- **Frontend:** Vercel (Hobby Tier) or Netlify (Free Tier)
- **Backend:** Render (Web Service / Docker)
- **Database:** Neon or Supabase PostgreSQL with `pgvector`
- **Object Storage:** Private Supabase Storage bucket (`STORAGE_BACKEND=object`)
- **LLM Providers:** Groq and Google Gemini

## 2. Prerequisites
- A private GitHub repository containing the InsightForge source code.
- Accounts on your chosen database, storage, and hosting providers.
- API keys for Groq and Gemini.

## 3. Database & Storage Setup
1. Provision a PostgreSQL instance with `pgvector` (Neon or Supabase).
2. Enable the vector extension in SQL:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Retrieve your PostgreSQL connection string (`DATABASE_URL`).
4. In Supabase Storage, create a **private** bucket named `files` (ensure public access is disabled).
5. Retrieve your `SUPABASE_URL` and `SUPABASE_KEY` (`service_role` key for backend object access and signed URLs).

## 4. Backend Deployment (Render)
1. Create a new Web Service on Render connected to your GitHub repository.
2. Set the Root Directory to `backend`.
3. Set the Environment to `Docker` (uses `backend/Dockerfile`, runs as non-root user `insightforge`, binds dynamically to `$PORT`).
4. Configure the following Environment Variables:
   - `ENVIRONMENT=production`
   - `DATABASE_URL=postgresql://postgres:[PASSWORD]@[HOST]:5432/postgres?sslmode=require`
   - `SECRET_KEY=<64-hex-char-secret>`
   - `ENCRYPTION_KEY=<44-char-fernet-base64-key>`
   - `STORAGE_BACKEND=object`
   - `SUPABASE_URL=https://your-project.supabase.co`
   - `SUPABASE_KEY=<your-service-role-key>`
   - `SUPABASE_BUCKET=files`
   - `ALLOWED_ORIGINS=https://your-frontend.vercel.app`
   - `DEFAULT_GROQ_API_KEY=<your-groq-key>`
   - `VECTOR_STORE=pgvector`
5. Deploy and verify `/health` returns `{"status":"healthy"}`.

### Running Migrations / Initializing Fresh Schema
On a fresh database, initialize tables and stamp Alembic:
```bash
python -c "from database.connection import engine; from database.models import Base; Base.metadata.create_all(bind=engine)"
alembic stamp head
```
For subsequent incremental migrations:
```bash
alembic upgrade head
```

## 5. Frontend Deployment (Vercel)
1. Create a new Project on Vercel linked to your GitHub repository.
2. Set the Root Directory to `frontend`.
3. Install Command: `npm ci`
4. Build Command: `npm run build`
5. Output Directory: `dist`
6. Add Environment Variable:
   - `VITE_API_URL=https://your-backend-on-render.onrender.com`
7. Deploy.

## 6. Operational Limits & Considerations
- **Render Cold Starts:** Free-tier services spin down after 15 minutes of inactivity (~30–50s initial response).
- **Supabase Pause:** Supabase free-tier projects pause after 1 week of inactivity.
- **Upload Size:** Configured via `MAX_FILE_SIZE_MB` (default `50`).
- **Concurrency:** Bounded by execution and report semaphores to stay within a 512MB RAM budget.

## 7. Local Docker Development
To run PostgreSQL (`pgvector`) and the backend locally using Docker Compose:
```bash
docker-compose up -d --build
```
This starts a local PostgreSQL instance with `pgvector` and the backend API on port `8000` using local storage (`./backend/uploaded_files` and `./backend/reports`).

## 8. Backup & Recovery
- Export your PostgreSQL database periodically using `pg_dump`.
- Before rotating `ENCRYPTION_KEY`, use `backend/scripts/rotate_encryption_key.py` (`--dry-run` first, then `--generate --execute`), which creates an atomic pre-rotation backup in `backend/scratch/backups/`.
