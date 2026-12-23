@echo off
cd /d "%~dp0"

echo [1/4] Kill old server on port 8000 ...
for /f "tokens=5" %%p in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do taskkill /F /PID %%p

echo [2/4] Check Django ...
python -c "import django"
if errorlevel 1 (
    echo FAILED: Django not found. Run: python -m pip install -r requirements.txt
    pause
    exit /b 1
)

echo [3/4] Migrate DB ...
python manage.py migrate
if errorlevel 1 (
    echo FAILED: migrate error. See message above.
    pause
    exit /b 1
)

echo [4/4] Starting server ... DO NOT CLOSE THIS WINDOW
echo Open http://127.0.0.1:8000/community/ in your browser
python manage.py runserver
pause
