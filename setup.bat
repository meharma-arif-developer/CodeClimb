@echo off
REM First-time setup. Run once: double-click or type setup.bat
python -m venv .venv
call .venv\Scripts\activate.bat
pip install -r requirements.txt
if not exist .env copy .env.example .env
set FLASK_APP=run.py
flask db upgrade
flask seed-content
echo.
echo Setup finished. Next: edit .env, then run: flask create-admin ^(inside the activated .venv^), then start.bat
