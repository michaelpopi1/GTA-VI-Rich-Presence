@echo off
setlocal
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" "%~dp0gta6_rpc.py" %*
    exit /b %errorlevel%
)
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
if not errorlevel 1 (
    python "%~dp0gta6_rpc.py" %*
    exit /b %errorlevel%
)
py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
if not errorlevel 1 (
    py -3 "%~dp0gta6_rpc.py" %*
    exit /b %errorlevel%
)
echo [error] Python 3 runtime not found.
echo Re-extract the Windows release zip or install Python 3 from https://www.python.org/
exit /b 1
