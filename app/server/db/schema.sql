-- Schema cho server cảnh báo. init_db() chạy lại file này: xóa sạch và tạo mới.
CREATE EXTENSION IF NOT EXISTS btree_gist;

DROP TABLE IF EXISTS report_images, alerts, reports, office_hours, class_sessions, rooms, buildings CASCADE;

CREATE TABLE buildings (
    code   text PRIMARY KEY,
    name   text NOT NULL,
    kind   text NOT NULL CHECK (kind IN ('lecture', 'admin')),
    floors int  NOT NULL CHECK (floors > 0)
);

CREATE TABLE rooms (
    id            serial PRIMARY KEY,
    code          text NOT NULL UNIQUE,
    building_code text NOT NULL REFERENCES buildings(code) ON DELETE CASCADE,
    floor         int  NOT NULL,
    kind          text NOT NULL CHECK (kind IN ('classroom', 'office')),
    name          text
);
CREATE INDEX rooms_building_idx ON rooms(building_code, floor);

CREATE TABLE class_sessions (
    id            serial PRIMARY KEY,
    room_id       int  NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    course_name   text NOT NULL,
    class_code    text NOT NULL,
    lecturer_code text NOT NULL,
    period        tstzrange NOT NULL,
    -- một phòng không thể có hai buổi học chồng giờ
    EXCLUDE USING gist (room_id WITH =, period WITH &&)
);

CREATE TABLE office_hours (
    building_code text NOT NULL REFERENCES buildings(code) ON DELETE CASCADE,
    weekday       int  NOT NULL CHECK (weekday BETWEEN 0 AND 6),  -- 0 = thứ 2
    start_time    time NOT NULL,
    end_time      time NOT NULL CHECK (end_time > start_time)
);

CREATE TABLE reports (
    id                   serial PRIMARY KEY,
    room_id              int NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    captured_at          timestamptz NOT NULL,
    media_type           text NOT NULL CHECK (media_type IN ('image', 'video')),
    reporter_note        text,
    result_json          jsonb NOT NULL,
    annotated_image_path text,
    created_at           timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE alerts (
    id              serial PRIMARY KEY,
    report_id       int NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    room_id         int NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    devices_on_json jsonb NOT NULL,
    reason          text NOT NULL,
    telegram_status text NOT NULL,
    created_at      timestamptz NOT NULL
);
CREATE INDEX alerts_room_time_idx ON alerts(room_id, created_at DESC);

-- Ảnh đã vẽ khung (bản thu nhỏ) lưu ngay trong DB để trang web giám sát trên Vercel
-- xem được kể cả khi laptop chạy server đang tắt. Xem ensure_extras() trong engine.py.
CREATE TABLE report_images (
    report_id  int PRIMARY KEY REFERENCES reports(id) ON DELETE CASCADE,
    jpeg       bytea NOT NULL,
    width      int NOT NULL,
    height     int NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
