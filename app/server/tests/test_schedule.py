from datetime import datetime, timedelta

import pytest

from app.server.config import TZ
from app.server.services.schedule import room_status
from app.server.tests.helpers import seed_small
from app.server.timeutil import parse_at


def at(s):
    return datetime.fromisoformat(s).replace(tzinfo=TZ)


@pytest.mark.parametrize("t,occupied", [("2026-11-26 12:40", True), ("2026-11-26 13:30", True),
                                        ("2026-11-26 15:35", True), ("2026-11-26 15:36", False),
                                        ("2026-11-26 12:39", False)])
def test_classroom_grace(conn, t, occupied):
    ids = seed_small(conn)
    st = room_status(conn, ids["301-A5"], at(t), grace_minutes=15)
    assert st.occupied is occupied
    assert st.room_code == "301-A5" and st.kind == "classroom"
    if occupied:
        assert st.current.course_name == "Thị giác máy tính"


def test_next_session_when_free(conn):
    ids = seed_small(conn)
    st = room_status(conn, ids["301-A5"], at("2026-11-26 20:00"), 15)
    assert not st.occupied and st.current is None
    assert st.next.start == at("2026-11-27 07:00")
    assert "Không có ca học" in st.reason


def test_free_room(conn):
    ids = seed_small(conn)
    st = room_status(conn, ids["302-A5"], at("2026-11-26 13:30"), 15)
    assert not st.occupied and st.next is None


@pytest.mark.parametrize("t,occupied", [("2026-11-23 08:00", True), ("2026-11-23 12:00", False),
                                        ("2026-11-28 09:00", False), ("2026-11-27 16:59", True)])
def test_office_hours(conn, t, occupied):
    ids = seed_small(conn)
    st = room_status(conn, ids["1203-T15"], at(t), 15)
    assert st.occupied is occupied and st.kind == "office"
    if not occupied:
        assert "Ngoài giờ hành chính" in st.reason


def test_unknown_room(conn):
    seed_small(conn)
    with pytest.raises(LookupError):
        room_status(conn, 999999, at("2026-11-26 13:00"), 15)


def test_parse_at_naive_is_vietnam_time():
    t = parse_at("2026-11-26T20:00")
    assert t.hour == 20 and t.utcoffset() == timedelta(hours=7)


def test_parse_at_utc_converted():
    t = parse_at("2026-11-26T13:00:00Z")
    assert t.hour == 20 and t.utcoffset() == timedelta(hours=7)


def test_parse_at_none():
    assert parse_at(None) is None and parse_at("") is None
