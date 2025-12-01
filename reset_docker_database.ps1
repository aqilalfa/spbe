# Script untuk reset database Docker (membersihkan data lama)
# Usage: .\reset_docker_database.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Reset Docker Database (Clean Old Data)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Warning
Write-Host "⚠️  WARNING: This will DELETE all MongoDB data!" -ForegroundColor Red
Write-Host "   All databases, collections, and data will be permanently removed." -ForegroundColor Yellow
Write-Host ""
$confirm = Read-Host "Type 'YES' to confirm deletion"

if ($confirm -ne "YES") {
    Write-Host "❌ Cancelled. No data was deleted." -ForegroundColor Green
    exit 0
}

Write-Host ""
Write-Host "[1/3] Stopping MongoDB container..." -ForegroundColor Yellow
docker-compose stop mongodb
Start-Sleep -Seconds 2

Write-Host "[2/3] Removing MongoDB container..." -ForegroundColor Yellow
docker-compose rm -f mongodb
Start-Sleep -Seconds 1

Write-Host "[3/3] Removing MongoDB volume (old data)..." -ForegroundColor Yellow
$volumeName = "pusdatik2_mongodb_data"
docker volume rm $volumeName 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Volume '$volumeName' removed successfully" -ForegroundColor Green
} else {
    Write-Host "⚠️  Volume may not exist or is in use" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[+] Starting MongoDB with fresh data..." -ForegroundColor Yellow
docker-compose up -d mongodb

Write-Host ""
Write-Host "✅ Done! MongoDB has been reset with fresh data." -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Run: python backend\clean_old_database.py (if needed)" -ForegroundColor White
Write-Host "2. Register new users via API or frontend" -ForegroundColor White
Write-Host ""



