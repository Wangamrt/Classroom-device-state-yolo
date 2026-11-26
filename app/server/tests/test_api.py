from datetime import datetime

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.server import timeutil
from app.server.config import TZ, Settings
from app.server.db.engine import init_db
from app.server.main import create_app
from app.server.services.detect import Box, ImageResult
from app.server.services.video import VideoResult
from app.server.tests.helpers import seed_small

JPEG = cv2.imencode(".jpg", np.zeros((8, 8, 3), np.uint8))[1].tobytes()


class FakeDetector:
    def __init__(self, counts=None, video_error=False):
        self.counts = {"aircon_on": 1, "aircon_off": 2} if counts is None else counts
        self.video_error = video_error

    def detect_bytes(self, data):
        if data == b"broken":
            raise ValueError("Không đọc được ảnh")
        boxes = [Box(c, 0.9, (0, 0, 1, 1)) for c, n in self.counts.items() for _ in range(n)]
        return ImageResult(boxes, dict(self.counts), JPEG, 12.0, 8, 8)

    def detect_video_path(self, path):
        if self.video_error:
            raise ValueError("Video không có khung hình đọc được")
        return VideoResult(dict(self.counts), JPEG, 9, 120.0)


class FakeSender:
    def __init__(self, status="sent"):
        self.status, self.calls = status, []

    def __call__(self, photo, caption):
        self.calls.append(caption)
        return self.status


@pytest.fixture
def ids(engine):
    init_db(engine)
    with engine.begin() as c:
        ids = seed_small(c)
    yield ids
    init_db(engine)


def make_client(tmp_path, demo=True, detector=None, sender=None):
    s = Settings(_env_file=None, demo_mode=demo, media_dir=tmp_path,
                 database_url=Settings(_env_file=None).test_database_url)
    sender = sender or FakeSender()
    return TestClient(create_app(s, detector=detector or FakeDetector(), sender=sender)), sender


def post(client, room_id, data=JPEG, ctype="image/jpeg", name="a.jpg", at=None):
    form = {"room_id": str(room_id)}
    if at:
        form["at"] = at
    return client.post("/api/reports", data=form, files={"file": (name, data, ctype)})


def test_meta(tmp_path, ids):
    c, _ = make_client(tmp_path)
    assert c.get("/api/meta").json() == {"demo_mode": True, "simulated_data_notice": "Dữ liệu lịch học là giả lập"}


def test_buildings_and_rooms(tmp_path, ids):
    c, _ = make_client(tmp_path)
    assert [b["code"] for b in c.get("/api/buildings").json()] == ["A5", "T15"]
    rooms = c.get("/api/buildings/A5/rooms").json()
    assert [r["code"] for r in rooms] == ["301-A5", "302-A5"] and rooms[0]["floor"] == 3
    assert c.get("/api/buildings/ZZ/rooms").status_code == 404


def test_room_status(tmp_path, ids):
    c, _ = make_client(tmp_path)
    st = c.get(f"/api/rooms/{ids['301-A5']}/status", params={"at": "2026-11-26T13:30"}).json()
    assert st["occupied"] is True and st["current"]["course_name"] == "Thị giác máy tính"
    assert c.get("/api/rooms/999999/status").status_code == 404


def test_occupied_room_no_alert(tmp_path, ids):
    c, sender = make_client(tmp_path)
    j = post(c, ids["301-A5"], at="2026-11-26T13:30").json()
    assert j["decision"]["alert"] is False and j["telegram_status"] is None
    assert j["devices_on"] == {"aircon": 1} and j["total_watt"] == 1000
    assert sender.calls == []


def test_free_room_alert_and_cooldown(tmp_path, ids):
    c, sender = make_client(tmp_path)
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    assert j["decision"] == {"alert": True, "send_telegram": True, "reason": j["decision"]["reason"]}
    assert j["telegram_status"] == "sent" and j["at"].endswith("+07:00") and j["at"].startswith("2026-11-26T22:00")
    assert j["room_code"] == "301-A5" and j["media_type"] == "image"
    assert [r["type"] for r in j["rows"]] == ["aircon"]
    assert "301-A5" in sender.calls[0] and f"/reports/{j['report_id']}" in sender.calls[0]
    j2 = post(c, ids["301-A5"], at="2026-11-26T22:01").json()
    assert j2["decision"]["alert"] is True and j2["decision"]["send_telegram"] is False
    assert j2["telegram_status"] == "skipped_cooldown" and len(sender.calls) == 1
    img = c.get(j["image_url"])
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"


def test_unsent_alert_does_not_start_cooldown(tmp_path, ids):
    """Cảnh báo trước chưa gửi được (chưa cấu hình / lỗi) thì lần sau vẫn phải gửi, không bị chống spam chặn."""
    c, sender = make_client(tmp_path, sender=FakeSender("not_configured"))
    assert post(c, ids["301-A5"], at="2026-11-26T22:00").json()["telegram_status"] == "not_configured"
    sender.status = "sent"
    j = post(c, ids["301-A5"], at="2026-11-26T22:01").json()
    assert j["decision"]["send_telegram"] is True and j["telegram_status"] == "sent"
    assert len(sender.calls) == 2


def test_demo_off_ignores_at(tmp_path, ids, monkeypatch):
    monkeypatch.setattr(timeutil, "now", lambda: datetime(2026, 11, 26, 13, 30, tzinfo=TZ))
    c, sender = make_client(tmp_path, demo=False)
    j = post(c, ids["301-A5"], at="2026-11-26T22:00").json()
    assert j["at"].startswith("2026-11-26T13:30") and j["decision"]["alert"] is False


def test_telegram_failure_still_ok(tmp_path, ids):
    c, _ = make_client(tmp_path, sender=FakeSender("error: timeout"))
    r = post(c, ids["302-A5"], at="2026-11-26T22:00")
    assert r.status_code == 200 and r.json()["telegram_status"].startswith("error")
    assert c.get("/api/alerts").json()[0]["telegram_status"].startswith("error")


def test_no_devices(tmp_path, ids):
    c, sender = make_client(tmp_path, detector=FakeDetector(counts={}))
    j = post(c, ids["302-A5"], at="2026-11-26T22:00").json()
    assert j["counts"] == {} and j["decision"]["alert"] is False and sender.calls == []


def test_unsupported_type(tmp_path, ids):
    c, _ = make_client(tmp_path)
    assert post(c, ids["301-A5"], data=b"hi", ctype="text/plain", name="a.txt").status_code == 415


def test_image_too_large(tmp_path, ids):
    c, _ = make_client(tmp_path)
    assert post(c, ids["301-A5"], data=b"\0" * (15 * 1024 * 1024 + 1)).status_code == 413


def test_unknown_room(tmp_path, ids):
    c, _ = make_client(tmp_path)
    assert post(c, 999999).status_code == 404


def test_broken_image(tmp_path, ids):
    c, _ = make_client(tmp_path)
    r = post(c, ids["301-A5"], data=b"broken")
    assert r.status_code == 422 and "ảnh" in r.json()["detail"]


def test_video_unreadable(tmp_path, ids):
    c, _ = make_client(tmp_path, detector=FakeDetector(video_error=True))
    r = post(c, ids["301-A5"], data=b"xx", ctype="video/mp4", name="v.mp4")
    assert r.status_code == 422 and "Video" in r.json()["detail"]


def test_video_ok(tmp_path, ids):
    c, _ = make_client(tmp_path)
    j = post(c, ids["302-A5"], data=b"xx", ctype="video/mp4", name="v.mp4", at="2026-11-26T22:00").json()
    assert j["media_type"] == "video" and j["decision"]["alert"] is True
