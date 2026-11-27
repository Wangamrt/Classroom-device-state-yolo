"""REST API cho app Android."""
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response

from app.server import repo, timeutil
from app.server.services.reports import ReportError, media_type_of, process_report, status_json
from app.server.services.schedule import room_status

router = APIRouter(prefix="/api")


def _conn(request: Request):
    return request.app.state.engine.begin()


@router.get("/meta")
def meta(request: Request):
    return {"demo_mode": request.app.state.settings.demo_mode,
            "simulated_data_notice": "Dữ liệu lịch học là giả lập"}


@router.get("/buildings")
def buildings(request: Request):
    with _conn(request) as c:
        return repo.list_buildings(c)


@router.get("/buildings/{code}/rooms")
def rooms(code: str, request: Request):
    with _conn(request) as c:
        rows = repo.list_rooms(c, code)
    if rows is None:
        raise HTTPException(404, f"Không có tòa {code}")
    return rows


def _when(request: Request, at: str | None):
    s = request.app.state.settings
    try:
        t = timeutil.parse_at(at) if s.demo_mode else None
    except ValueError:
        raise HTTPException(422, f"Thời điểm không hợp lệ: {at!r}")
    return t or timeutil.now()


@router.get("/rooms/{room_id}/status")
def status(room_id: int, request: Request, at: str | None = None):
    with _conn(request) as c:
        try:
            st = room_status(c, room_id, _when(request, at), request.app.state.settings.grace_minutes)
        except LookupError as e:
            raise HTTPException(404, str(e))
    return status_json(st)


@router.post("/reports")
def create_report(request: Request, room_id: int = Form(...), file: UploadFile = File(...),
                  note: str | None = Form(None), at: str | None = Form(None)):
    s = request.app.state.settings
    try:
        kind = media_type_of(file.content_type, file.filename)
    except ReportError as e:
        raise HTTPException(e.status, e.detail)
    limit = (s.max_image_mb if kind == "image" else s.max_video_mb) * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Tệp quá lớn (tối đa {limit // (1024 * 1024)} MB)")
    when = _when(request, at)
    with _conn(request) as c:
        try:
            return process_report(c, request.app.state.get_detector(), s, room_id, data, kind,
                                  (note or None), when, request.app.state.sender)
        except ReportError as e:
            raise HTTPException(e.status, e.detail)


@router.get("/reports/{report_id}/image")
def report_image(report_id: int, request: Request):
    with _conn(request) as c:
        rep = repo.get_report(c, report_id)
        if rep and not (rep["annotated_image_path"] and Path(rep["annotated_image_path"]).exists()):
            # Ảnh gốc trên ổ đĩa không còn (đổi máy, xóa thư mục data/): dùng bản thu nhỏ trong DB.
            small = repo.get_report_image(c, report_id)
            if small:
                return Response(small, media_type="image/jpeg")
    if not rep or not rep["annotated_image_path"] or not Path(rep["annotated_image_path"]).exists():
        raise HTTPException(404, "Không có ảnh")
    return FileResponse(rep["annotated_image_path"], media_type="image/jpeg")


@router.get("/alerts")
def alerts(request: Request, limit: int = 100):
    with _conn(request) as c:
        return repo.list_alerts(c, min(limit, 500))
