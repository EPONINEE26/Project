@echo off
REM Start the community project in this folder.
cd /d "%~dp0"
python manage.py runserver
pause
