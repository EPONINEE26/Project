@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 goto failed
python -c "import django" >nul 2>&1
if errorlevel 1 goto failed
python manage.py migrate
if errorlevel 1 goto failed
python manage.py runserver 127.0.0.1:8000
pause
exit /b
:failed
echo Setup or database migration failed. Check the message above and the connection guide.
pause
exit /b 1
