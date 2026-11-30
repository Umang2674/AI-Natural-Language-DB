@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install Python 3 and enable "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 goto :error
)

".venv\Scripts\python.exe" -c "import streamlit, pandas, sqlglot, plotly, google.genai, dotenv" >nul 2>nul
if errorlevel 1 (
    echo Installing project dependencies. This may take a few minutes on first run...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :error
)

echo Initializing student demo database...
".venv\Scripts\python.exe" -m database.init_db
if errorlevel 1 goto :error

echo Starting ScholarIQ. Keep this window open while using the app.
set STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
echo.|".venv\Scripts\python.exe" -m streamlit run app.py
if errorlevel 1 goto :error
exit /b 0

:error
echo.
echo Startup failed. Read the error above, then press any key to close this window.
pause >nul
exit /b 1
