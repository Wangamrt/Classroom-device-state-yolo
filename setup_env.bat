@echo off
REM Tao moi truong ao .venv va cai thu vien (chi can chay 1 lan tren moi may)
cd /d "%~dp0"
if not exist .venv (
    python -m venv .venv || (echo Khong tim thay Python. Cai Python 3.10-3.12 truoc. & pause & exit /b 1)
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
REM PyTorch ban CUDA 12.8 (ho tro GPU NVIDIA, ke ca RTX 50xx). May khong co GPU van chay duoc (tu dung CPU).
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt onnx onnxruntime onnxslim tabulate nbconvert ipykernel python-docx pymupdf pillow
REM Thu vien cho server canh bao (app/server)
python -m pip install -r requirements-server.txt
echo.
echo === Cai dat xong. Chay run_app.bat de mo app. ===
pause
