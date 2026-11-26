"""Tra lịch: phòng có đang được sử dụng tại thời điểm `at` không."""
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import text

from app.server.config import TZ

PERIOD_NAMES = {"07:00": "ca 1", "09:35": "ca 2", "12:55": "ca 3", "15:30": "ca 4", "18:00": "ca 5"}


@dataclass
class SessionInfo:
    course_name: str
    class_code: str
    start: datetime
    end: datetime

    @property
    def label(self) -> str:
        ca = PERIOD_NAMES.get(self.start.strftime("%H:%M"), "")
        return f"{self.course_name} ({self.class_code}, {ca} {self.start:%H:%M}–{self.end:%H:%M})"


@dataclass
class RoomStatus:
    room_id: int
    room_code: str
    kind: str
    occupied: bool
    reason: str
    current: SessionInfo | None
    next: SessionInfo | None


def _session(row) -> SessionInfo:
    return SessionInfo(row.course_name, row.class_code, row.s.astimezone(TZ), row.e.astimezone(TZ))


def room_status(conn, room_id: int, at: datetime, grace_minutes: int) -> RoomStatus:
    room = conn.execute(text("SELECT id, code, kind, building_code FROM rooms WHERE id = :id"), {"id": room_id}).first()
    if room is None:
        raise LookupError(f"Không có phòng id={room_id}")
    at = at.astimezone(TZ)

    if room.kind == "office":
        hit = conn.execute(text(
            "SELECT 1 FROM office_hours WHERE building_code = :b AND weekday = :wd "
            "AND start_time <= :t AND :t < end_time"),
            {"b": room.building_code, "wd": at.weekday(), "t": at.time()}).first()
        reason = "Trong giờ hành chính" if hit else "Ngoài giờ hành chính"
        return RoomStatus(room.id, room.code, room.kind, hit is not None, reason, None, None)

    grace = timedelta(minutes=grace_minutes)
    cur = conn.execute(text(
        "SELECT course_name, class_code, lower(period) AS s, upper(period) AS e FROM class_sessions "
        "WHERE room_id = :r AND lower(period) - :g <= :at AND :at <= upper(period) + :g "
        "ORDER BY lower(period) LIMIT 1"), {"r": room.id, "g": grace, "at": at}).first()
    nxt = conn.execute(text(
        "SELECT course_name, class_code, lower(period) AS s, upper(period) AS e FROM class_sessions "
        "WHERE room_id = :r AND lower(period) > :at ORDER BY lower(period) LIMIT 1"),
        {"r": room.id, "at": at}).first()
    current = _session(cur) if cur else None
    nxt_s = _session(nxt) if nxt else None
    if current:
        reason = f"Đang có lớp {current.label}"
    else:
        reason = "Không có ca học" + (f"; ca kế tiếp: {nxt_s.label} ngày {nxt_s.start:%d/%m}" if nxt_s else "")
    return RoomStatus(room.id, room.code, room.kind, current is not None, reason, current, nxt_s)
