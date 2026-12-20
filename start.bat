@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
start "Mitakshara Backend" cmd /k uvicorn backend.main:app --host 127.0.0.1 --port 8000
echo Waiting for the backend to become ready...
set /a attempts=0
:wait_for_backend
curl.exe --silent --fail http://127.0.0.1:8000/health >nul 2>nul
if errorlevel 1 (
    set /a attempts+=1
    if !attempts! geq 90 (
        echo Backend did not become ready. Check the Mitakshara Backend window.
        pause
        exit /b 1
    )
    timeout /t 2 /nobreak >nul
    goto wait_for_backend
)
echo Backend is ready. Starting Streamlit...
start "Mitakshara Web App" cmd /k streamlit run app/main_app.py
