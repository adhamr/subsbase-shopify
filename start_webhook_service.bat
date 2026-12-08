@echo off
echo ========================================
echo  Subbase-Shopify Webhook Service
echo ========================================
echo.
echo Starting the webhook service...
echo.

:: Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

:: Check if virtual environment exists
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

:: Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

:: Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

:: Check if .env file exists
if not exist ".env" (
    echo.
    echo WARNING: .env file not found!
    echo Please copy .env.example to .env and configure your settings
    echo.
    echo Press any key to continue with default settings...
    pause >nul
)

:: Check if ngrok is available
ngrok version >nul 2>&1
if errorlevel 1 (
    echo.
    echo WARNING: ngrok not found in PATH
    echo The service will only be accessible locally
    echo To enable public access, install ngrok from https://ngrok.com
    echo.
    set NGROK_AVAILABLE=false
) else (
    set NGROK_AVAILABLE=true
)

:: Ask user if they want to start ngrok
if "%NGROK_AVAILABLE%"=="true" (
    echo.
    echo Do you want to start ngrok tunnel for public access? (y/n)
    set /p START_NGROK="Enter choice: "
    
    if /i "%START_NGROK%"=="y" (
        echo Starting ngrok tunnel on port 5001...
        start "ngrok-tunnel" ngrok http 5001
        timeout /t 3 /nobreak >nul
        echo.
        echo Ngrok tunnel started! Check the ngrok window for the public URL.
        echo You can also run: python get_ngrok_url.py
        echo.
    )
)

:: Start the service
echo.
echo ========================================
echo  Starting Webhook Service
echo ========================================
echo.
echo Service will be available at:
echo   - Local: http://localhost:5001
echo   - Health check: http://localhost:5001/health
echo   - Webhook endpoint: http://localhost:5001/webhook/subsbase/payment-confirmed
if "%NGROK_AVAILABLE%"=="true" if /i "%START_NGROK%"=="y" (
    echo   - Public URL: Check ngrok window or run 'python get_ngrok_url.py'
)
echo.

echo Press Ctrl+C to stop the service
echo.
python subsbase_webhook_service.py

:: Keep window open if there's an error
if errorlevel 1 (
    echo.
    echo Service stopped with an error
    pause
)