@echo off
setlocal
cd /d "%~dp0"
echo === AcoustiCloak one-click setup (Windows) ===

where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.10 or newer was not found. Install it from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during setup, then run this file again.
  pause
  exit /b 1
)

if not exist venv (
  echo Creating virtual environment...
  python -m venv venv
)

echo Installing dependencies (PyTorch is large, this can take a few minutes)...
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency install failed. Check your internet connection and try again.
  pause
  exit /b 1
)

echo Running automated tests...
venv\Scripts\python.exe -m unittest discover -s tests
if errorlevel 1 (
  echo Some tests failed. Please open an issue with the output above.
  pause
  exit /b 1
)

echo.
echo Setup complete. Next steps:
echo   1. Dashboard : venv\Scripts\python.exe run_dashboard.py
echo   2. CLI demo  : venv\Scripts\python.exe run_engine.py --demo
echo   3. Live call : install VB-CABLE (docs\VBCABLE_SETUP.md), then venv\Scripts\python.exe run_engine.py
pause
