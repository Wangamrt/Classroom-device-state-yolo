from datetime import datetime, timedelta

from app.server.config import TZ
from app.server.services.alerts import LastAlert, decide
from app.server.services.schedule import RoomStatus

AT = datetime(2026, 11, 26, 22, 0, tzinfo=TZ)
FREE = RoomStatus(1, "301-A5", "classroom", False, "Không có ca học", None, None)
BUSY = RoomStatus(1, "301-A5", "classroom", True, "Đang có lớp Thị giác máy tính", None, None)
ON = {"aircon": 1, "light": 4}


def test_all_off():
    d = decide({}, FREE, None, AT, 30)
    assert not d.alert and not d.send_telegram and d.reason == "Tất cả thiết bị đã tắt"


def test_room_in_use():
    d = decide(ON, BUSY, None, AT, 30)
    assert not d.alert and not d.send_telegram and d.reason == BUSY.reason


def test_free_room_alerts():
    d = decide(ON, FREE, None, AT, 30)
    assert d.alert and d.send_telegram and "Không có ca học" in d.reason


def test_cooldown_same_devices():
    d = decide(ON, FREE, LastAlert(AT - timedelta(minutes=10), dict(ON)), AT, 30)
    assert d.alert and not d.send_telegram


def test_cooldown_different_devices():
    d = decide(ON, FREE, LastAlert(AT - timedelta(minutes=10), {"aircon": 1}), AT, 30)
    assert d.alert and d.send_telegram


def test_cooldown_expired():
    d = decide(ON, FREE, LastAlert(AT - timedelta(minutes=31), dict(ON)), AT, 30)
    assert d.alert and d.send_telegram
