# Script untuk membersihkan data yang tidak perlu
# Tetap mempertahankan: User data & ChromaDB chunks

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Selective Database Cleanup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "This will clean unnecessary data while preserving:" -ForegroundColor Green
Write-Host "  ✅ User accounts (users collection)" -ForegroundColor Green
Write-Host "  ✅ ChromaDB chunks/embeddings (vector data)" -ForegroundColor Green
Write-Host ""
Write-Host "Will clean:" -ForegroundColor Yellow
Write-Host "  🗑️  Old conversations" -ForegroundColor Yellow
Write-Host "  🗑️  Old documents (optional)" -ForegroundColor Yellow
Write-Host "  🗑️  Other unnecessary collections" -ForegroundColor Yellow
Write-Host ""
Write-Host "⚠️  Make sure backend is NOT running!" -ForegroundColor Red
Write-Host ""

$confirm = Read-Host "Continue? (yes/no)"
if ($confirm -ne "yes") {
    Write-Host "❌ Cancelled" -ForegroundColor Yellow
    exit 0
}

Write-Host ""
Write-Host "[1/2] Activating virtual environment..." -ForegroundColor Yellow
& "$PSScriptRoot\venv\Scripts\Activate.ps1"

Write-Host "[2/2] Running selective cleanup..." -ForegroundColor Yellow
Set-Location "$PSScriptRoot\backend"
python selective_cleanup.py

Write-Host ""
Write-Host "✅ Done! You can now start backend:" -ForegroundColor Green
Write-Host "   .\run_backend.ps1" -ForegroundColor Cyan



