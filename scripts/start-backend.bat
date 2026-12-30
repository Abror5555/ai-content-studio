@echo off
REM Backend'ni ishlab chiqish rejimida ishga tushirish: http://127.0.0.1:8000/docs
REM Oddiy foydalanish uchun: ai-content-studio
cd /d "%~dp0\.."
call .venv\Scripts\activate.bat
uvicorn ai_content_studio.main:app --reload --port 8000 --no-proxy-headers
