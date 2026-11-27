import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

TABLES = {"buildings", "rooms", "class_sessions", "office_hours", "reports", "alerts", "report_images"}


def _room(conn):
    conn.execute(text("INSERT INTO buildings(code,name,kind,floors) VALUES ('A5','Nhà A5','lecture',3)"))
    return conn.execute(text("INSERT INTO rooms(code,building_code,floor,kind) VALUES ('301-A5','A5',3,'classroom') RETURNING id")).scalar()


def _session(conn, room, start, end):
    conn.execute(text(
        "INSERT INTO class_sessions(room_id,course_name,class_code,lecturer_code,period) "
        "VALUES (:r,'Môn','L1','GV001',tstzrange(:s,:e,'[)'))"), {"r": room, "s": start, "e": end})


def test_tables_exist(conn):
    names = set(conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")).scalars())
    assert TABLES <= names


def test_overlapping_sessions_rejected(conn):
    r = _room(conn)
    _session(conn, r, "2026-11-26 07:00+07", "2026-11-26 09:25+07")
    with pytest.raises(IntegrityError):
        with conn.begin_nested():
            _session(conn, r, "2026-11-26 09:00+07", "2026-11-26 10:00+07")


def test_adjacent_sessions_allowed(conn):
    r = _room(conn)
    _session(conn, r, "2026-11-26 07:00+07", "2026-11-26 09:25+07")
    _session(conn, r, "2026-11-26 09:25+07", "2026-11-26 10:00+07")
    assert conn.execute(text("SELECT count(*) FROM class_sessions")).scalar() == 2
