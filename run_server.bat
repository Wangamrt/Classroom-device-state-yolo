@echo off
REM Chay server canh bao: PostgreSQL (Docker) + nap lich gia lap (lan dau) + FastAPI cong 8000.
REM Dien thoai ket noi toi http://<IP may nay>:8000  (xem app\server\README.md)
cd /d "%~dp0"
if not exist .venv (echo Chua co .venv - hay chay setup_env.bat truoc. & pause & exit /b 1)
set PYTHONIOENCODING=utf-8
REM DATABASE_URL tro toi localhost thi bat PostgreSQL trong Docker; DB tren cloud (Neon) thi bo qua buoc nay.
.venv\Scripts\python -c "from app.server.config import get_settings as g; from app.server.db.engine import is_local; raise SystemExit(0 if is_local(g().database_url) else 1)"
if errorlevel 1 (
    echo Dung DB tren cloud ^(DATABASE_URL trong .env^), khong can Docker.
) else (
    docker compose up -d --wait db || (echo Khong khoi dong duoc PostgreSQL. Hay mo Docker Desktop roi chay lai. & pause & exit /b 1)
)
.venv\Scripts\python -m app.server.seed --if-empty || (pause & exit /b 1)
start "" http://127.0.0.1:8000/alerts
.venv\Scripts\python -m uvicorn app.server.main:api --host 0.0.0.0 --port 8000
pause
