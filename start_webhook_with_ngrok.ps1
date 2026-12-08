# PowerShell script to start webhook service with ngrok
# Usage: .\start_webhook_with_ngrok.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Subsbase Webhook Service with ngrok" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if ngrok is available
try {
    $ngrokVersion = ngrok version 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ ngrok found: $ngrokVersion" -ForegroundColor Green
        $ngrokAvailable = $true
    } else {
        throw "ngrok not found"
    }
} catch {
    Write-Host "❌ ngrok not found in PATH" -ForegroundColor Red
    Write-Host "   Install from: https://ngrok.com" -ForegroundColor Yellow
    $ngrokAvailable = $false
}

# Start ngrok if available
if ($ngrokAvailable) {
    Write-Host "🚀 Starting ngrok tunnel on port 5001..." -ForegroundColor Yellow
    
    # Start ngrok in background
    Start-Process -FilePath "ngrok" -ArgumentList "http", "5001" -WindowStyle Normal
    
    # Wait for ngrok to start
    Start-Sleep -Seconds 3
    
    Write-Host "✅ ngrok tunnel started!" -ForegroundColor Green
    Write-Host "📋 Run 'python get_ngrok_url.py' to get the public URL" -ForegroundColor Cyan
    Write-Host ""
}

# Start the webhook service
Write-Host "🔧 Starting webhook service..." -ForegroundColor Yellow
Write-Host "📍 Local URL: http://localhost:5001" -ForegroundColor Cyan
Write-Host "🏥 Health check: http://localhost:5001/health" -ForegroundColor Cyan
Write-Host "🪝 Webhook endpoint: http://localhost:5001/webhook/subsbase/payment-confirmed" -ForegroundColor Cyan

if ($ngrokAvailable) {
    Write-Host "🌐 Public URL: Check ngrok window or run 'python get_ngrok_url.py'" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Press Ctrl+C to stop both services" -ForegroundColor Yellow
Write-Host ""

# Start the Python webhook service
python subsbase_webhook_service.py