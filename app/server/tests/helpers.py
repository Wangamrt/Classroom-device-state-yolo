"""Dữ liệu nhỏ dùng chung cho các test cần DB."""
from sqlalchemy import text


def seed_small(conn) -> dict:
    """Tòa A5 với phòng 301-A5 (có lớp thứ 5 26/11/2026, 12:55–15:20 và thứ 6 27/11 07:00–09:25),
    phòng 302-A5 (không có lớp), tòa T15 với phòng ban 1203-T15 (giờ hành chính T2–T6)."""
    conn.execute(text("INSERT INTO buildings(code,name,kind,floors) VALUES "
                      "('A5','Nhà A5','lecture',3), ('T15','Tòa nhà 15 tầng (hành chính)','admin',15)"))
    ids = {}
    for code, b, f, kind in [("301-A5", "A5", 3, "classroom"), ("302-A5", "A5", 3, "classroom"),
                             ("1203-T15", "T15", 12, "office")]:
        ids[code] = conn.execute(text("INSERT INTO rooms(code,building_code,floor,kind) VALUES (:c,:b,:f,:k) RETURNING id"),
                                 {"c": code, "b": b, "f": f, "k": kind}).scalar()
    for s, e in [("2026-11-26 12:55+07", "2026-11-26 15:20+07"), ("2026-11-27 07:00+07", "2026-11-27 09:25+07")]:
        conn.execute(text("INSERT INTO class_sessions(room_id,course_name,class_code,lecturer_code,period) "
                          "VALUES (:r,'Thị giác máy tính','L00001','GV017',tstzrange(:s,:e,'[)'))"),
                     {"r": ids["301-A5"], "s": s, "e": e})
    for wd in range(5):
        for s, e in [("07:30", "11:30"), ("13:30", "17:00")]:
            conn.execute(text("INSERT INTO office_hours VALUES ('T15',:w,:s,:e)"), {"w": wd, "s": s, "e": e})
    return ids
