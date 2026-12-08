# InsightForge AI — Windows Setup Script
# Run this from the InsightForgeAI folder in PowerShell:
# .\setup_windows.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  InsightForge AI - Windows Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Fix execution policy
Write-Host "[1/6] Fixing PowerShell execution policy..." -ForegroundColor Yellow
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
Write-Host "  Done." -ForegroundColor Green

# Backend setup
Write-Host ""
Write-Host "[2/6] Setting up backend virtual environment..." -ForegroundColor Yellow
Set-Location backend
python -m venv venv
Write-Host "  Done." -ForegroundColor Green

# Activate venv
Write-Host ""
Write-Host "[3/6] Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"
Write-Host "  Done." -ForegroundColor Green

# Install dependencies
Write-Host ""
Write-Host "[4/6] Installing Python packages (this may take 5-10 minutes)..." -ForegroundColor Yellow
pip install -r requirements.txt --quiet
Write-Host "  Done." -ForegroundColor Green

# Create .env
Write-Host ""
Write-Host "[5/6] Creating .env file..." -ForegroundColor Yellow
if (-Not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    
    # Auto-generate keys
    $secretKey = python -c "import secrets; print(secrets.token_hex(32))"
    $fernetKey = python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    
    # Replace placeholders in .env
    (Get-Content ".env") -replace "your-secret-key-at-least-32-chars-long", $secretKey | Set-Content ".env"
    (Get-Content ".env") -replace "your-fernet-encryption-key-must-be-44-chars-long=", $fernetKey | Set-Content ".env"
    
    Write-Host "  .env created with auto-generated keys!" -ForegroundColor Green
    Write-Host ""
    Write-Host "  ACTION REQUIRED: Open backend\.env and set your DATABASE_URL" -ForegroundColor Red
    Write-Host "  Get a free DB at: https://neon.tech" -ForegroundColor Cyan
} else {
    Write-Host "  .env already exists, skipping." -ForegroundColor Green
}

# Frontend setup
Write-Host ""
Write-Host "[6/6] Installing frontend packages..." -ForegroundColor Yellow
Set-Location ..\frontend
npm install --silent
Write-Host "  Done." -ForegroundColor Green

# Done
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Set DATABASE_URL in backend\.env" -ForegroundColor White
Write-Host "   -> Get free PostgreSQL at https://neon.tech" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Start the backend (Terminal 1):" -ForegroundColor White
Write-Host "   cd backend" -ForegroundColor Cyan
Write-Host "   venv\Scripts\Activate.ps1" -ForegroundColor Cyan
Write-Host "   uvicorn main:app --reload --port 8000" -ForegroundColor Cyan
Write-Host ""
Write-Host "3. Start the frontend (Terminal 2):" -ForegroundColor White
Write-Host "   cd frontend" -ForegroundColor Cyan
Write-Host "   npm run dev" -ForegroundColor Cyan
Write-Host ""
Write-Host "4. Open http://localhost:3000" -ForegroundColor White
Write-Host ""
Write-Host "5. Register -> Settings -> Add Groq API key" -ForegroundColor White
Write-Host "   -> Get free key at https://console.groq.com" -ForegroundColor Gray
Write-Host ""
