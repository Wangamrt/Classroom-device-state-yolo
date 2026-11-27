from pathlib import Path

from sqlalchemy import Engine, create_engine

SCHEMA = Path(__file__).with_name("schema.sql")

# Phần bổ sung cho DB đã tạo từ phiên bản cũ của schema.sql: chạy lại nhiều lần vẫn an toàn,
# không xóa dữ liệu. Giữ trùng với phần tương ứng trong schema.sql.
EXTRAS = """
CREATE TABLE IF NOT EXISTS report_images (
    report_id  int PRIMARY KEY REFERENCES reports(id) ON DELETE CASCADE,
    jpeg       bytea NOT NULL,
    width      int NOT NULL,
    height     int NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
"""


def normalize_url(url: str) -> str:
    """Nhận cả connection string dán thẳng từ Neon ("postgresql://..." hoặc "postgres://...")
    và đổi sang driver psycopg 3 mà server dùng."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def make_engine(url: str) -> Engine:
    # pool_pre_ping: DB trên cloud (Neon) tự ngủ khi rảnh, kết nối cũ có thể đã bị đóng.
    return create_engine(normalize_url(url), pool_pre_ping=True)


def is_local(url: str) -> bool:
    """DB chạy trong Docker trên máy này (localhost) hay trên cloud."""
    return any(h in url for h in ("@localhost", "@127.0.0.1", "@host.docker.internal"))


def init_db(engine: Engine) -> None:
    """Xóa và tạo lại toàn bộ bảng từ schema.sql."""
    sql = SCHEMA.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)


def ensure_extras(engine: Engine) -> None:
    """Thêm bảng mới vào DB đang có dữ liệu mà không xóa gì."""
    with engine.begin() as conn:
        conn.exec_driver_sql(EXTRAS)
