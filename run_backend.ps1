# YeLLMe Backend Startup Script
# This script activates venv and runs the backend application

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  YeLLMe Backend Application Starter" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Activate virtual environment
Write-Host "[1/4] Activating virtual environment..." -ForegroundColor Yellow
& "$PSScriptRoot\venv\Scripts\Activate.ps1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to activate virtual environment" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Step 2: Change to backend directory
Write-Host "[2/4] Changing to backend directory..." -ForegroundColor Yellow
Set-Location "$PSScriptRoot\backend"
Write-Host "✓ Current directory: $(Get-Location)" -ForegroundColor Green
Write-Host ""

# Step 3: Check Docker services (optional)
Write-Host "[3/4] Checking Docker services..." -ForegroundColor Yellow
$mongodb = docker ps --filter "name=yellme_mongodb" --format "{{.Names}}" 2>$null
$redis = docker ps --filter "name=yellme_redis" --format "{{.Names}}" 2>$null

if ($mongodb -and $redis) {
    Write-Host "✓ Docker services (MongoDB, Redis) are running" -ForegroundColor Green
} else {
    Write-Host "⚠ Warning: Some Docker services may not be running" -ForegroundColor Yellow
    Write-Host "  Run: docker-compose up -d mongodb redis" -ForegroundColor Yellow
}
Write-Host ""

# Step 4: Start the application
Write-Host "[4/4] Starting FastAPI application..." -ForegroundColor Yellow
Write-Host "Server will start at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "API Docs: http://localhost:5000/api/docs" -ForegroundColor Cyan
Write-Host "Health Check: http://localhost:5000/api/health" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Magenta
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Use helper script if available, otherwise direct
if (Test-Path ".\backend\run_backend.py") {
    python backend\run_backend.py
} else {
    python -m app.main
}
