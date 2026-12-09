# CodeClimb: Learn It. Code It. Prove It.
Programming learning platform: lessons, C++ coding practice judged by Judge0, progress, hints, achievements, admin panel.
Docs: `docs/` (architecture, SRS, project plan, test plan, user manual, final report).

## Quick start (Windows)
```powershell
setup.bat                      # once: venv, packages, database, course content
notepad .env                   # set SECRET_KEY and the Judge0 values
.venv\Scripts\activate
$env:FLASK_APP = "run.py"
flask create-admin             # once: your admin account
start.bat                      # every time: http://127.0.0.1:5000
```
Student: register on the site. Admin: log in with the account above, you land on /admin/dashboard.

## Installation step by step (Windows, VS Code terminal)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env              # then edit .env (see below)
$env:FLASK_APP = "run.py"
flask db upgrade                    # creates the SQLite database in /instance
flask seed-content                  # 9 courses (C++, HTML, CSS, JavaScript, TypeScript, React, Node.js, Python, Advanced Python), 20 C++ challenges, achievements
flask create-admin                  # the ONLY way to create an admin
python run.py                       # http://127.0.0.1:5000
python -m pytest                    # run all automated tests
```
## Environment variables (`.env`, never commit it)
| Name | Purpose |
|---|---|
| `SECRET_KEY` | long random string: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `JUDGE0_BASE_URL`, `JUDGE0_API_KEY`, `JUDGE0_API_HOST` | Judge0 CE on RapidAPI (free tier). Without them, Run/Submit show "Internal Execution Error" |
| `COOKIE_SECURE` | set `1` when served over HTTPS |
| `DATABASE_URL` | optional, defaults to `sqlite:///codeclimb.db` |

Password reset: no email service is configured, the reset link is printed in the terminal running Flask.
