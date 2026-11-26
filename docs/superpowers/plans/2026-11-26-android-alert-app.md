# App Android báo thiết bị quên tắt: kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Mục tiêu:** App Android chụp ảnh hoặc quay video phòng học. Server FastAPI nhận diện bằng `models/best.pt`, tra lịch giả lập trong PostgreSQL, rồi gửi cảnh báo Telegram khi phòng trống mà còn thiết bị bật.

**Kiến trúc:** Server Python chạy trong `.venv` (dùng GPU), viết bằng SQLAlchemy Core và SQL thuần trên PostgreSQL 16 chạy trong Docker. Logic thuần (quyết định cảnh báo, gộp kết quả video, sinh lịch) tách riêng khỏi I/O để test không cần GPU hay DB. App Kotlin + Compose gọi REST API.

**Công nghệ:** FastAPI, uvicorn, SQLAlchemy 2 (Core), psycopg 3, pydantic-settings, Jinja2, httpx, pytest, Ultralytics 8.4 (predict/track, ByteTrack cần gói `lap`); Kotlin 2.x, Jetpack Compose, CameraX, OkHttp, kotlinx.serialization, DataStore.

**Spec:** `docs/superpowers/specs/2026-11-26-android-alert-app-design.md`

## Ràng buộc chung

- Múi giờ `Asia/Ho_Chi_Minh`. Mọi `datetime` trong code đều có múi giờ; thời điểm không ghi múi giờ được hiểu theo giờ Việt Nam.
- Nhận diện: `imgsz=960`, `conf=0.25`, trọng số `models/best.pt`.
- Ca học: 1 07:00–09:25, 2 09:35–12:00, 3 12:55–15:20, 4 15:30–17:55, 5 18:00–20:25. Thứ 2 đến thứ 7.
- Học kỳ: 07/09/2026 đến 10/01/2027 (18 tuần). Tỉ lệ ca có lớp 55–65%.
- T15: thứ 2 đến thứ 6, 07:30–11:30 và 13:30–17:00. Không có ca học.
- Tòa A2..A9: số tầng ∈ {3,5,7}, mỗi tầng 5–6 phòng. Mã phòng `<tầng><stt 2 chữ số>-<tòa>`, ví dụ `301-A5`, `1203-T15`.
- Rìa quanh ca học `GRACE_MINUTES=15`; chống spam `COOLDOWN_MINUTES=30`.
- Video tối đa 15 giây; lấy mẫu khoảng 3 khung/giây; track xuất hiện dưới 3 khung bị bỏ.
- Giới hạn upload: ảnh 15 MB, video 60 MB.
- Giảng viên chỉ dùng mã giả `GVxxx`; không dùng tên người thật. Web và app đều ghi "Dữ liệu lịch học là giả lập".
- Không commit `.env` hay token. `data/reports/` (ảnh lưu lại) nằm trong `.gitignore`.
- Lệnh Python chạy từ thư mục gốc repo bằng `.venv/Scripts/python`. Package gốc là `app` (thêm `app/__init__.py`).

## Những chỗ test thường bỏ sót (Review Focus)

1. Ảnh dọc chụp từ điện thoại có cờ xoay EXIF: phải xoay đúng chiều trước khi nhận diện, nếu không kết quả sẽ sai. Test ở Task 6.
2. Tham số `at` không ghi múi giờ (`2026-11-26T20:00`): phải hiểu là giờ Việt Nam, không phải UTC. Test ở Task 4 và Task 9.
3. Video hỏng hoặc không đọc được khung nào: trả 422 kèm thông báo, không trả 500. Test ở Task 9.
4. Telegram lỗi hoặc hết thời gian chờ: request của app vẫn thành công; `telegram_status` bắt đầu bằng `error`. Test ở Task 8 và Task 9.
5. Ảnh không có thiết bị nào: trả kết quả rỗng, không cảnh báo, không lỗi. Test ở Task 9.

---

### Task 1: Hạ tầng (PostgreSQL, cấu hình, thư viện)

**Files:**
- Create: `docker-compose.yml`, `docker/initdb/01-test-db.sql`, `.env.example`, `requirements-server.txt`, `app/__init__.py`, `app/server/__init__.py`, `app/server/config.py`, `app/server/tests/__init__.py`, `app/server/tests/test_config.py`, `pytest.ini`
- Modify: `.gitignore` (thêm `.env`, `data/reports/`)

