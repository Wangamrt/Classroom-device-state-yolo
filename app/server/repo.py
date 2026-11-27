"""Truy vấn DB dùng chung cho API và trang web."""
import json
from datetime import datetime

from sqlalchemy import text

from app.server.config import TZ
from app.server.services.alerts import LastAlert


def list_buildings(conn) -> list[dict]:
    rows = conn.execute(text("SELECT code, name, kind, floors FROM buildings ORDER BY kind DESC, code"))
    return [dict(r._mapping) for r in rows]


def list_rooms(conn, building_code: str) -> list[dict] | None:
    if conn.execute(text("SELECT 1 FROM buildings WHERE code = :b"), {"b": building_code}).first() is None:
        return None
    rows = conn.execute(text("SELECT id, code, floor, kind, name FROM rooms WHERE building_code = :b "
                             "ORDER BY floor, code"), {"b": building_code})
    return [dict(r._mapping) for r in rows]


def get_room(conn, room_id: int) -> dict | None:
    r = conn.execute(text("SELECT r.id, r.code, r.floor, r.kind, r.name, r.building_code, b.name AS building_name "
                          "FROM rooms r JOIN buildings b ON b.code = r.building_code WHERE r.id = :id"),
                     {"id": room_id}).first()
    return dict(r._mapping) if r else None


def last_alert(conn, room_id: int, before: datetime) -> LastAlert | None:
    # Chỉ tính cảnh báo đã thật sự gửi Telegram: lần trước chưa gửi được thì lần này phải gửi.
    r = conn.execute(text("SELECT created_at, devices_on_json FROM alerts WHERE room_id = :r AND created_at <= :t "
                          "AND telegram_status = 'sent' ORDER BY created_at DESC LIMIT 1"),
                     {"r": room_id, "t": before}).first()
    return LastAlert(r.created_at.astimezone(TZ), dict(r.devices_on_json)) if r else None


def insert_report(conn, room_id: int, captured_at: datetime, media_type: str, note: str | None,
                  result: dict) -> int:
    return conn.execute(text(
        "INSERT INTO reports(room_id, captured_at, media_type, reporter_note, result_json) "
        "VALUES (:r, :t, :m, :n, CAST(:j AS jsonb)) RETURNING id"),
        {"r": room_id, "t": captured_at, "m": media_type, "n": note, "j": json.dumps(result, ensure_ascii=False)}
    ).scalar()


def set_report_image(conn, report_id: int, path: str) -> None:
    conn.execute(text("UPDATE reports SET annotated_image_path = :p WHERE id = :id"), {"p": path, "id": report_id})


def insert_alert(conn, report_id: int, room_id: int, devices_on: dict, reason: str, telegram_status: str,
                 created_at: datetime) -> int:
    return conn.execute(text(
        "INSERT INTO alerts(report_id, room_id, devices_on_json, reason, telegram_status, created_at) "
        "VALUES (:rep, :r, CAST(:d AS jsonb), :reason, :s, :t) RETURNING id"),
        {"rep": report_id, "r": room_id, "d": json.dumps(devices_on), "reason": reason, "s": telegram_status,
         "t": created_at}).scalar()


def get_report(conn, report_id: int) -> dict | None:
    r = conn.execute(text("SELECT p.*, r.code AS room_code FROM reports p JOIN rooms r ON r.id = p.room_id "
                          "WHERE p.id = :id"), {"id": report_id}).first()
    return dict(r._mapping) if r else None


def list_alerts(conn, limit: int = 100) -> list[dict]:
    rows = conn.execute(text(
        "SELECT a.id, a.report_id, a.room_id, r.code AS room_code, a.devices_on_json AS devices_on, a.reason, "
        "a.telegram_status, a.created_at, p.result_json->>'total_watt' AS total_watt "
        "FROM alerts a JOIN rooms r ON r.id = a.room_id JOIN reports p ON p.id = a.report_id "
        "ORDER BY a.created_at DESC, a.id DESC LIMIT :n"), {"n": limit})
    return [dict(r._mapping) for r in rows]


def room_sessions(conn, room_id: int, start: datetime, end: datetime) -> list[dict]:
    rows = conn.execute(text(
        "SELECT course_name, class_code, lecturer_code, lower(period) AS start, upper(period) AS end "
        "FROM class_sessions WHERE room_id = :r AND period && tstzrange(:s, :e, '[)') ORDER BY lower(period)"),
        {"r": room_id, "s": start, "e": end})
    return [dict(r._mapping) for r in rows]


def get_alert_for_report(conn, report_id: int) -> dict | None:
    r = conn.execute(text("SELECT * FROM alerts WHERE report_id = :id"), {"id": report_id}).first()
    return dict(r._mapping) if r else None


def save_report_image(conn, report_id: int, jpeg: bytes, width: int, height: int) -> None:
    conn.execute(text("INSERT INTO report_images(report_id, jpeg, width, height) VALUES (:id, :j, :w, :h) "
                      "ON CONFLICT (report_id) DO UPDATE SET jpeg = EXCLUDED.jpeg, width = EXCLUDED.width, "
                      "height = EXCLUDED.height"), {"id": report_id, "j": jpeg, "w": width, "h": height})


def get_report_image(conn, report_id: int) -> bytes | None:
    r = conn.execute(text("SELECT jpeg FROM report_images WHERE report_id = :id"), {"id": report_id}).first()
    return bytes(r.jpeg) if r else None
