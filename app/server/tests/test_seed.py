import re
from collections import Counter, defaultdict
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.server.db.engine import init_db
from app.server.seed.generate import (LECTURE_BUILDINGS, PERIODS, SEMESTER_START, SEMESTER_WEEKS, generate, load)


@pytest.fixture(scope="module")
def data():
    return generate(0)


def test_buildings(data):
    b = {x["code"]: x for x in data.buildings}
    assert set(b) == set(LECTURE_BUILDINGS) | {"T15"} and len(b) == 9
    assert all(b[c]["floors"] in {3, 5, 7} and b[c]["kind"] == "lecture" for c in LECTURE_BUILDINGS)
    assert b["T15"]["floors"] == 15 and b["T15"]["kind"] == "admin"


def test_rooms_per_floor(data):
    per_floor = Counter((r["building_code"], r["floor"]) for r in data.rooms if r["building_code"] != "T15")
    assert per_floor and all(5 <= n <= 6 for n in per_floor.values())
    assert all(re.fullmatch(r"\d{3,4}-(A[2-9]|T15)", r["code"]) for r in data.rooms)
    assert "1203-T15" in {r["code"] for r in data.rooms}
    assert all(r["kind"] == ("office" if r["building_code"] == "T15" else "classroom") for r in data.rooms)


def test_no_overlap(data):
    by_room = defaultdict(list)
    for s in data.sessions:
        by_room[s["room_code"]].append((s["start"], s["end"]))
    for spans in by_room.values():
        spans.sort()
        assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))


def test_occupancy(data):
    classrooms = sum(r["kind"] == "classroom" for r in data.rooms)
    rate = len(data.sessions) / (classrooms * 6 * 5 * SEMESTER_WEEKS)
    assert 0.55 <= rate <= 0.65


def test_calendar(data):
    end = SEMESTER_START + timedelta(weeks=SEMESTER_WEEKS)
    starts = {p[0] for p in PERIODS}
    for s in data.sessions:
        assert s["start"].tzinfo is not None
        assert s["start"].weekday() <= 5
        assert SEMESTER_START <= s["start"].date() < end
        assert s["start"].timetz().replace(tzinfo=None) in starts


def test_deterministic(data):
    assert generate(0) == data
    assert generate(1) != data


def test_no_session_in_t15(data):
    assert not any(s["room_code"].endswith("-T15") for s in data.sessions)
    assert {h["building_code"] for h in data.office_hours} == {"T15"}


def test_lecturer_codes(data):
    assert all(re.fullmatch(r"GV\d{3}", s["lecturer_code"]) for s in data.sessions)


def test_load(engine, data):
    load(engine, data)
    try:
        with engine.connect() as c:
            n = {t: c.execute(text(f"SELECT count(*) FROM {t}")).scalar()
                 for t in ("buildings", "rooms", "class_sessions", "office_hours")}
    finally:
        init_db(engine)  # trả DB test về trạng thái rỗng cho các test khác
    assert n == {"buildings": len(data.buildings), "rooms": len(data.rooms),
                 "class_sessions": len(data.sessions), "office_hours": len(data.office_hours)}