**Interfaces:**
- Produces: `Settings` (pydantic-settings, đọc `.env`) với các trường `database_url: str = "postgresql+psycopg://btl:btl@localhost:5433/classroom"`, `test_database_url: str = ".../classroom_test"`, `weights: Path = ROOT/"models/best.pt"`, `imgsz: int = 960`, `conf: float = 0.25`, `demo_mode: bool = False`, `grace_minutes: int = 15`, `cooldown_minutes: int = 30`, `telegram_bot_token: str = ""`, `telegram_chat_id: str = ""`, `public_base_url: str = "http://localhost:8000"`, `media_dir: Path = ROOT/"data/reports"`, `max_image_mb: int = 15`, `max_video_mb: int = 60`. `get_settings() -> Settings` có cache. `ROOT: Path` là gốc repo. `TZ = ZoneInfo("Asia/Ho_Chi_Minh")`.

- [ ] **Step 1:** Tạo `docker-compose.yml` với service `db`: image `postgres:16`, user/pass/db `btl/btl/classroom`, cổng `5433:5432`, volume tên `pgdata`, mount `docker/initdb` vào `/docker-entrypoint-initdb.d`. File `01-test-db.sql` chứa `CREATE DATABASE classroom_test;`.
- [ ] **Step 2:** Viết `requirements-server.txt`: `fastapi`, `uvicorn[standard]`, `sqlalchemy>=2`, `psycopg[binary]>=3.1`, `pydantic-settings`, `python-multipart`, `jinja2`, `httpx`, `pytest`, `lap`, `tzdata`. Cài vào `.venv`. Chạy `docker compose up -d db`.
- [ ] **Step 3:** Viết test `test_defaults` khẳng định `Settings(_env_file=None).imgsz == 960`, `.grace_minutes == 15`, `.cooldown_minutes == 30`, `.demo_mode is False`, `.weights.name == "best.pt"`. Chạy để thấy fail.
- [ ] **Step 4:** Viết `config.py`. `.env.example` liệt kê mọi biến (TELEGRAM_* để trống). `pytest.ini` khai báo `testpaths = app/server/tests` và marker `gpu`.
- [ ] **Step 5:** Chạy `.venv/Scripts/python -m pytest app/server/tests/test_config.py -v`, mong đợi PASS. Commit `feat(server): hạ tầng, cấu hình và PostgreSQL docker`.

### Task 2: Schema cơ sở dữ liệu

**Files:**
- Create: `app/server/db/__init__.py`, `app/server/db/schema.sql`, `app/server/db/engine.py`, `app/server/tests/conftest.py`, `app/server/tests/test_schema.py`

**Interfaces:**
- Produces: `make_engine(url: str) -> sqlalchemy.Engine`; `init_db(engine) -> None` (xóa và tạo lại toàn bộ bảng từ `schema.sql`). Fixture `engine` (session scope, trỏ vào `test_database_url`, gọi `init_db`) và fixture `conn` (mở transaction rồi rollback sau mỗi test) trong `conftest.py`.
- Bảng (đúng như spec 5.2): `buildings(code text pk, name text, kind text check in ('lecture','admin'), floors int)`; `rooms(id serial pk, code text unique, building_code fk, floor int, kind text check in ('classroom','office'))`; `class_sessions(id serial pk, room_id fk, course_name, class_code, lecturer_code, period tstzrange not null, EXCLUDE USING gist (room_id WITH =, period WITH &&))`; `office_hours(building_code fk, weekday int 0..6 (0 = thứ 2), start_time time, end_time time)`; `reports(id serial pk, room_id fk, captured_at timestamptz, media_type text check in ('image','video'), reporter_note text, result_json jsonb, annotated_image_path text, created_at timestamptz default now())`; `alerts(id serial pk, report_id fk, room_id fk, devices_on_json jsonb, reason text, telegram_status text, created_at timestamptz)`. Trên đầu file có `CREATE EXTENSION IF NOT EXISTS btree_gist;`. Có index trên `alerts(room_id, created_at desc)`.

- [ ] **Step 1:** Viết test `test_tables_exist` (6 bảng đều có trong `information_schema.tables`) và `test_overlapping_sessions_rejected`: chèn hai buổi học cùng phòng, khoảng `[07:00,09:25)` và `[09:00,10:00)`, cái thứ hai phải ném `sqlalchemy.exc.IntegrityError`. Thêm `test_adjacent_sessions_allowed`: `[07:00,09:25)` và `[09:25,10:00)` đều được chấp nhận.
- [ ] **Step 2:** Chạy, thấy fail.
- [ ] **Step 3:** Viết `schema.sql` (mở đầu bằng các lệnh DROP ... IF EXISTS) và `engine.py`.
- [ ] **Step 4:** Chạy `pytest app/server/tests/test_schema.py -v`, mong đợi PASS. Commit `feat(server): schema PostgreSQL`.

### Task 3: Sinh lịch học giả lập

