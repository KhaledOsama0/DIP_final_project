@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo Creating a Python virtual environment...
    python -m venv .venv
    if errorlevel 1 goto failed
)
"%PY%" -c "import flask, numpy, PIL" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies for the first run...
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
if /i "%~1"=="--test" (
    "%PY%" -m unittest discover -s tests -v
) else (
    "%PY%" app.py --open
)
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo Could not start PixelLab. Use 64-bit Python 3.11 to 3.14.
echo The first setup needs internet access. See README.md for manual setup.
pause
exit /b 1
