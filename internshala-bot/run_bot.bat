@echo off
REM ───────────────────────────────────────────────────────────────
REM  Internshala bot launcher
REM
REM  Usage:
REM    run_bot.bat                  — live run, 30 applications
REM    run_bot.bat dry               — dry run (fills, doesn't submit)
REM    run_bot.bat 10                — live run, 10 applications
REM    run_bot.bat dry 5             — dry run, 5 applications
REM    run_bot.bat reset             — wipe state then run
REM    run_bot.bat logout            — clear session then run
REM ───────────────────────────────────────────────────────────────

setlocal
cd /d "%~dp0"

set EXTRA=
set TARGET=30

:parse
if "%~1"=="" goto run
if /I "%~1"=="dry"    set EXTRA=%EXTRA% --dry-run
if /I "%~1"=="reset"  set EXTRA=%EXTRA% --reset
if /I "%~1"=="logout" set EXTRA=%EXTRA% --logout
if /I "%~1"=="headless" set EXTRA=%EXTRA% --headless
echo %~1 | findstr /R "^[0-9][0-9]*$" >nul && set TARGET=%~1
shift
goto parse

:run
echo ─────────────────────────────────────────────────
echo  Internshala bot   target=%TARGET%   extra=%EXTRA%
echo ─────────────────────────────────────────────────

call venv\Scripts\activate.bat
python bot.py --target %TARGET% %EXTRA%
endlocal
