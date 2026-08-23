@echo off
title JARVIS Backend Server
color 0A

echo.
echo ========================================
echo   JARVIS Backend Server
echo ========================================
echo.

cd /d "%~dp0\.."
set PYTHONPATH=%~dp0\..

if "%GROQ_API_KEY%"=="" (
  echo [WARNING] GROQ_API_KEY not set!
  echo Please set it as an environment variable or in backend\config.py
  echo.
)

echo Starting backend on http://localhost:8001
echo.
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload

pause
