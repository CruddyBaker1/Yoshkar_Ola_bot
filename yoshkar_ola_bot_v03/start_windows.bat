@echo off
cd /d "%~dp0"
if not exist .venv (
    py -3 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env (
    copy .env.example .env
    notepad .env
    echo Save your Telegram token in .env, then run this file again.
    pause
    exit /b
)
python bot.py
pause
