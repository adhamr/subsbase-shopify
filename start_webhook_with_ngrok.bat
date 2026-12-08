@echo off
echo Starting Subsbase Webhook Service with ngrok tunnel...
echo.

REM Start ngrok in background
echo Starting ngrok tunnel on port 5001...
start "ngrok" ngrok http 5001

REM Wait a moment for ngrok to start
timeout /t 3 /nobreak >nul

REM Start the webhook service
echo Starting webhook service...
echo.
python subsbase_webhook_service.py

echo.
echo Both services stopped.
pause