@echo off
setlocal
cd /d "%~dp0"
title Mothercare local server

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
)
if not exist ".venv\Scripts\python.exe" goto setup_failed

".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto setup_failed
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto setup_failed

".venv\Scripts\python.exe" -c "import socket; s = socket.socket(); s.bind(('127.0.0.1', 8001)); s.close()" >nul 2>&1
if errorlevel 1 goto port_busy

echo Opening http://127.0.0.1:8001/care/ when the server is ready.
echo Keep this window open while using the website. Press Ctrl+C to stop.
start "" /b powershell.exe -NoProfile -Command "for ($i=0; $i -lt 30; $i++) { try { $r=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8001/static/momcare/style.css' -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process 'http://127.0.0.1:8001/care/'; exit } } catch {} ; Start-Sleep -Milliseconds 500 }"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8001 --noreload
pause
exit /b

:port_busy
echo Port 8001 is already in use. Stop the earlier local server and try again.
echo If Mothercare is already running, open http://127.0.0.1:8001/care/
pause
exit /b 1

:setup_failed
echo Setup could not finish. Read the error above. See README.md for manual commands.
pause
exit /b 1
