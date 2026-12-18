@echo off
cd /d "%~dp0"
python -c "import django"
if errorlevel 1 (
    echo Install Django first: python -m pip install -r requirements.txt
    pause
    exit /b 1
)
python manage.py migrate
if errorlevel 1 (
    pause
    exit /b 1
)
python manage.py runserver
pause
