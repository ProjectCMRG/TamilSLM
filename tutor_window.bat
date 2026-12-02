@echo off
rem Tutor in a window (Tamil displays correctly). Add --model <name> to use an Ollama model.
cd /d "%~dp0"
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
.venv\Scripts\pythonw.exe bf.py window %*
