"""Quyết định có cảnh báo hay không (hàm thuần, không I/O)."""
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.server.services.schedule import RoomStatus


@dataclass
class LastAlert:
    created_at: datetime
    devices_on: dict[str, int]


@dataclass
class Decision:
    alert: bool
    send_telegram: bool
    reason: str


def decide(devices_on: dict[str, int], status: RoomStatus, last: LastAlert | None, at: datetime,
           cooldown_minutes: int) -> Decision:
    if not devices_on:
        return Decision(False, False, "Tất cả thiết bị đã tắt")
    if status.occupied:
        return Decision(False, False, status.reason)
    recent = last is not None and at - last.created_at < timedelta(minutes=cooldown_minutes)
    if recent and last.devices_on == devices_on:
        return Decision(True, False, f"{status.reason} (đã cảnh báo lúc {last.created_at:%H:%M}, không gửi lại)")
    return Decision(True, True, status.reason)
