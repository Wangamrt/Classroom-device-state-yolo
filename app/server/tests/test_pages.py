from app.server.tests.test_api import ids, make_client, post  # noqa: F401  (fixture ids)

NOTICE = "Dữ liệu lịch học là giả lập, không phải lịch thật của trường."


def test_root_redirects(tmp_path, ids):
    c, _ = make_client(tmp_path)
    r = c.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/alerts"


def test_alerts_page(tmp_path, ids):
    c, _ = make_client(tmp_path)
    post(c, ids["302-A5"], at="2026-11-26T22:00")
    r = c.get("/alerts")
    assert r.status_code == 200 and "302-A5" in r.text and NOTICE in r.text and "Điều hòa" in r.text


def test_alerts_page_empty(tmp_path, ids):
    c, _ = make_client(tmp_path)
    r = c.get("/alerts")
    assert r.status_code == 200 and "Chưa có cảnh báo" in r.text


def test_report_page(tmp_path, ids):
    c, _ = make_client(tmp_path)
    rid = post(c, ids["302-A5"], at="2026-11-26T22:00").json()["report_id"]
    r = c.get(f"/reports/{rid}")
    assert r.status_code == 200 and f"/api/reports/{rid}/image" in r.text and "Đã gửi" in r.text
    assert c.get("/reports/999999").status_code == 404


def test_room_page(tmp_path, ids):
    c, _ = make_client(tmp_path)
    r = c.get(f"/rooms/{ids['301-A5']}", params={"week": "2026-11-26"})
    assert r.status_code == 200 and "Ca 1" in r.text and "Thị giác máy tính" in r.text and NOTICE in r.text
    assert "23/11" in r.text  # tuần bắt đầu từ thứ 2
    assert c.get("/rooms/999999").status_code == 404