**Files:**
- Create: `app/server/seed/__init__.py`, `app/server/seed/generate.py`, `app/server/seed/__main__.py`, `app/server/tests/test_seed.py`

**Interfaces:**
- Produces: dataclass `SeedData(buildings: list[dict], rooms: list[dict], sessions: list[dict], office_hours: list[dict])`. Mỗi phòng có khóa tạm `code` để liên kết sessions, mỗi session có `room_code`, `course_name`, `class_code`, `lecturer_code`, `start: datetime`, `end: datetime`. `generate(seed: int = 0) -> SeedData` là hàm thuần. `load(engine, data: SeedData) -> None` gọi `init_db` rồi chèn dữ liệu. CLI: `python -m app.server.seed [--seed 0]` nạp vào `database_url` và in số tòa/phòng/buổi.
- Hằng số `PERIODS: list[tuple[time, time]]` (5 ca), `SEMESTER_START = date(2026,9,7)`, `SEMESTER_WEEKS = 18`, `LECTURE_BUILDINGS = ["A2",...,"A9"]`, `ADMIN_BUILDING = "T15"`.

Cách sinh: với mỗi phòng học, tạo một thời khóa biểu theo tuần (thứ 2 đến thứ 7, 5 ca). Mỗi ô có lớp với xác suất p = 0,65 cho ca 1–4 và 0,35 cho ca 5, để tỉ lệ chung rơi vào 55–65%. Lặp thời khóa biểu đó qua 18 tuần. Tên các phòng ban của T15 lấy từ một danh sách cố định.

- [ ] **Step 1:** Viết các test cho `generate(0)`:
  - `test_buildings`: đủ 9 tòa; A2..A9 có `floors in {3,5,7}`; T15 có `floors == 15` và `kind == "admin"`.
  - `test_rooms_per_floor`: mỗi tầng của tòa giảng đường có 5–6 phòng; mã phòng khớp regex `^\d{3,4}-(A[2-9]|T15)$`; `1203-T15` có trong danh sách.
  - `test_no_overlap`: không phòng nào có hai buổi chồng giờ.
  - `test_occupancy`: số buổi chia cho (số phòng học × 6 ngày × 5 ca × 18 tuần) nằm trong [0,55; 0,65].
  - `test_calendar`: mọi buổi có `start.weekday() <= 5`, nằm trong học kỳ, giờ bắt đầu thuộc `PERIODS`, có múi giờ.
  - `test_deterministic`: hai lần `generate(0)` cho kết quả bằng nhau, còn `generate(1)` khác.
  - `test_no_session_in_t15`.
  - `test_lecturer_codes`: mọi `lecturer_code` khớp `^GV\d{3}$`.
- [ ] **Step 2:** Chạy, thấy fail. Viết `generate.py`. Chạy lại, mong đợi PASS.
- [ ] **Step 3:** Viết test `test_load` (dùng fixture `engine`): sau `load`, đếm dòng trong DB khớp với độ dài các danh sách. Viết `load` bằng `executemany` theo lô và `__main__.py`.
- [ ] **Step 4:** Chạy `python -m app.server.seed` trên DB thật, in ra khoảng 9 tòa, ~300 phòng, ~60 nghìn buổi. Commit `feat(server): sinh lịch học giả lập`.

### Task 4: Tra trạng thái phòng theo lịch

**Files:**
- Create: `app/server/services/__init__.py`, `app/server/services/schedule.py`, `app/server/timeutil.py`, `app/server/tests/test_schedule.py`

**Interfaces:**
- Consumes: bảng từ Task 2, `load` từ Task 3 (test tự chèn dữ liệu nhỏ, không dùng seed đầy đủ).
- Produces: `parse_at(s: str | None) -> datetime | None` trong `timeutil.py` (ISO 8601; không có múi giờ thì gắn `TZ`). `now() -> datetime` (có múi giờ `TZ`). Dataclass `SessionInfo(course_name, class_code, start, end)`. Dataclass `RoomStatus(room_id: int, room_code: str, kind: str, occupied: bool, reason: str, current: SessionInfo | None, next: SessionInfo | None)`. `room_status(conn, room_id: int, at: datetime, grace_minutes: int) -> RoomStatus`; ném `LookupError` khi không có phòng. Với `office`: `occupied` là T có nằm trong `office_hours` hay không; `reason` là chuỗi tiếng Việt, ví dụ "Đang có lớp X (ca ...)", "Không có ca học", "Ngoài giờ hành chính".

