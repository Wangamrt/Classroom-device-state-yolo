@echo off
REM Mo app demo voi mo hinh tot nhat (E3_yolo26s_960, models\best.pt). Sau do mo trinh duyet: http://127.0.0.1:7860
cd /d "%~dp0"
if not exist .venv (echo Chua co .venv - hay chay setup_env.bat truoc. & pause & exit /b 1)
set PYTHONIOENCODING=utf-8
start "" http://127.0.0.1:7860
.venv\Scripts\python app\gradio_app.py --weights models\best.pt --imgsz 960
pause
