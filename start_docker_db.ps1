# Quick Script to Start Docker Databases (MongoDB, Redis, ChromaDB)
# Run this from project root

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "🐳 STARTING DOCKER DATABASES" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
Write-Host "🔍 Checking Docker status..." -ForegroundColor Cyan

try {
    $dockerStatus = docker info 2>&1
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Docker is not running!" -ForegroundColor Red
        Write-Host ""
        Write-Host "📋 Solution:" -ForegroundColor Yellow
        Write-Host "   1. Open Docker Desktop" -ForegroundColor White
        Write-Host "   2. Wait for Docker to start (whale icon in system tray)" -ForegroundColor White
        Write-Host "   3. Run this script again" -ForegroundColor White
        Write-Host ""
        exit 1
    }
    
    Write-Host "✅ Docker is running!" -ForegroundColor Green
}
catch {
    Write-Host "❌ Docker is not installed or not running!" -ForegroundColor Red
    Write-Host ""
    Write-Host "📋 Install Docker Desktop:" -ForegroundColor Yellow
    Write-Host "   https://www.docker.com/products/docker-desktop" -ForegroundColor White
    Write-Host ""
    exit 1
}

Write-Host ""
Write-Host "🚀 Starting database containers..." -ForegroundColor Cyan
Write-Host ""

# Start only database services (not backend)
docker-compose up -d mongodb redis chromadb

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "=" -NoNewline -ForegroundColor Cyan
    Write-Host ("=" * 69) -ForegroundColor Cyan
    Write-Host "✅ DATABASES STARTED SUCCESSFULLY!" -ForegroundColor Green
    Write-Host "=" -NoNewline -ForegroundColor Cyan
    Write-Host ("=" * 69) -ForegroundColor Cyan
    Write-Host ""
    
    # Show running containers
    Write-Host "📦 Running containers:" -ForegroundColor Cyan
    docker-compose ps
    
    Write-Host ""
    Write-Host "🔗 Services available at:" -ForegroundColor Yellow
    Write-Host "   - MongoDB:  " -NoNewline -ForegroundColor White
    Write-Host "mongodb://admin:adminpassword@localhost:27017" -ForegroundColor Green
    Write-Host "   - Redis:    " -NoNewline -ForegroundColor White
    Write-Host "redis://localhost:6379" -ForegroundColor Green
    Write-Host "   - ChromaDB: " -NoNewline -ForegroundColor White
    Write-Host "http://localhost:8001" -ForegroundColor Green
    
    Write-Host ""
    Write-Host "📝 Next steps:" -ForegroundColor Yellow
    Write-Host "   1. Check users: " -NoNewline -ForegroundColor White
    Write-Host "cd backend && ..\venv\Scripts\python.exe check_users.py" -ForegroundColor Cyan
    Write-Host "   2. Start backend: " -NoNewline -ForegroundColor White
    Write-Host "python -m uvicorn app.main:app --reload --port 5000" -ForegroundColor Cyan
    Write-Host "   3. Start frontend: " -NoNewline -ForegroundColor White
    Write-Host "cd frontend && npm run serve" -ForegroundColor Cyan
    Write-Host ""
    
    # Wait a bit for MongoDB to be ready
    Write-Host "⏳ Waiting 5 seconds for MongoDB to initialize..." -ForegroundColor Cyan
    Start-Sleep -Seconds 5
    
    Write-Host ""
    Write-Host "✅ Databases ready! You can now start the backend." -ForegroundColor Green
    Write-Host ""
}
else {
    Write-Host ""
    Write-Host "❌ Failed to start containers!" -ForegroundColor Red
    Write-Host ""
    Write-Host "📋 Troubleshooting:" -ForegroundColor Yellow
    Write-Host "   1. Check logs: docker-compose logs" -ForegroundColor White
    Write-Host "   2. Check ports: netstat -ano | findstr '27017 6379 8001'" -ForegroundColor White
    Write-Host "   3. Restart Docker Desktop" -ForegroundColor White
    Write-Host ""
}








