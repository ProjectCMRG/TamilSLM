@echo off
rem Reads all textbooks and builds the search index. Takes a few minutes.
cd /d "%~dp0"
chcp 65001 >nul
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
.venv\Scripts\python.exe bf.py books import textbooks
.venv\Scripts\python.exe bf.py extract
.venv\Scripts\python.exe bf.py index
pause
