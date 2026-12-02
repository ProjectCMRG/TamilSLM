@echo off
rem Terminal tutor, textbook search only. Add --model <name> to use an Ollama model.
cd /d "%~dp0"
chcp 65001 >nul
if not exist .venv\Scripts\python.exe (
  echo Run setup_windows.bat first.
  pause
  exit /b 1
)
if not exist data\processed\chunks.jsonl (
  echo No search index yet. Run extract_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe bf.py chat %*
pause
