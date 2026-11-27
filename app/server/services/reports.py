"""Luồng xử lý một lần gửi ảnh/video: nhận diện → tra lịch → quyết định → lưu → Telegram."""
import logging
import tempfile
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from app.devices import devices_on, summary_rows, total_watt
from app.server import repo
from app.server.services.alerts import decide
from app.server.services.images import shrink_jpeg
from app.server.services.schedule import RoomStatus, SessionInfo, room_status
from app.server.services.telegram import format_caption

log = logging.getLogger(__name__)

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
VIDEO_TYPES = {"video/mp4", "video/3gpp", "video/quicktime"}
EXT_TYPES = {".jpg": "image", ".jpeg": "image", ".png": "image", ".webp": "image",
             ".mp4": "video", ".3gp": "video", ".mov": "video"}


class ReportError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status, self.detail = status, detail


def media_type_of(content_type: str | None, filename: str | None) -> str:
    if content_type in IMAGE_TYPES:
        return "image"
    if content_type in VIDEO_TYPES:
        return "video"
    if content_type in (None, "", "application/octet-stream"):  # một số máy không gửi kiểu MIME
        kind = EXT_TYPES.get(Path(filename or "").suffix.lower())
        if kind:
            return kind
    raise ReportError(415, f"Không hỗ trợ kiểu tệp {content_type!r}; chỉ nhận ảnh JPEG/PNG/WebP hoặc video MP4/3GP/MOV")


def session_json(s: SessionInfo | None) -> dict | None:
    if s is None:
        return None
    return {"course_name": s.course_name, "class_code": s.class_code, "label": s.label,
            "start": s.start.isoformat(), "end": s.end.isoformat()}


def status_json(st: RoomStatus) -> dict:
    return {"room_id": st.room_id, "room_code": st.room_code, "kind": st.kind, "occupied": st.occupied,
            "reason": st.reason, "current": session_json(st.current), "next": session_json(st.next)}


def process_report(conn, detector, settings, room_id: int, data: bytes, media_type: str, note: str | None,
                   at: datetime, sender: Callable[[bytes, str], str]) -> dict:
    try:
        status = room_status(conn, room_id, at, settings.grace_minutes)
    except LookupError as e:
        raise ReportError(404, str(e)) from e

    try:
        if media_type == "image":
            res = detector.detect_bytes(data)
            frames = 1
        else:
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "upload.mp4"
                p.write_bytes(data)
                res = detector.detect_video_path(p)
            frames = res.frames_used
    except ValueError as e:
        raise ReportError(422, str(e)) from e

    counts = dict(sorted(res.counts.items()))
    on = devices_on(counts)
    watt = total_watt(counts)
    decision = decide(on, status, repo.last_alert(conn, room_id, at), at, settings.cooldown_minutes)
    result = {"counts": counts, "rows": summary_rows(counts), "devices_on": on, "total_watt": watt,
              "frames_used": frames, "ms": round(res.ms, 1),
              "decision": {"alert": decision.alert, "send_telegram": decision.send_telegram,
                           "reason": decision.reason},
              "room_status": status_json(status)}

    report_id = repo.insert_report(conn, room_id, at, media_type, note, result)
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    img_path = settings.media_dir / f"{report_id}.jpg"
    img_path.write_bytes(res.annotated_jpeg)
    repo.set_report_image(conn, report_id, str(img_path))
    _store_image_in_db(conn, settings, report_id, res.annotated_jpeg)

    telegram_status = None
    if decision.alert:
        if decision.send_telegram:
            base = (settings.dashboard_url or settings.public_base_url).rstrip("/")
            link = f"{base}/reports/{report_id}"
            telegram_status = sender(res.annotated_jpeg,
                                     format_caption(status.room_code, at, on, watt, decision.reason, link))
        else:
            telegram_status = "skipped_cooldown"
        repo.insert_alert(conn, report_id, room_id, on, decision.reason, telegram_status, at)

    return {"report_id": report_id, "room_code": status.room_code, "media_type": media_type,
            "at": at.isoformat(), **result, "telegram_status": telegram_status,
            "image_url": f"/api/reports/{report_id}/image"}


def _store_image_in_db(conn, settings, report_id: int, jpeg: bytes) -> None:
    """Lưu bản thu nhỏ vào DB cho trang web giám sát. Lỗi ở bước này chỉ ghi log:
    không được làm hỏng báo cáo hay chặn việc gửi Telegram phía sau."""
    if not settings.store_images_in_db:
        return
    try:
        small, w, h = shrink_jpeg(jpeg, settings.db_image_max_side)
        with conn.begin_nested():  # savepoint: lỗi thì chỉ hủy riêng bước này
            repo.save_report_image(conn, report_id, small, w, h)
    except Exception:  # noqa: BLE001
        log.exception("Không lưu được ảnh báo cáo %s vào DB", report_id)
