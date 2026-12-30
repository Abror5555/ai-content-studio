@echo off
REM AI Content Studio: ishlab chiqish muhitini o'rnatish (Windows)
REM Talablar: Python 3.11+, Node.js 20+ (faqat veb-ilovani o'zgartirish uchun). FFmpeg kerak emas.
cd /d "%~dp0\.."

echo [1/2] Python muhiti (.venv) va paket (tahrirlash rejimida)...
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -e ".[dev]"
call .venv\Scripts\deactivate.bat

echo [2/2] Veb paketlari...
cd web
call npm install
cd ..

echo Tayyor. Ilovani ishga tushirish: scripts\start-backend.bat (va veb uchun scripts\start-web.bat)
pause
