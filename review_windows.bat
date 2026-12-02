@echo off
rem Review question-answer rows. Examples: review_windows.bat --reviewer "Infant" --sample 75
rem                                         review_windows.bat --book c6-t1-en-maths --reviewer "Infant"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup_windows.bat first.
  pause
  exit /b 1
)
if not exist research\review_by_book (
  echo No review sheets yet. Run: .venv\Scripts\python scripts\make_review_sheets.py
  pause
  exit /b 1
)
.venv\Scripts\pythonw.exe bf.py review %*
