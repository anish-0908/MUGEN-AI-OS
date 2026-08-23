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
if not exist backend\.env (
  echo  [WARNING] backend\.env file not found!
  echo  Copy backend\.env.example to backend\.env and add your API keys.
  echo.
)

:: Start Python backend from project root so backend package is importable
echo  Starting JARVIS backend server...
echo.
python -m uvicorn backend.main:socket_app --host 127.0.0.1 --port 8001 --reload

pause
