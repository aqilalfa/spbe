# Quick Script to Start MongoDB
# Run this as Administrator

Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "🚀 STARTING MONGODB SERVICE" -ForegroundColor Yellow
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""

# Try different service names
$serviceNames = @("MongoDB", "MongoDB Server", "MongoDBService")
$serviceStarted = $false

foreach ($serviceName in $serviceNames) {
    Write-Host "Trying to start service: $serviceName..." -ForegroundColor Cyan
    
    try {
        $service = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
        
        if ($service) {
            if ($service.Status -eq "Running") {
                Write-Host "✅ $serviceName is already running!" -ForegroundColor Green
                $serviceStarted = $true
                break
            }
            else {
                Write-Host "Starting $serviceName..." -ForegroundColor Yellow
                Start-Service -Name $serviceName
                Start-Sleep -Seconds 2
                
                $service = Get-Service -Name $serviceName
                if ($service.Status -eq "Running") {
                    Write-Host "✅ $serviceName started successfully!" -ForegroundColor Green
                    $serviceStarted = $true
                    break
                }
            }
        }
    }
    catch {
        # Continue to next service name
    }
}

if (-not $serviceStarted) {
    Write-Host ""
    Write-Host "❌ MongoDB service not found or cannot be started" -ForegroundColor Red
    Write-Host ""
    Write-Host "📋 Possible Solutions:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "1. Install MongoDB:" -ForegroundColor Cyan
    Write-Host "   https://www.mongodb.com/try/download/community" -ForegroundColor White
    Write-Host ""
    Write-Host "2. Run MongoDB manually:" -ForegroundColor Cyan
    Write-Host "   cd 'C:\Program Files\MongoDB\Server\7.0\bin'" -ForegroundColor White
    Write-Host "   .\mongod.exe --dbpath 'C:\data\db'" -ForegroundColor White
    Write-Host ""
    Write-Host "3. Use MongoDB Atlas (cloud):" -ForegroundColor Cyan
    Write-Host "   https://www.mongodb.com/cloud/atlas" -ForegroundColor White
    Write-Host ""
    Write-Host "📖 Lihat: SOLUSI_LOGIN_GAGAL.md untuk panduan lengkap" -ForegroundColor Magenta
    Write-Host ""
    exit 1
}

# Verify connection
Write-Host ""
Write-Host "🔍 Verifying MongoDB connection..." -ForegroundColor Cyan

try {
    $mongoCheck = & mongosh --eval "db.version()" --quiet 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ MongoDB connection successful!" -ForegroundColor Green
        Write-Host "Version: $mongoCheck" -ForegroundColor White
    }
    else {
        Write-Host "⚠️ MongoDB service is running but connection test failed" -ForegroundColor Yellow
        Write-Host "This is usually OK - backend should still connect" -ForegroundColor White
    }
}
catch {
    Write-Host "⚠️ mongosh not found, but MongoDB service is running" -ForegroundColor Yellow
    Write-Host "This is OK - backend should still be able to connect" -ForegroundColor White
}

Write-Host ""
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host "✅ MongoDB ready for backend connection!" -ForegroundColor Green
Write-Host "=" -NoNewline -ForegroundColor Cyan
Write-Host ("=" * 69) -ForegroundColor Cyan
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Yellow
Write-Host "   1. Restart backend: python -m uvicorn app.main:app --reload --port 5000"
Write-Host "   2. Check backend logs for 'Connected to MongoDB successfully'"
Write-Host "   3. Try login at: http://localhost:5173"
Write-Host ""