- [ ] **Step 1:** Viết test với một phòng có buổi học thứ 5 26/11/2026 từ 12:55 đến 15:20:
  - `at = 12:40` → `occupied`, `at = 15:35` → `occupied`, `at = 15:36` → không, `at = 12:39` → không.
  - Khi không occupied thì `next` là buổi kế tiếp, nếu có.
  - Phòng ban T15: thứ 2 lúc 08:00 → `occupied`; thứ 2 lúc 12:00 → không; thứ 7 lúc 09:00 → không.
  - `parse_at("2026-11-26T20:00")` trả về 20:00 có `tzinfo` là Asia/Ho_Chi_Minh (so `utcoffset() == timedelta(hours=7)`). `parse_at("2026-11-26T13:00:00Z")` trả về 20:00 giờ Việt Nam.
  - Phòng không tồn tại → `LookupError`.
- [ ] **Step 2:** Chạy, thấy fail. Viết bằng SQL: `period && tstzrange(:at - grace, :at + grace, '[]')` hiểu theo nghĩa T nằm trong buổi đã nới rộng (`lower(period) - grace <= :at AND :at <= upper(period) + grace`).
- [ ] **Step 3:** Chạy `pytest app/server/tests/test_schedule.py -v`, mong đợi PASS. Commit `feat(server): tra trạng thái phòng theo lịch`.

### Task 5: Quy tắc quyết định cảnh báo

**Files:**
- Create: `app/server/services/alerts.py`, `app/server/tests/test_alerts.py`

**Interfaces:**
- Consumes: `RoomStatus` (Task 4).
- Produces: dataclass `LastAlert(created_at: datetime, devices_on: dict[str,int])`. Dataclass `Decision(alert: bool, send_telegram: bool, reason: str)`. Hàm thuần `decide(devices_on: dict[str,int], status: RoomStatus, last: LastAlert | None, at: datetime, cooldown_minutes: int) -> Decision`. Khóa của `devices_on` là loại thiết bị (`aircon|board|fan|light`), giá trị > 0; dict rỗng nghĩa là không có thiết bị nào bật.

- [ ] **Step 1:** Viết các test:
  - Không có thiết bị bật → `alert False`, reason "Tất cả thiết bị đã tắt".
  - Phòng đang có lớp → `alert False`, reason lấy từ `status.reason`.
  - Phòng trống, không có `last` → `alert True, send_telegram True`.
  - `last` cách đây 10 phút, cùng `devices_on` → `alert True, send_telegram False`.
  - `last` cách 10 phút nhưng `devices_on` khác → gửi.
  - `last` cách đúng 31 phút → gửi.
- [ ] **Step 2:** Chạy, thấy fail. Viết `decide`. Chạy lại, mong đợi PASS. Commit `feat(server): quy tắc cảnh báo`.

### Task 6: Nhận diện ảnh và bảng thiết bị dùng chung

**Files:**
- Create: `app/devices.py`, `app/server/services/detect.py`, `app/server/tests/test_detect.py`, `app/server/tests/test_devices.py`
- Modify: `app/gradio_app.py` (bỏ `DEVICES` và `summarize`, import từ `app/devices.py`; giữ nguyên hành vi)

**Interfaces:**
- Produces trong `app/devices.py`: `DEVICES: dict[str, tuple[str, int]]` (chuyển nguyên từ gradio_app: aircon 1000, board 250, fan 60, light 36). `devices_on(counts: dict[str,int]) -> dict[str,int]` (từ số đếm theo lớp `x_on/x_off` ra số thiết bị đang bật theo loại, bỏ các loại bằng 0). `summary_rows(counts) -> list[dict]`, mỗi dòng gồm `type, label, on, off, watt`. `total_watt(counts) -> int`.
- Produces trong `detect.py`: dataclass `Box(cls_name: str, conf: float, xyxy: tuple[float,float,float,float])`. Dataclass `ImageResult(boxes: list[Box], counts: dict[str,int], annotated_jpeg: bytes, ms: float, width: int, height: int)`. Lớp `Detector(weights: Path, imgsz: int, conf: float)` với các phương thức `detect_bgr(img: np.ndarray) -> ImageResult` và `detect_bytes(data: bytes) -> ImageResult` (giải mã bằng PIL, áp `ImageOps.exif_transpose`, chuyển sang BGR; ảnh không đọc được thì ném `ValueError`). Có `threading.Lock` quanh model. Thuộc tính `model` dùng lại được cho Task 7.

- [ ] **Step 1:** Viết test thuần cho `devices_on({"aircon_on":1,"aircon_off":2,"fan_off":6}) == {"aircon":1}` và `total_watt` của counts đó bằng 1000.
- [ ] **Step 2:** Viết test `@pytest.mark.gpu` (chạy được trên CPU, chỉ chậm hơn):
  - `test_example_counts`: với `app/examples/A2_P1_01_*.jpg`, `counts == {"aircon_on":1,"aircon_off":2,"fan_off":6,"light_off":2}`.
  - `test_exif_rotation`: lưu cùng ảnh đã xoay 90° kèm EXIF Orientation=6 (ảnh dọc chụp từ điện thoại). `detect_bytes` phải cho cùng `counts` và `width > height`.
  - `test_bad_bytes`: `detect_bytes(b"xx")` ném `ValueError`.
