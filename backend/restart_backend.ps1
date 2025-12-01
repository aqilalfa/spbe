# PowerShell script to restart backend with correct environment

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host "RESTARTING BACKEND WITH MULTILINGUAL MODEL" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan

# Ensure we're in the right directory
Set-Location E:\pusdatik2

# Activate virtual environment
Write-Host "`n[1/4] Activating virtual environment..." -ForegroundColor Green
& ".\venv\Scripts\Activate.ps1"

# Navigate to backend
Write-Host "[2/4] Navigating to backend directory..." -ForegroundColor Green
Set-Location backend

# Show config (verify multilingual model)
Write-Host "[3/4] Verifying configuration..." -ForegroundColor Green
Write-Host "Embedding Model: " -NoNewline
python -c "from app.config import settings; print(settings.EMBEDDING_MODEL)"

# Start backend
Write-Host "`n[4/4] Starting backend server..." -ForegroundColor Green
Write-Host "Backend will run on: http://0.0.0.0:5000" -ForegroundColor Cyan
Write-Host "Press CTRL+C to stop`n" -ForegroundColor Yellow

# Run with explicit reload to ensure config is reloaded
uvicorn app.main:app --reload --host 0.0.0.0 --port 5000


