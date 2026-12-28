@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto error
.venv\Scripts\python.exe -c "import PyQt6.QtWidgets" 2>nul
if errorlevel 1 .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
where npm.cmd >nul 2>nul
if not errorlevel 1 if not exist "node_modules\@d2runewizard\d2s" call npm.cmd ci --ignore-scripts --no-audit --no-fund
.venv\Scripts\python.exe figur.py %*
if not errorlevel 1 exit /b 0
:error
echo Check Python 3.10+ and PyQt6. (Python 3.10+ und PyQt6 pruefen.)
pause
exit /b 1
