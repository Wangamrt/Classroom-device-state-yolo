"""Cấu hình server, đọc từ biến môi trường hoặc file .env ở thư mục gốc repo."""
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
TZ = ZoneInfo("Asia/Ho_Chi_Minh")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://btl:btl@localhost:5433/classroom"
    test_database_url: str = "postgresql+psycopg://btl:btl@localhost:5433/classroom_test"
    weights: Path = ROOT / "models" / "best.pt"
    imgsz: int = 960
    conf: float = 0.25
    demo_mode: bool = False
    grace_minutes: int = 15
    cooldown_minutes: int = 30
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    public_base_url: str = "http://localhost:8000"
    # Link trang web giám sát trên Vercel, ví dụ https://ten-du-an.vercel.app. Nếu điền, link "Chi tiết"
    # trong tin Telegram trỏ về trang web này thay cho server trên laptop. Để trống thì giữ như cũ.
    dashboard_url: str = ""
    # Lưu thêm ảnh đã vẽ khung (thu nhỏ) vào DB để trang web giám sát hiển thị được.
    store_images_in_db: bool = True
    db_image_max_side: int = 1280
    media_dir: Path = ROOT / "data" / "reports"
    max_image_mb: int = 15
    max_video_mb: int = 60
    fan_motion: bool = False  # THỬ NGHIỆM: nhận biết quạt quay từ chuyển động trong video
    fan_motion_threshold: float = 2.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
