"""Server cảnh báo thiết bị điện.

Chạy:  .venv\\Scripts\\python -m uvicorn app.server.main:api --host 0.0.0.0 --port 8000
"""
import logging
import threading

from fastapi import FastAPI

from app.server.api.pages import router as pages_router
from app.server.api.routes import router
from app.server.config import Settings, get_settings
from app.server.db.engine import ensure_extras, make_engine
from app.server.services.telegram import send_alert


def create_app(settings: Settings | None = None, detector=None, sender=None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="Giám sát thiết bị điện phòng học")
    app.state.settings = settings
    app.state.engine = make_engine(settings.database_url)
    try:
        ensure_extras(app.state.engine)  # DB cũ chưa có bảng report_images thì tạo thêm
    except Exception as e:  # noqa: BLE001  DB chưa chạy: server vẫn khởi động, báo lỗi khi có request
        logging.getLogger(__name__).warning("Chưa cập nhật được schema DB: %s", e)
    app.state.sender = sender or (lambda photo, caption: send_alert(
        settings.telegram_bot_token, settings.telegram_chat_id, photo, caption))

    lock, holder = threading.Lock(), {"d": detector}

    def get_detector():
        # Nạp mô hình ở lần dùng đầu tiên để server khởi động nhanh và test không phải nạp YOLO.
        with lock:
            if holder["d"] is None:
                from app.server.services.detect import Detector
                holder["d"] = Detector(settings.weights, settings.imgsz, settings.conf)
                if settings.fan_motion:
                    holder["d"].fan_motion_threshold = settings.fan_motion_threshold
        return holder["d"]

    app.state.get_detector = get_detector
    app.include_router(router)
    app.include_router(pages_router)
    return app


api = create_app()
