@echo off
REM ─────────────────────────────────────────────────────
REM  JobCraft AI — Start both servers
REM  - FastAPI backend on :8000
REM  - React frontend on :5173
REM ─────────────────────────────────────────────────────

setlocal
cd /d "%~dp0"

echo.
echo ====================================================
echo   JobCraft AI - Full Stack Launcher
echo ====================================================
echo.

REM Start FastAPI backend in a separate window
echo [1/2] Starting FastAPI backend (port 8000)...
start "JobCraft API" cmd /k "cd /d %~dp0internshala-bot && call venv\Scripts\activate.bat && uvicorn api:app --host 127.0.0.1 --port 8000 --reload --reload-dir ."

REM Wait for the API to boot
timeout /t 4 /nobreak >nul

REM Start React frontend (Vite) in this window
echo [2/2] Starting React frontend (port 5173)...
echo.
echo ====================================================
echo   Frontend: http://localhost:5173
echo   Backend:  http://localhost:8000/health
echo ====================================================
echo.

cd /d "%~dp0web"
call npm run dev

endlocal
