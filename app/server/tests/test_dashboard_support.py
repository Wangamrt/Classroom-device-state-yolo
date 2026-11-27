"""Phần hỗ trợ trang web giám sát: ảnh lưu trong DB, link Telegram, không ảnh hưởng luồng cảnh báo."""
from pathlib import Path

import cv2
import numpy as np
from sqlalchemy import text

from app.server import repo
from app.server.config import Settings
from app.server.db.engine import ensure_extras
from app.server.main import create_app
from app.server.services.images import shrink_jpeg
from app.server.tests.test_api import FakeDetector, FakeSender, ids, post  # noqa: F401  (ids là fixture)
from fastapi.testclient import TestClient

BIG = cv2.imencode(".jpg", np.full((1800, 3200, 3), 120, np.uint8))[1].tobytes()


def client(tmp_path, sender=None, **kw):
    s = Settings(_env_file=None, demo_mode=True, media_dir=tmp_path,
                 database_url=Settings(_env_file=None).test_database_url, **kw)
    sender = sender or FakeSender()
    return TestClient(create_app(s, detector=FakeDetector(), sender=sender)), sender, s


def test_shrink_jpeg_limits_longest_side():
    small, w, h = shrink_jpeg(BIG, 1280)
    assert (w, h) == (1280, 720) and len(small) < len(BIG) * 2


def test_image_saved_in_db(tmp_path, ids, engine):
    c, _, _ = client(tmp_path)
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    with engine.connect() as conn:
        assert repo.get_report_image(conn, j["report_id"]) is not None


def test_image_api_falls_back_to_db(tmp_path, ids):
    c, _, _ = client(tmp_path)
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    for f in Path(tmp_path).glob("*.jpg"):
        f.unlink()
    r = c.get(j["image_url"])
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"


def test_store_disabled(tmp_path, ids, engine):
    c, _, _ = client(tmp_path, store_images_in_db=False)
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    with engine.connect() as conn:
        assert repo.get_report_image(conn, j["report_id"]) is None


def test_db_image_failure_does_not_block_telegram(tmp_path, ids, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("DB đầy")
    monkeypatch.setattr(repo, "save_report_image", boom)
    c, sender, _ = client(tmp_path)
    r = post(c, ids["301-A5"], at="2026-11-26T22:00")
    assert r.status_code == 200 and r.json()["telegram_status"] == "sent" and len(sender.calls) == 1
    assert c.get("/api/alerts").json()[0]["report_id"] == r.json()["report_id"]


def test_telegram_link_default_unchanged(tmp_path, ids):
    c, sender, s = client(tmp_path, public_base_url="http://192.168.1.10:8000")
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    assert f"http://192.168.1.10:8000/reports/{j['report_id']}" in sender.calls[0]


def test_telegram_link_uses_dashboard(tmp_path, ids):
    c, sender, _ = client(tmp_path, dashboard_url="https://giam-sat.vercel.app/")
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    assert f"https://giam-sat.vercel.app/reports/{j['report_id']}" in sender.calls[0]


def test_ensure_extras_is_idempotent(engine):
    ensure_extras(engine)
    ensure_extras(engine)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT to_regclass('report_images')")).scalar() == "report_images"


def test_normalize_neon_url():
    from app.server.db.engine import is_local, normalize_url
    neon = "postgresql://u:p@ep-x-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    assert normalize_url(neon).startswith("postgresql+psycopg://u:p@ep-x-pooler")
    assert normalize_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    local = "postgresql+psycopg://btl:btl@localhost:5433/classroom"
    assert normalize_url(local) == local and is_local(local) and not is_local(neon)
