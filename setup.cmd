@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv || exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r backend\requirements-dev.txt "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" || exit /b 1
pushd frontend
call npm.cmd ci --no-audit --no-fund || exit /b 1
call npm.cmd run build || exit /b 1
popd
echo Setup complete. Run start.cmd, then open http://127.0.0.1:8765
