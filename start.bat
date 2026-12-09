@echo off
REM Starts CodeClimb at http://127.0.0.1:5000
call .venv\Scripts\activate.bat
set FLASK_APP=run.py
python run.py
