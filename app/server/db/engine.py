from pathlib import Path

from sqlalchemy import Engine, create_engine

SCHEMA = Path(__file__).with_name("schema.sql")


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)


def init_db(engine: Engine) -> None:
    """Xóa và tạo lại toàn bộ bảng từ schema.sql."""
    sql = SCHEMA.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.exec_driver_sql(sql)
