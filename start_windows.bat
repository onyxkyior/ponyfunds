@echo off
REM Starts Pony Funds. Double-click this file, or run  .\start_windows.bat  in the VS Code terminal.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run setup_windows.bat first. See SETUP.md.
  pause
  exit /b 1
)
echo Starting Pony Funds at http://localhost:8501  (press Ctrl+C here to stop it)
.venv\Scripts\python.exe -m streamlit run streamlit_app.py
pause
