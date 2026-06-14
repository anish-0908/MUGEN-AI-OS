@echo off
title JARVIS — Personal AI OS Launcher
color 0E

echo.
echo  ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗
echo  ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝
echo  ██║███████║██████╔╝██║   ██║██║███████╗
echo  ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║
echo  ██║██║  ██║██║  ██║ ╚████╔╝ ██║███████║
echo  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝
echo.
echo  Personal AI OS — Starting...
echo.

cd /d "%~dp0"
set PYTHONPATH=%~dp0

:: Check for GROQ_API_KEY
if "%GROQ_API_KEY%"=="" (
  echo  [WARNING] GROQ_API_KEY environment variable not set!
  echo  Edit backend\config.py or set the environment variable.
  echo.
)

:: Start Python backend
echo  Starting JARVIS backend server...
echo.
cd backend
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload

pause
