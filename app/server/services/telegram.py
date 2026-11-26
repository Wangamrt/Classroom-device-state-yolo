"""Gửi cảnh báo qua Telegram Bot API. Không bao giờ ném lỗi: trả về chuỗi trạng thái."""
from datetime import datetime

import httpx

from app.devices import DEVICES


def format_caption(room_code: str, at: datetime, devices_on: dict[str, int], watt: int, reason: str,
                   link: str) -> str:
    lines = [f"⚠️ Phòng {room_code} còn thiết bị đang bật", f"Thời điểm: {at:%H:%M %d/%m/%Y}"]
    lines += [f"• {DEVICES[k][0]}: {n}" for k, n in devices_on.items()]
    lines += [f"Công suất ước tính: {watt:,} W".replace(",", "."), f"Lý do: {reason}", f"Chi tiết: {link}"]
    return "\n".join(lines)


def send_alert(token: str, chat_id: str, photo: bytes, caption: str, client: httpx.Client | None = None,
               timeout: float = 10) -> str:
    if not token or not chat_id:
        return "not_configured"
    own = client is None
    client = client or httpx.Client(timeout=timeout)
    try:
        r = client.post(f"https://api.telegram.org/bot{token}/sendPhoto",
                        data={"chat_id": chat_id, "caption": caption[:1024]},
                        files={"photo": ("alert.jpg", photo, "image/jpeg")})
        if r.status_code != 200:
            return f"error: HTTP {r.status_code} {r.text[:200]}"
        return "sent"
    except httpx.HTTPError as e:
        return f"error: {type(e).__name__}: {e}"[:300]
    finally:
        if own:
            client.close()
