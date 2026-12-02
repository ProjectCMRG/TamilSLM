@echo off
rem Download the chapter answer pages for classes 6-8 (maths and science, English and Tamil).
rem Takes a while (3 seconds between pages). Safe to stop and run again.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python scripts\fetch_answers.py
pause
