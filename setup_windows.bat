@echo off
REM Pony Funds one-time setup for Windows. Double-click this file, or run it in the VS Code terminal:  .\setup_windows.bat
cd /d "%~dp0"
echo.
echo === Pony Funds setup (Windows) ===
echo.
set "PY="
where uv >nul 2>nul && goto use_uv
where py >nul 2>nul && py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && python -c "import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python 3.11 or newer was not found.
  echo Install Python 3.12 from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
  echo Then run this file again. See SETUP.md, step 1.
  pause
  exit /b 1
)
echo Step 1 of 3: making a private Python folder for Pony Funds (.venv)...
if not exist .venv\Scripts\python.exe %PY% -m venv .venv || goto failed
echo Step 2 of 3: installing the libraries Pony Funds uses (takes a few minutes the first time)...
.venv\Scripts\python.exe -m pip install --upgrade pip >nul
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
goto run_setup

:use_uv
echo Step 1 of 3: found uv. Making a private Python folder for Pony Funds (.venv)...
uv venv .venv --python 3.12 --allow-existing || goto failed
echo Step 2 of 3: installing the libraries Pony Funds uses...
uv pip install --python .venv\Scripts\python.exe -r requirements.txt || goto failed

:run_setup
echo Step 3 of 3: creating the database and loading sample data...
.venv\Scripts\python.exe scripts\setup_local.py || goto failed
echo.
echo Done. Start the app any time with start_windows.bat
pause
exit /b 0

:failed
echo.
echo Setup stopped because of the error above. See "If something goes wrong" in SETUP.md.
pause
exit /b 1
