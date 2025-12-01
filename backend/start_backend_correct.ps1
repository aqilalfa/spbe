# PowerShell script to start backend with CORRECT method (python -m)

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host "STARTING BACKEND WITH MULTILINGUAL MODEL" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan

# Ensure we're in the right directory
$originalDir = Get-Location
Set-Location E:\pusdatik2

# Activate virtual environment
Write-Host "`n[1/3] Activating virtual environment..." -ForegroundColor Green
& ".\venv\Scripts\Activate.ps1"

# Navigate to backend
Write-Host "[2/3] Navigating to backend directory..." -ForegroundColor Green
Set-Location backend

# Verify config BEFORE starting
Write-Host "[3/3] Verifying embedding model configuration..." -ForegroundColor Green
$modelCheck = python -c "from app.config import settings; print(settings.EMBEDDING_MODEL)"
Write-Host "Current Model: $modelCheck" -ForegroundColor Cyan

if ($modelCheck -like "*multilingual*") {
    Write-Host "✅ Multilingual model configured correctly!" -ForegroundColor Green
} else {
    Write-Host "⚠️  WARNING: Still using old model!" -ForegroundColor Red
    Write-Host "Expected: paraphrase-multilingual-MiniLM-L12-v2" -ForegroundColor Yellow
    Write-Host "You may need to restart your terminal to reload config!" -ForegroundColor Yellow
}

Write-Host "`nStarting backend with python -m app.main..." -ForegroundColor Green
Write-Host "Backend will run on: http://0.0.0.0:5000 (your usual port)" -ForegroundColor Cyan
Write-Host "Press CTRL+C to stop`n" -ForegroundColor Yellow

# Start using YOUR usual method
python -m app.main


