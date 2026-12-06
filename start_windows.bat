@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failure
.venv\Scripts\python.exe app.py --port 8765 --open
pause
exit /b
:failure
echo Setup failed. Check Python and internet access.
pause
