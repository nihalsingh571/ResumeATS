@echo off
echo Starting ResumeATS Backend...
cd /d "%~dp0backend"
call venv\Scripts\activate
python manage.py runserver 8000
