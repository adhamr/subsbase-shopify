# PowerShell script to build and run the Subsbase webhook Docker container

Write-Host "Building Subsbase Webhook Docker Image..." -ForegroundColor Green

# Build the Docker image
docker build -t subsbase-webhook:latest .

if ($LASTEXITCODE -eq 0) {
    Write-Host "Docker image built successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "To run the container:" -ForegroundColor Yellow
    Write-Host "docker run -p 5001:5001 --env-file .env subsbase-webhook:latest" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Or use docker-compose:" -ForegroundColor Yellow
    Write-Host "docker-compose up -d" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "To view logs:" -ForegroundColor Yellow
    Write-Host "docker logs -f <container_name>" -ForegroundColor Cyan
} else {
    Write-Host "Docker build failed!" -ForegroundColor Red
    exit 1
}