- [ ] **Step 3:** Chạy, thấy fail. Viết `devices.py`, `detect.py`, rồi sửa gradio_app.
- [ ] **Step 4:** Chạy `pytest app/server/tests/test_detect.py app/server/tests/test_devices.py -v`, mong đợi PASS. `python -c "import ast;ast.parse(open('app/gradio_app.py',encoding='utf8').read())"`. Commit `feat(server): nhận diện ảnh, bảng thiết bị dùng chung`.

### Task 7: Video, theo dõi và gộp kết quả

**Files:**
- Create: `app/server/services/video.py`, `app/server/tests/test_video.py`

**Interfaces:**
- Consumes: `Detector.model`, `Detector.imgsz`, `conf`, lock (Task 6).
- Produces: hàm thuần `aggregate_tracks(obs: list[tuple[int, int, str]], min_frames: int = 3) -> dict[str,int]`. Mỗi `obs` là `(frame_idx, track_id, cls_name)`. Với mỗi track: loại thiết bị lấy theo đa số phiếu trên phần trước `_`; trạng thái lấy theo đa số phiếu trong các phiếu đúng loại đó; hòa phiếu thì chọn `on`. Track có dưới `min_frames` khung bị bỏ. Kết quả là số đếm theo lớp, ví dụ `{"fan_off":2}`.
- Dataclass `VideoResult(counts: dict[str,int], annotated_jpeg: bytes, frames_used: int, ms: float)`. Hàm `detect_video(detector, path: Path, sample_fps: float = 3.0, max_seconds: float = 15.0) -> VideoResult`: đọc bằng cv2, bước lấy mẫu `max(1, round(fps / sample_fps))`, gọi `model.track(frame, persist=True, tracker="bytetrack.yaml", imgsz, conf, verbose=False)`, reset tracker trước mỗi video (tạo predictor mới bằng `persist=False` ở khung đầu). Ảnh đại diện là khung có nhiều box nhất. Video không có khung nào đọc được thì ném `ValueError`.

- [ ] **Step 1:** Viết test thuần cho `aggregate_tracks`:
  - Track 1 có 5 phiếu `fan_off` → `{"fan_off":1}`.
  - Track 2 có 3 phiếu `fan_on` và 2 phiếu `fan_off` → `fan_on`.
  - Track 3 có 2 khung → bị bỏ.
  - Track 4 có 2 `light_on` và 2 `light_off` → `light_on`.
  - Track 5 có 4 `aircon_off` và 1 `fan_off` → `aircon_off`.
  - Kiểm tra cả tổng.
- [ ] **Step 2:** Viết test `@pytest.mark.gpu`:
  - `test_static_video`: ghi mp4 (mp4v, 10 fps, 3 giây) lặp lại ảnh A2_P1_01. `detect_video(...).counts` phải bằng counts ở Task 6; `frames_used` trong khoảng 8–10.
  - `test_unreadable_video`: file rác ném `ValueError`.
- [ ] **Step 3:** Chạy, thấy fail. Viết `video.py`. Chạy `pytest app/server/tests/test_video.py -v`, mong đợi PASS. Commit `feat(server): video với tracking và gộp đa số phiếu`.

### Task 8: Gửi Telegram

**Files:**
- Create: `app/server/services/telegram.py`, `app/server/tests/test_telegram.py`

**Interfaces:**
- Produces: `format_caption(room_code: str, at: datetime, devices_on: dict[str,int], watt: int, reason: str, link: str) -> str`. Nhãn tiếng Việt lấy từ `DEVICES`; giờ theo dạng `HH:MM dd/mm/YYYY`. Ví dụ dòng đầu: `⚠️ Phòng 301-A5 còn thiết bị đang bật`. `send_alert(token: str, chat_id: str, photo: bytes, caption: str, client: httpx.Client | None = None, timeout: float = 10) -> str` gọi POST `https://api.telegram.org/bot{token}/sendPhoto` (multipart, gồm `chat_id`, `caption`, `photo`). Trả `"sent"` khi thành công, `"not_configured"` khi token hoặc chat_id rỗng, `"error: <mô tả ngắn>"` khi HTTP lỗi, ngoại lệ hoặc hết thời gian chờ. Hàm không bao giờ ném lỗi.

