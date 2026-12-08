# InsightForge AI — Windows Setup Guide (PowerShell)

## ⚠️ Important: Windows uses different commands than Linux/Mac

---

## STEP 1 — Backend Setup

Open **PowerShell** or **Command Prompt** in the `InsightForgeAI` folder:

```powershell
cd backend
```

### Create virtual environment
```powershell
python -m venv venv
```

### Activate virtual environment (PowerShell)
```powershell
venv\Scripts\Activate.ps1
```

> If you get a permissions error, run this first:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```
> Then try again:
> ```powershell
> venv\Scripts\Activate.ps1
> ```

### If using Command Prompt (cmd.exe) instead of PowerShell:
```cmd
venv\Scripts\activate.bat
```

### Install dependencies
```powershell
pip install -r requirements.txt
```

### Set up environment file
```powershell
copy .env.example .env
```
Then open `.env` in Notepad and fill in your values:
```powershell
notepad .env
```

### Generate secret keys (run these, copy the output into .env)
```powershell
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"
python -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```

### Start the backend server
```powershell
uvicorn main:app --reload --port 8000
```

---

## STEP 2 — Frontend Setup

Open a **NEW PowerShell window** (keep backend running):

```powershell
cd InsightForgeAI\frontend
npm install
npm run dev
```

Open browser: http://localhost:3000

---

## STEP 3 — Database Options

### Option A: Neon (Recommended — free cloud, no install)
1. Go to https://neon.tech → Sign up free
2. Create project → Copy connection string
3. Paste into `.env` as `DATABASE_URL`

Example `.env` line:
```
DATABASE_URL=postgresql://neondb_owner:abc123@ep-xxx.us-east-1.aws.neon.tech/neondb?sslmode=require
```

### Option B: Local PostgreSQL on Windows
1. Download from https://www.postgresql.org/download/windows/
2. Install with default settings (remember the password you set)
3. After install, open pgAdmin or run:
```powershell
psql -U postgres -c "CREATE DATABASE insightforge;"
```
4. Set in `.env`:
```
DATABASE_URL=postgresql://postgres:yourpassword@localhost/insightforge
```

---

## STEP 4 — Generate Sample Data

```powershell
cd InsightForgeAI\sample_data
python generate_samples.py
```

This creates 4 CSV files you can upload to test all modules.

---

## Full .env Template (fill this in)

```env
DATABASE_URL=postgresql://user:password@host/insightforge
SECRET_KEY=<output from secrets command above>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080
ENCRYPTION_KEY=<output from Fernet command above>
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
UPLOAD_DIR=./uploaded_files
MAX_FILE_SIZE_MB=50
DEFAULT_GROQ_API_KEY=
DEFAULT_GEMINI_API_KEY=
GROQ_MODEL=llama3-8b-8192
```

---

## Common Windows Errors & Fixes

### Error: `venv\Scripts\Activate.ps1 cannot be loaded`
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Error: `python is not recognized`
- Download Python from https://python.org/downloads
- During install, CHECK ✅ "Add Python to PATH"
- Restart PowerShell after installing

### Error: `npm is not recognized`
- Download Node.js from https://nodejs.org (LTS version)
- Restart PowerShell after installing

### Error: `pip install` fails on `psycopg2-binary`
```powershell
pip install psycopg2-binary --no-cache-dir
```
If still fails, use the pure-python version:
```powershell
pip install psycopg2cffi
```

### Error: `prophet` install fails
Prophet needs C++ build tools on Windows:
1. Download Visual Studio Build Tools: https://visualstudio.microsoft.com/visual-cpp-build-tools/
2. Install "C++ build tools" workload
3. Then retry: `pip install prophet`

OR skip prophet and use only XGBoost (edit `forecast_router.py` default model to `xgboost`)

### Error: `torch` install is slow / large
PyTorch is ~2GB. If it times out:
```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

---

## Quick Commands Reference (Windows vs Mac/Linux)

| Action | Mac/Linux | Windows PowerShell |
|--------|-----------|-------------------|
| Activate venv | `source venv/bin/activate` | `venv\Scripts\Activate.ps1` |
| Copy file | `cp .env.example .env` | `copy .env.example .env` |
| Run commands together | `cmd1 && cmd2` | Run them separately |
| List files | `ls` | `dir` or `ls` |
| Remove file | `rm file` | `del file` or `Remove-Item file` |

---

## Recommended Terminal: Windows Terminal

Download **Windows Terminal** from Microsoft Store — much better than default PowerShell.
Also consider using **Git Bash** (comes with Git for Windows) which supports Linux commands including `&&`.

Download Git for Windows: https://gitforwindows.org
With Git Bash you can use the original Linux/Mac commands directly.

