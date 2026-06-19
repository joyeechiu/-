@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
start "" "http://127.0.0.1:8501"
".venv\Scripts\python.exe" run.py --backend-port 8020 --frontend-port 8501