- [ ] **Step 1:** Viết test dùng `httpx.MockTransport`:
  - Thành công → `"sent"`, request đi tới đúng URL và có `chat_id`.
  - HTTP 401 → bắt đầu bằng `"error"`.
  - Transport ném `httpx.ConnectTimeout` → bắt đầu bằng `"error"`.
  - Token rỗng → `"not_configured"` và không có request nào.
  - Caption chứa "301-A5", "Điều hòa: 1", "1.000 W" hoặc "1000 W" (chọn một kiểu định dạng và test đúng kiểu đó) cùng đường link.
- [ ] **Step 2:** Chạy, thấy fail. Viết `telegram.py`. Chạy lại, mong đợi PASS. Commit `feat(server): gửi cảnh báo Telegram`.

### Task 9: API và luồng xử lý báo cáo

**Files:**
- Create: `app/server/main.py`, `app/server/api/__init__.py`, `app/server/api/routes.py`, `app/server/services/reports.py`, `app/server/repo.py`, `app/server/tests/test_api.py`
- Modify: `.gitignore` (thêm `data/reports/` nếu Task 1 chưa thêm)

**Interfaces:**
- Consumes: mọi thứ từ Task 2 đến Task 8.
- Produces:
  - `repo.py`: `list_buildings(conn)`, `list_rooms(conn, building_code)`, `last_alert(conn, room_id) -> LastAlert | None`, `insert_report(conn, ...) -> int`, `insert_alert(conn, ...) -> int`, `list_alerts(conn, limit=100)`, `room_sessions(conn, room_id, start, end)`.
  - `services/reports.py`: `process_report(conn, detector, settings, room_id: int, data: bytes, filename: str, content_type: str, note: str | None, at: datetime, sender: Callable[[bytes,str],str]) -> dict`.
  - `main.py`: `create_app(settings=None, detector=None, sender=None) -> FastAPI`, cùng biến toàn cục `api = create_app()`, khởi tạo trễ để test không phải nạp model. Phân biệt ảnh và video theo `content_type` (`image/jpeg|png|webp`, `video/mp4|3gpp|quicktime`); loại khác trả 415.
- Các endpoint đúng như bảng ở spec 5.6:
  - `GET /api/meta` trả `{"demo_mode": bool, "simulated_data_notice": "Dữ liệu lịch học là giả lập"}`, để app biết có hiện ô giờ giả lập hay không.
  - `POST /api/reports` trả JSON: `report_id, room_code, media_type, at (ISO), counts, rows (summary_rows), devices_on, total_watt, decision{alert, send_telegram, reason}, telegram_status, room_status{occupied, reason, current, next}, image_url, ms`.
- Lưu ảnh đã vẽ khung vào `media_dir/<report_id>.jpg`. Link trong Telegram là `{public_base_url}/reports/{id}`.

- [ ] **Step 1:** Viết `test_api.py` dùng `TestClient(create_app(settings_test, detector=FakeDetector(counts), sender=FakeSender()))`. `FakeDetector` có `detect_bytes` trả `ImageResult` cố định và `detect_video_path` trả `VideoResult`. Các test:
  - `GET /api/buildings` có 9 tòa (dùng seed nhỏ hoặc chèn tay).
  - Phòng đang có lớp + `aircon_on:1` → `decision.alert False`, sender không được gọi.
  - Phòng trống + `DEMO_MODE=true`, `at=2026-11-26T22:00` (không ghi múi giờ) → `alert True`, `telegram_status == "sent"`, `at` trả về có `+07:00`.
  - Gửi lại sau 1 phút với cùng thiết bị → `alert True`, `send_telegram False`, sender chỉ được gọi 1 lần.
  - Khi `DEMO_MODE=false` thì `at` bị bỏ qua: patch `timeutil.now` thành giờ đang có lớp → không cảnh báo.
  - Sender trả `"error: timeout"` → HTTP 200, `telegram_status` bắt đầu bằng `error`, bảng alerts có dòng.
  - Không có box nào → 200, `counts == {}`, `alert False`.
  - `content_type` là `text/plain` → 415.
  - Ảnh quá 15 MB → 413.
  - `room_id` không tồn tại → 404.
  - Video mà detector ném `ValueError` → 422 kèm `detail`.
  - `GET /api/reports/{id}/image` → 200 `image/jpeg`.
- [ ] **Step 2:** Chạy, thấy fail. Viết `repo.py`, `reports.py`, `routes.py`, `main.py`.
- [ ] **Step 3:** Chạy `pytest app/server/tests -v -m "not gpu"`, mong đợi PASS. Sau đó chạy smoke test thật: `uvicorn app.server.main:api --host 0.0.0.0 --port 8000`, gửi `curl -F room_id=... -F file=@app/examples/A2_P1_01_*.jpg` và thấy JSON có `counts`. Commit `feat(server): REST API và luồng xử lý báo cáo`.

