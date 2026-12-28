@echo off
title Worxpertise AI Mail Assistant Launcher
echo Starting Worxpertise AI Mail Assistant...
start "Worxpertise Backend (Port 8000)" cmd /k "cd /d C:\Users\sachin.chauhan\Desktop\project\CRM\worxpertise-mail-assistant\backend && .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
start "Worxpertise Frontend (Port 5173)" cmd /k "cd /d C:\Users\sachin.chauhan\Desktop\project\CRM\worxpertise-mail-assistant\frontend && npm run dev"
timeout /t 3 >nul
start "" "http://localhost:5173"
