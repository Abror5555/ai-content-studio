@echo off
REM ai-content-studio: birinchi o'rnatish (Windows)
REM Talablar: Python 3.11+, Node.js 20+, FFmpeg (PATH'da)
cd /d "%~dp0\.."

echo [1/3] Backend virtual muhiti...
cd backend
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
call .venv\Scripts\deactivate.bat
cd ..

echo [2/3] Veb paketlari...
cd web
call npm install
if not exist .env.local copy .env.example .env.local
cd ..

echo [3/3] Tayyor. Endi backend\.env faylini oching va API kalitlarini yozing.
pause
