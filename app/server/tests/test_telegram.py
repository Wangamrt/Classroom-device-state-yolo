from datetime import datetime

import httpx

from app.server.config import TZ
from app.server.services.telegram import format_caption, send_alert

AT = datetime(2026, 11, 26, 22, 5, tzinfo=TZ)


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_sent():
    seen = []

    def h(req):
        seen.append(req)
        return httpx.Response(200, json={"ok": True})
    assert send_alert("TKN", "123", b"\xff\xd8jpg", "cap", client(h)) == "sent"
    assert str(seen[0].url) == "https://api.telegram.org/botTKN/sendPhoto"
    assert b'name="chat_id"' in seen[0].content and b"123" in seen[0].content


def test_http_error():
    r = send_alert("TKN", "123", b"x", "cap", client(lambda req: httpx.Response(401, json={"ok": False})))
    assert r.startswith("error")


def test_timeout():
    def h(req):
        raise httpx.ConnectTimeout("timeout")
    assert send_alert("TKN", "123", b"x", "cap", client(h)).startswith("error")


def test_not_configured():
    calls = []
    r = send_alert("", "123", b"x", "cap", client(lambda req: calls.append(req) or httpx.Response(200)))
    assert r == "not_configured" and calls == []
    assert send_alert("TKN", "", b"x", "cap") == "not_configured"


def test_caption():
    c = format_caption("301-A5", AT, {"aircon": 1, "light": 4}, 1144, "Không có ca học", "http://x/reports/7")
    assert c.splitlines()[0] == "⚠️ Phòng 301-A5 còn thiết bị đang bật"
    assert "22:05 26/11/2026" in c
    assert "Điều hòa: 1" in c and "Đèn: 4" in c
    assert "1.144 W" in c
    assert "Không có ca học" in c and "http://x/reports/7" in c
