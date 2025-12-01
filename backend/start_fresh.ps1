# Start backend with FRESH state - ensure multilingual model loads

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host "STARTING BACKEND WITH MULTILINGUAL MODEL (FRESH STATE)" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host ""

# Navigate to root and activate venv
Set-Location E:\pusdatik2
Write-Host "[1/4] Activating virtual environment..." -ForegroundColor Green
& ".\venv\Scripts\Activate.ps1"

# Navigate to backend
Set-Location backend

# Verify config
Write-Host "[2/4] Verifying configuration..." -ForegroundColor Green
$modelCheck = python -c "from app.config import settings; print(settings.EMBEDDING_MODEL)"
Write-Host "Config Model: $modelCheck" -ForegroundColor Cyan

if ($modelCheck -like "*multilingual*") {
    Write-Host "✅ Multilingual model configured!" -ForegroundColor Green
} else {
    Write-Host "❌ ERROR: Wrong model in config!" -ForegroundColor Red
    Write-Host "Expected: paraphrase-multilingual-MiniLM-L12-v2" -ForegroundColor Yellow
    exit 1
}

# Show cache status
Write-Host ""
Write-Host "[3/4] Checking model cache..." -ForegroundColor Green
$oldModelCache = Get-ChildItem "$env:USERPROFILE\.cache\huggingface\hub" -Recurse -Filter "*all-MiniLM-L6-v2*" -ErrorAction SilentlyContinue
if ($oldModelCache) {
    Write-Host "⚠️  Old model cache still exists!" -ForegroundColor Yellow
} else {
    Write-Host "✅ Old model cache cleared!" -ForegroundColor Green
}

Write-Host ""
Write-Host "[4/4] Starting backend..." -ForegroundColor Green
Write-Host "Watch for this line in startup logs:" -ForegroundColor Yellow
Write-Host "  'Loading embedding model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'" -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend will run on: http://0.0.0.0:5000" -ForegroundColor Cyan
Write-Host "Press CTRL+C to stop" -ForegroundColor Yellow
Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 79) -ForegroundColor Cyan
Write-Host ""

# Start backend
python -m app.main


