@echo off
title Worxpertise AI Mail Assistant - Production Server (Port 8080)
setlocal enabledelayedexpansion

echo ========================================================
echo   Worxpertise AI Mail Assistant (Server 10.130.9.246)
echo   Single-Port Mode: API + Web UI on Port 8080
echo ========================================================
echo.

cd /d "%~dp0"

:: 1. Ensure PostgreSQL 18 is running on port 5432 (same pattern as elearning & flowbuilder)
netstat -ano | findstr :5432 | findstr LISTENING >nul 2>nul
if %errorlevel% neq 0 (
    echo [INFO] PostgreSQL is offline. Attempting to start PostgreSQL 18...
    if exist "C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe" (
        "C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe" start -D "C:\Program Files\PostgreSQL\18\data" -w -t 15 >nul 2>nul
    ) else (
        net start postgresql-x64-18 >nul 2>nul
    )
    timeout /t 3 /nobreak >nul
)

netstat -ano | findstr :5432 | findstr LISTENING >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] PostgreSQL is online on port 5432.
) else (
    echo [WARNING] PostgreSQL not detected on port 5432. Verify service status.
)

:: 2. Build frontend static bundle if dist folder is missing
if not exist "%~dp0frontend\dist\index.html" (
    echo [INFO] Building React frontend bundle...
    pushd "%~dp0frontend"
    call npm.cmd install
    call npm.cmd run build
    popd
)

:: 3. Verify backend venv & env
if not exist "%~dp0backend\.venv\Scripts\uvicorn.exe" (
    echo [ERROR] Python virtualenv missing in backend\.venv
    echo Run: cd backend ^&^& uv venv ^&^& uv pip install -e ".[postgres]"
    pause
    exit /b 1
)

if not exist "%~dp0backend\.env" (
    echo [ERROR] backend\.env missing!
    echo Copy .env.example to backend\.env and configure DATABASE_URL and ENTRA_* settings.
    pause
    exit /b 1
)

:: 4. Launch FastAPI serving both /api/v1/* and frontend/dist on port 8080
echo.
echo [OK] Starting Worxpertise AI Mail Assistant on http://0.0.0.0:8080 ...
echo      Keep this window open while running. Press Ctrl+C to stop.
echo.
cd /d "%~dp0backend"
".\.venv\Scripts\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8080
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Server stopped unexpectedly. Check backend\.env and PostgreSQL connection.
    pause
)
