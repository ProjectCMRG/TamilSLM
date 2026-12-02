@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "LOG=research\results\setup_log.txt"
set "PY="

py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys" >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  echo Python was not found. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH". > "%LOG%"
  goto :fail
)

echo Setting up. This can take a few minutes...
%PY% --version > "%LOG%" 2>&1
if not exist ".venv\Scripts\python.exe" (
  %PY% -m venv .venv >> "%LOG%" 2>&1
)
if not exist ".venv\Scripts\python.exe" goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt >> "%LOG%" 2>&1
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pytest >> "%LOG%" 2>&1
if errorlevel 1 goto :fail

echo SETUP OK >> "%LOG%"
type "%LOG%"
pause
exit /b 0

:fail
echo SETUP FAILED >> "%LOG%"
type "%LOG%"
pause
exit /b 1
