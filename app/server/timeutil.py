from datetime import datetime

from app.server.config import TZ


def now() -> datetime:
    return datetime.now(TZ)


def parse_at(s: str | None) -> datetime | None:
    """ISO 8601 -> datetime giờ Việt Nam. Chuỗi không ghi múi giờ được hiểu là giờ Việt Nam."""
    if not s:
        return None
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t.replace(tzinfo=TZ) if t.tzinfo is None else t.astimezone(TZ)
