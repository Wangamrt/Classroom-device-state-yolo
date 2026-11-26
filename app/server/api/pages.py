"""Trang web cho người quản lý: lịch sử cảnh báo, chi tiết báo cáo, lịch phòng."""
from datetime import date, datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.devices import DEVICES
from app.server import repo, timeutil
from app.server.config import TZ
from app.server.seed.generate import PERIODS

templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
templates.env.globals["labels"] = {k: v[0] for k, v in DEVICES.items()}
templates.env.filters["vn"] = lambda t: t.astimezone(TZ).strftime("%H:%M %d/%m/%Y") if t else ""
templates.env.filters["d"] = lambda d: d.strftime("%d/%m")
templates.env.filters["watt"] = lambda w: f"{int(w or 0):,} W".replace(",", ".")
WEEKDAYS = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7"]

router = APIRouter()


@router.get("/")
def index():
    return RedirectResponse("/alerts")


@router.get("/alerts")
def alerts_page(request: Request):
    with request.app.state.engine.begin() as c:
        alerts = repo.list_alerts(c, 200)
    return templates.TemplateResponse(request, "alerts.html", {"alerts": alerts})


@router.get("/reports/{report_id}")
def report_page(report_id: int, request: Request):
    with request.app.state.engine.begin() as c:
        rep = repo.get_report(c, report_id)
        alert = repo.get_alert_for_report(c, report_id) if rep else None
    if not rep:
        raise HTTPException(404, "Không có báo cáo")
    return templates.TemplateResponse(request, "report.html", {"rep": rep, "alert": alert})


@router.get("/rooms/{room_id}")
def room_page(room_id: int, request: Request, week: date | None = None):
    week = week or timeutil.now().date()
    monday = week - timedelta(days=week.weekday())
    days = [monday + timedelta(days=i) for i in range(6)]
    start = datetime.combine(monday, datetime.min.time(), tzinfo=TZ)
    with request.app.state.engine.begin() as c:
        room = repo.get_room(c, room_id)
        if not room:
            raise HTTPException(404, "Không có phòng")
        sessions = repo.room_sessions(c, room_id, start, start + timedelta(days=7))
    cells = {}
    for s in sessions:
        t = s["start"].astimezone(TZ)
        cells[(t.date(), t.time())] = s
    return templates.TemplateResponse(request, "room.html", {
        "room": room, "days": days, "periods": PERIODS, "cells": cells, "weekday_names": WEEKDAYS,
        "prev": monday - timedelta(days=7), "nxt": monday + timedelta(days=7)})
