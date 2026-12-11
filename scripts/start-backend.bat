@echo off
REM Backend'ni ishga tushirish: http://localhost:8000/docs
cd /d "%~dp0\..\backend"
call .venv\Scripts\activate.bat
uvicorn app.main:app --reload --port 8000
