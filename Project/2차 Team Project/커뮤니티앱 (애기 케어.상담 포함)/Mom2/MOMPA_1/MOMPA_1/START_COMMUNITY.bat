@echo off
REM Start the community project in this folder.
cd /d "%~dp0"
REM [added] create DB tables before starting
python manage.py migrate
python manage.py runserver
pause
