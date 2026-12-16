@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Virtual environment not found. Running SETUP_PRIVACYSHIELD.bat first...
    call "%~dp0SETUP_PRIVACYSHIELD.bat" || goto launch_failed
)
if not exist "frontend\dist\index.html" (
    echo [INFO] Built frontend not found. Running SETUP_PRIVACYSHIELD.bat first...
    call "%~dp0SETUP_PRIVACYSHIELD.bat" || goto launch_failed
)

echo Launching browser tab at http://127.0.0.1:8765 once server is ready...
start "" /b powershell -NoProfile -Command "for($i=0;$i -lt 40;$i++){try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:8765/api/ready' -UseBasicParsing -TimeoutSec 1;if($r.StatusCode -eq 200){Start-Process 'http://127.0.0.1:8765';break}}catch{}Start-Sleep -Milliseconds 500}"

call "%~dp0start.cmd"
set "launch_status=%ERRORLEVEL%"
if not "%launch_status%"=="0" goto launch_failed
exit /b 0

:launch_failed
set "launch_status=%ERRORLEVEL%"
if "%launch_status%"=="0" set "launch_status=1"
echo.
echo PrivacyShield AI stopped with exit code %launch_status%.
pause
exit /b %launch_status%
