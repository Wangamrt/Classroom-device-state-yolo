@echo off
REM Chay server canh bao: PostgreSQL (Docker) + nap lich gia lap (lan dau) + FastAPI cong 8000.
REM Dien thoai ket noi toi http://<IP may nay>:8000  (xem app\server\README.md)
cd /d "%~dp0"
if not exist .venv (echo Chua co .venv - hay chay setup_env.bat truoc. & pause & exit /b 1)
set PYTHONIOENCODING=utf-8
docker compose up -d --wait db || (echo Khong khoi dong duoc PostgreSQL. Hay mo Docker Desktop roi chay lai. & pause & exit /b 1)
.venv\Scripts\python -m app.server.seed --if-empty || (pause & exit /b 1)
start "" http://127.0.0.1:8000/alerts
.venv\Scripts\python -m uvicorn app.server.main:api --host 0.0.0.0 --port 8000
pause
