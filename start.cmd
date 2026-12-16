@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup_required
if not exist "frontend\dist\index.html" goto setup_required
echo PrivacyShield AI: http://127.0.0.1:8765
echo Press Ctrl+C to stop the local server.
".venv\Scripts\python.exe" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8765 --no-access-log
exit /b %ERRORLEVEL%

:setup_required
echo Run setup.cmd before starting PrivacyShield AI.
exit /b 1
