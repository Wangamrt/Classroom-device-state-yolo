"""Sinh dữ liệu lịch học GIẢ LẬP cho các tòa nhà. Không phải lịch thật của trường.

Hàm generate() là hàm thuần: cùng seed luôn cho cùng dữ liệu.
"""
import random
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from sqlalchemy import Engine, text

from app.server.config import TZ
from app.server.db.engine import init_db

LECTURE_BUILDINGS = ["A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9"]
ADMIN_BUILDING = "T15"
ADMIN_FLOORS = 15
PERIODS = [(time(7, 0), time(9, 25)), (time(9, 35), time(12, 0)), (time(12, 55), time(15, 20)),
           (time(15, 30), time(17, 55)), (time(18, 0), time(20, 25))]
SEMESTER_START = date(2026, 9, 7)  # thứ 2
SEMESTER_WEEKS = 18
TEACH_DAYS = range(6)  # thứ 2 .. thứ 7
P_DAY, P_EVENING = 0.65, 0.35  # xác suất một ca có lớp (ca 1–4 / ca 5)
OFFICE_HOURS = [(time(7, 30), time(11, 30)), (time(13, 30), time(17, 0))]
COURSES = ["Thị giác máy tính", "Giải tích 1", "Đại số tuyến tính", "Vật lý đại cương", "Cơ học kết cấu",
           "Kỹ thuật điện", "Lập trình hướng đối tượng", "Cấu trúc dữ liệu và giải thuật", "Cơ sở dữ liệu",
           "Mạng máy tính", "Trí tuệ nhân tạo", "Học máy", "Kinh tế vận tải", "Quản trị dự án",
           "Tiếng Anh chuyên ngành", "Triết học Mác - Lênin", "Sức bền vật liệu", "Thủy lực", "Xác suất thống kê",
           "Hệ điều hành", "Kiến trúc máy tính", "Kỹ thuật phần mềm", "Cầu đường", "Kinh tế lượng"]
OFFICES = ["Phòng Đào tạo", "Phòng Công tác sinh viên", "Phòng Tổ chức cán bộ", "Phòng Hành chính tổng hợp",
           "Phòng Tài chính kế toán", "Phòng Khoa học công nghệ", "Phòng Hợp tác quốc tế", "Phòng Quản trị thiết bị",
           "Phòng Khảo thí", "Phòng Thanh tra", "Phòng họp"]


@dataclass
class SeedData:
    buildings: list[dict] = field(default_factory=list)
    rooms: list[dict] = field(default_factory=list)
    sessions: list[dict] = field(default_factory=list)
    office_hours: list[dict] = field(default_factory=list)


def _at(d: date, t: time) -> datetime:
    return datetime.combine(d, t, tzinfo=TZ)


def generate(seed: int = 0) -> SeedData:
    rng = random.Random(seed)
    data = SeedData()
    for code in LECTURE_BUILDINGS:
        floors = rng.choice([3, 5, 7])
        data.buildings.append({"code": code, "name": f"Nhà {code}", "kind": "lecture", "floors": floors})
        for f in range(1, floors + 1):
            for i in range(1, rng.choice([5, 6]) + 1):
                data.rooms.append({"code": f"{f}{i:02d}-{code}", "building_code": code, "floor": f,
                                   "kind": "classroom", "name": None})
    data.buildings.append({"code": ADMIN_BUILDING, "name": "Tòa nhà 15 tầng (hành chính)", "kind": "admin",
                           "floors": ADMIN_FLOORS})
    for f in range(1, ADMIN_FLOORS + 1):
        for i in range(1, rng.choice([3, 4]) + 1):
            data.rooms.append({"code": f"{f}{i:02d}-{ADMIN_BUILDING}", "building_code": ADMIN_BUILDING, "floor": f,
                               "kind": "office", "name": rng.choice(OFFICES)})
    for wd in range(5):
        for s, e in OFFICE_HOURS:
            data.office_hours.append({"building_code": ADMIN_BUILDING, "weekday": wd, "start_time": s, "end_time": e})

    class_no = 0
    for room in data.rooms:
        if room["kind"] != "classroom":
            continue
        for wd in TEACH_DAYS:  # thời khóa biểu một tuần, lặp lại suốt học kỳ
            for pi, (ps, pe) in enumerate(PERIODS):
                if rng.random() >= (P_EVENING if pi == 4 else P_DAY):
                    continue
                class_no += 1
                course = rng.choice(COURSES)
                cls_code = f"L{class_no:05d}"
                lecturer = f"GV{rng.randint(1, 400):03d}"
                for w in range(SEMESTER_WEEKS):
                    d = SEMESTER_START + timedelta(weeks=w, days=wd)
                    data.sessions.append({"room_code": room["code"], "course_name": course, "class_code": cls_code,
                                          "lecturer_code": lecturer, "start": _at(d, ps), "end": _at(d, pe)})
    return data


def load(engine: Engine, data: SeedData) -> None:
    """Xóa dữ liệu cũ (init_db) rồi ghi toàn bộ SeedData."""
    init_db(engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO buildings(code,name,kind,floors) VALUES (:code,:name,:kind,:floors)"), data.buildings)
        c.execute(text("INSERT INTO rooms(code,building_code,floor,kind,name) "
                       "VALUES (:code,:building_code,:floor,:kind,:name)"), data.rooms)
        ids = dict(c.execute(text("SELECT code, id FROM rooms")).all())
        rows = [{"room_id": ids[s["room_code"]], "course_name": s["course_name"], "class_code": s["class_code"],
                 "lecturer_code": s["lecturer_code"], "start": s["start"], "end": s["end"]} for s in data.sessions]
        for i in range(0, len(rows), 5000):
            c.execute(text("INSERT INTO class_sessions(room_id,course_name,class_code,lecturer_code,period) "
                           "VALUES (:room_id,:course_name,:class_code,:lecturer_code,tstzrange(:start,:end,'[)'))"),
                      rows[i:i + 5000])
        c.execute(text("INSERT INTO office_hours(building_code,weekday,start_time,end_time) "
                       "VALUES (:building_code,:weekday,:start_time,:end_time)"), data.office_hours)
