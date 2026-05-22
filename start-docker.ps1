# Smotly.ai Docker Setup Script for Windows
Write-Host @"
╔═══════════════════════════════════════╗
║     🚀 Smotly.ai Docker Setup        ║
╚═══════════════════════════════════════╝
"@ -ForegroundColor Cyan

# Check Docker
Write-Host "`n📦 Checking Docker installation..." -ForegroundColor Yellow
try {
    docker --version | Out-Null
    Write-Host "✅ Docker is installed" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not installed. Please install Docker Desktop first." -ForegroundColor Red
    Write-Host "Download from: https://www.docker.com/products/docker-desktop/" -ForegroundColor Yellow
    exit 1
}

# Check if Docker is running
Write-Host "`n🔍 Checking if Docker is running..." -ForegroundColor Yellow
try {
    docker info | Out-Null
    Write-Host "✅ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

# Stop existing containers
Write-Host "`n🧹 Cleaning up old containers..." -ForegroundColor Yellow
docker compose down -v 2>$null

# Build and start services
Write-Host "`n🔨 Building and starting services..." -ForegroundColor Yellow
docker compose up --build -d

# Wait for services to be ready
Write-Host "`n⏳ Waiting for services to start (30 seconds)..." -ForegroundColor Yellow
Start-Sleep -Seconds 30

# Check service status
Write-Host "`n📊 Service Status:" -ForegroundColor Cyan
docker compose ps

# Health check
Write-Host "`n🏥 Checking Backend Health..." -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing
    Write-Host "✅ Backend is healthy" -ForegroundColor Green
} catch {
    Write-Host "⚠️ Backend might still be starting..." -ForegroundColor Yellow
}

Write-Host "`n✅ Setup Complete! Access your services:" -ForegroundColor Green
Write-Host @"

  📱 Frontend:     http://localhost:3000
  🔧 Backend API:  http://localhost:8000
  📚 API Docs:     http://localhost:8000/docs
  📦 MinIO:        http://localhost:9001
     Username: minioadmin
     Password: minioadmin

"@ -ForegroundColor White

Write-Host "💡 Useful commands:" -ForegroundColor Cyan
Write-Host "  View logs:        docker compose logs -f" -ForegroundColor Gray
Write-Host "  View backend logs: docker compose logs -f backend" -ForegroundColor Gray
Write-Host "  View frontend logs: docker compose logs -f frontend" -ForegroundColor Gray
Write-Host "  Stop services:     docker compose down" -ForegroundColor Gray
Write-Host "  Restart:          docker compose restart" -ForegroundColor Gray