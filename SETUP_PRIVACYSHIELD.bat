@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================================
echo   PrivacyShield AI - Windows Setup ^& Prerequisite Check
echo   Team Glitch Force ^| AI Vibeathon 1.0
echo ============================================================
echo.

REM 1. Check Python 3.12+
set "PY_CMD="
py -3.12 --version >nul 2>&1
if %ERRORLEVEL%==0 (
    set "PY_CMD=py -3.12"
) else (
    python --version >nul 2>&1
    if %ERRORLEVEL%==0 (
        python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1
        if %ERRORLEVEL%==0 (
            set "PY_CMD=python"
        )
    )
)
if not defined PY_CMD (
    echo [ERROR] Python 3.12 x64 is required but was not found on PATH or via the py launcher.
    echo         Download Python 3.12 for Windows from https://www.python.org/downloads/windows/
    exit /b 1
)
echo [OK] Python prerequisite satisfied ^(%PY_CMD%^).

REM 2. Check Node.js 22+ and npm
where npm.cmd >nul 2>&1
if not %ERRORLEVEL%==0 (
    echo [ERROR] Node.js 22+ and npm are required but were not found on PATH.
    echo         Download Node.js 22 LTS from https://nodejs.org/
    exit /b 1
)
node -e "const major=parseInt(process.versions.node.split('.')[0],10); if(major<20){process.exit(1)}" >nul 2>&1
if not %ERRORLEVEL%==0 (
    echo [WARN] Node.js version below 20 detected. Node.js 22.12+ is recommended.
) else (
    for /f "delims=" %%v in ('node -v') do echo [OK] Node.js %%v detected.
)

REM 3. Create Python virtual environment if missing
if not exist ".venv\Scripts\python.exe" (
    echo [..] Creating Python virtual environment in .venv ...
    %PY_CMD% -m venv .venv || exit /b 1
) else (
    echo [OK] Existing virtual environment found in .venv.
)

REM 4. Verify backend dependencies & spaCy en_core_web_sm model; install only if missing
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic, presidio_analyzer, presidio_anonymizer, spacy, pypdf, pypdfium2, PIL, psutil, rapidocr_onnxruntime, onnxruntime, tldextract; spacy.load('en_core_web_sm')" >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [OK] Backend Python dependencies and spaCy en_core_web_sm model are already installed.
) else (
    echo [..] Installing pinned backend dependencies and spaCy en_core_web_sm 3.8.0 ...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
    ".venv\Scripts\python.exe" -m pip install -r backend\requirements-dev.txt "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" || exit /b 1
)

REM 5. Check Windows OCR availability (primary) alongside RapidOCR (fallback)
powershell -NoProfile -Command "Add-Type -AssemblyName System.Runtime.WindowsRuntime; [Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime]|Out-Null; [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]|Out-Null; if([Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US')) -or [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()){ exit 0 } else { exit 1 }" >nul 2>&1
if %ERRORLEVEL%==0 (
    echo [OK] Windows offline OCR engine verified ^(RapidOCR ONNX fallback also bundled^).
) else (
    echo [INFO] Windows OCR language pack not enabled; RapidOCR CPU fallback will be used.
)

REM 6. Install frontend dependencies and build only when needed
pushd frontend
if exist "node_modules\.package-lock.json" (
    echo [OK] Frontend node_modules already present ^(skipping reinstall^).
) else (
    echo [..] Installing frontend npm dependencies ...
    call npm.cmd ci --no-audit --no-fund || (popd & exit /b 1)
)
if exist "dist\index.html" (
    echo [OK] Built frontend bundle found in frontend\dist.
    echo      To force a fresh frontend rebuild later, run: cd frontend ^&^& npm run build
) else (
    echo [..] Building frontend production bundle ...
    call npm.cmd run build || (popd & exit /b 1)
)
popd

echo.
echo [DONE] PrivacyShield AI setup is complete.
echo        Run START_PRIVACYSHIELD.bat (or start.cmd) and open http://127.0.0.1:8765
exit /b 0