### Task 10: Trang web lịch sử và lịch phòng

**Files:**
- Create: `app/server/templates/base.html`, `alerts.html`, `report.html`, `room.html`, `app/server/api/pages.py`, `app/server/tests/test_pages.py`
- Modify: `app/server/main.py` (gắn router trang web, mount `/media`)

**Interfaces:**
- Consumes: các hàm trong `repo.py` (Task 9).
- Produces: `GET /` chuyển hướng tới `/alerts`; `GET /alerts` (bảng: thời gian, phòng, thiết bị bật, công suất, trạng thái Telegram, ảnh thu nhỏ); `GET /reports/{id}` (ảnh lớn, bảng thiết bị, quyết định); `GET /rooms/{id}?week=YYYY-MM-DD` (lưới thứ 2 đến thứ 7 × 5 ca). Mọi trang có chân trang ghi "Dữ liệu lịch học là giả lập, không phải lịch thật của trường."

- [ ] **Step 1:** Viết test:
  - `/alerts` sau khi tạo một cảnh báo → 200, chứa mã phòng và câu thông báo dữ liệu giả lập.
  - `/rooms/{id}` → 200, chứa "Ca 1" và tên môn đã chèn.
  - `/reports/{id}` → 200.
- [ ] **Step 2:** Chạy, thấy fail. Viết template (CSS nhỏ nhúng trong `base.html`, không dùng CDN) và router. Chạy lại, mong đợi PASS. Commit `feat(server): trang web lịch sử cảnh báo và lịch phòng`.

### Task 11: App Android, khung project, API client và màn chọn phòng

**Files:**
- Create: `app/android/` (Gradle Kotlin DSL: `settings.gradle.kts`, `build.gradle.kts`, `gradle/libs.versions.toml`, gradle wrapper, `app/build.gradle.kts`, `AndroidManifest.xml`, `res/xml/network_security_config.xml`), package `vn.edu.utc.devicewatch`: `data/Models.kt`, `data/ApiClient.kt`, `data/SettingsStore.kt`, `ui/RoomPickerScreen.kt`, `ui/SettingsScreen.kt`, `MainActivity.kt`, `app/src/test/.../ApiClientTest.kt`
- Prerequisite: cài Android command-line tools vào `%LOCALAPPDATA%\Android\Sdk` cùng các gói `platform-tools`, `platforms;android-35`, `build-tools;35.0.0`; đặt `ANDROID_HOME`. Tạo Gradle wrapper (8.x) bằng một bản Gradle tải về tạm.

**Interfaces:**
- Consumes: JSON từ `/api/meta`, `/api/buildings`, `/api/buildings/{code}/rooms`, `/api/rooms/{id}/status`, `/api/reports` (Task 9). Tên trường giữ nguyên snake_case, dùng `@SerialName`.
- Produces: `class ApiClient(baseUrl: String, http: OkHttpClient)` với các hàm suspend `meta()`, `buildings()`, `rooms(code)`, `roomStatus(id, at: String?)`, `submitReport(roomId: Int, file: File, mime: String, note: String?, at: String?): ReportResult`. Data class `ReportResult` phản ánh đúng JSON của Task 9. `SettingsStore` (DataStore) lưu `serverUrl` (mặc định `http://192.168.1.10:8000`), `note`, `simulatedAt: String?`.
- Cấu hình: `minSdk 26`, `targetSdk 35`. Quyền `INTERNET`, `CAMERA`, `RECORD_AUDIO`. Cho phép cleartext qua `network_security_config` (`cleartextTrafficPermitted="true"` ở base-config, vì địa chỉ server do người dùng nhập).

- [ ] **Step 1:** Viết `ApiClientTest` dùng `MockWebServer`:
  - Phân tích được đúng một JSON mẫu của `/api/reports` (copy từ phản hồi thật ở smoke test Task 9).
  - `submitReport` gửi multipart có `room_id` và `file`.
- [ ] **Step 2:** Chạy `gradlew testDebugUnitTest`, thấy fail. Viết `Models`, `ApiClient`, `SettingsStore`, hai màn hình (chọn tòa từ dropdown, danh sách phòng nhóm theo tầng, thẻ trạng thái phòng; màn cài đặt có ô giờ giả lập chỉ hiện khi `demo_mode`).
- [ ] **Step 3:** Chạy `gradlew testDebugUnitTest assembleDebug`, mong đợi BUILD SUCCESSFUL và tạo ra file `app-debug.apk`. Commit `feat(android): khung app, API client, chọn phòng`.

### Task 12: App Android, chụp/quay và màn kết quả

