@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto run
py -3 -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto fallback
py -3 -m venv .venv
if errorlevel 1 goto failure
goto run
:fallback
python -m venv .venv
if errorlevel 1 goto failure
:run
".venv\Scripts\python.exe" start_mtr.py
if errorlevel 1 goto failure
exit /b 0
:failure
echo.
echo Setup stopped. Check Python and your internet connection. See START_HERE_RU.md.
pause
exit /b 1
