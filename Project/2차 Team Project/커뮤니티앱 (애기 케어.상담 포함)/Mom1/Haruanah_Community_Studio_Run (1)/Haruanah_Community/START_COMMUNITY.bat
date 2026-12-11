@echo off
REM Run Django with the existing project settings.
cd /d "%~dp0"
python manage.py runserver
pause