**Files:**
- Create: `ui/CaptureScreen.kt`, `ui/ResultScreen.kt`, `ui/AppNav.kt`, `capture/CameraController.kt`
- Modify: `MainActivity.kt`

**Interfaces:**
- Consumes: `ApiClient.submitReport`, `SettingsStore` (Task 11).
- Produces: luồng Chọn phòng → Chụp/Quay → Kết quả. CameraX `ImageCapture` lưu JPEG vào cache; `VideoCapture<Recorder>` quay tối đa 15 giây (tự dừng); hoặc chọn từ thư viện bằng `PickVisualMedia` (ảnh hoặc video). Màn kết quả có:
  - ảnh tải từ `image_url` (giải mã bằng `BitmapFactory` qua OkHttp, không thêm thư viện ảnh);
  - bảng `rows`;
  - thẻ kết luận theo `decision`: đỏ "Đã gửi cảnh báo cho quản lý" khi `send_telegram`, cam "Đã ghi nhận (đã cảnh báo gần đây)" khi alert mà không gửi, xanh với `reason` trong các trường hợp còn lại;
  - dòng ghi `room_status.reason`.

- [ ] **Step 1:** Viết code và chạy `gradlew assembleDebug`, mong đợi BUILD SUCCESSFUL.
- [ ] **Step 2:** Kiểm tra thủ công trên điện thoại thật theo danh sách ở Task 13. Ghi kết quả vào commit message. Commit `feat(android): chụp ảnh, quay video, màn kết quả`.

### Task 13: Hướng dẫn chạy và kiểm tra đầu cuối

**Files:**
- Create: `run_server.bat`, `app/server/README.md`
- Modify: `README.md` (thêm mục "App Android và server cảnh báo"), `setup_env.bat` (cài thêm `requirements-server.txt`)

- [ ] **Step 1:** `run_server.bat` kiểm tra `.venv`, chạy `docker compose up -d db`, seed nếu DB còn trống (`python -m app.server.seed --if-empty`; thêm cờ `--if-empty` vào Task 3 CLI ở bước này), rồi `uvicorn app.server.main:api --host 0.0.0.0 --port 8000`.
- [ ] **Step 2:** `app/server/README.md` hướng dẫn:
  - tạo bot qua BotFather và lấy `chat_id`;
  - mở cổng 8000 trên Windows Firewall;
  - tìm IP LAN bằng `ipconfig`;
  - dùng cloudflared làm phương án dự phòng;
  - cài APK.
- [ ] **Step 3:** Kiểm tra đầu cuối, đánh dấu từng mục:
  - (1) chụp phòng đang có lớp → không cảnh báo;
  - (2) bật demo, đặt 22:00 → nhận Telegram có ảnh;
  - (3) gửi lại ngay → không gửi Telegram lần hai;
  - (4) quay video 10 giây lia qua phòng → số thiết bị hợp lý, không bị nhân lên;
  - (5) ảnh dọc → khung vẽ đúng chỗ;
  - (6) tắt server → app báo lỗi kết nối dễ hiểu.
- [ ] **Step 4:** Chạy toàn bộ test `pytest app/server/tests -v`, mong đợi PASS. Commit `docs: hướng dẫn chạy server và app Android`.

### Task 14 (thử nghiệm, không bắt buộc): Nhận biết quạt quay bằng chuyển động

**Files:**
- Create: `app/server/services/fan_motion.py`, `app/server/tests/test_fan_motion.py`, `scripts/eval_fan_motion.py`
- Modify: `app/server/services/video.py` (bật bằng `settings.fan_motion=False` mặc định)

**Interfaces:**
- Produces: `motion_ratio(prev_gray: np.ndarray, cur_gray: np.ndarray, xyxy, ring: float = 0.25) -> float`, bằng trung bình |diff| bên trong box chia cho trung bình |diff| ở vùng viền quanh box (cộng epsilon). Trong `detect_video`, nếu track quạt có trung vị `motion_ratio` vượt `FAN_MOTION_THRESHOLD` thì phiếu của track đó đổi thành `fan_on`.

- [ ] **Step 1:** Viết test tổng hợp:
  - Ảnh nền tĩnh, có một hình quạt xoay giữa hai khung → ratio > 2.
  - Cả khung dịch 3px, mô phỏng tay rung → ratio < 1,5.
- [ ] **Step 2:** Viết code. Chạy test, mong đợi PASS.
- [ ] **Step 3:** `scripts/eval_fan_motion.py` chạy trên các video tự quay trong `data/fan_videos/{on,off}/`, in ratio của từng video và chọn ngưỡng. Chỉ đổi mặc định thành bật khi tách được hai nhóm. Ghi kết quả vào `outputs/fan_motion_eval.csv`. Commit `feat(server): thử nghiệm nhận biết quạt quay`.
