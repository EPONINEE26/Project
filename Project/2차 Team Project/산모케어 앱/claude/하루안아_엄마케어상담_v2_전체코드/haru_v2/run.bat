@echo off
chcp 65001 >nul
cd /d %~dp0
echo [1/4] install packages
python -m pip install -r requirements.txt
echo [2/4] makemigrations
python manage.py makemigrations care
echo [3/4] migrate
python manage.py migrate
echo [4/4] start server  (stop: Ctrl+C)
start http://127.0.0.1:8000/
python manage.py runserver
pause
