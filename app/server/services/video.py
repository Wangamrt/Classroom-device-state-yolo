"""Nhận diện trên video: lấy mẫu khung hình, theo dõi (ByteTrack) và gộp để mỗi thiết bị chỉ đếm một lần."""
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from statistics import median
from pathlib import Path

import cv2

from app.server.services.detect import encode_jpeg
from app.server.services.fan_motion import apply_fan_motion, motion_ratio


@dataclass
class VideoResult:
    counts: dict[str, int]
    annotated_jpeg: bytes
    frames_used: int
    ms: float
    fan_ratios: dict[int, float] = field(default_factory=dict)  # trung vị motion_ratio mỗi track quạt (thử nghiệm)


def aggregate_tracks(obs: list[tuple[int, int, str]], min_frames: int = 3) -> dict[str, int]:
    """obs: (frame_idx, track_id, cls_name). Mỗi track là một thiết bị; loại và trạng thái theo đa số phiếu,
    hòa phiếu trạng thái thì chọn 'on'. Track xuất hiện dưới min_frames khung bị bỏ (nhiễu)."""
    votes: dict[int, list[str]] = defaultdict(list)
    for _, tid, cls in obs:
        votes[tid].append(cls)
    out: Counter = Counter()
    for labels in votes.values():
        if len(labels) < min_frames:
            continue
        kind = Counter(c.split("_")[0] for c in labels).most_common(1)[0][0]
        states = Counter(c.split("_")[1] for c in labels if c.startswith(kind + "_"))
        state = "on" if states["on"] >= states["off"] else "off"
        out[f"{kind}_{state}"] += 1
    return dict(out)


def _track_model(detector):
    # Model riêng cho tracking: tracker gắn callback vào model, dùng chung sẽ ảnh hưởng predict ảnh.
    if getattr(detector, "_track_model", None) is None:
        from ultralytics import YOLO
        detector._track_model = YOLO(detector.model.ckpt_path)
    return detector._track_model


def detect_video(detector, path: Path, sample_fps: float = 3.0, max_seconds: float = 15.0) -> VideoResult:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("Không mở được video")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(fps / sample_fps))
    obs, used, idx = [], 0, 0
    threshold = getattr(detector, "fan_motion_threshold", None)
    ratios: dict[int, list[float]] = defaultdict(list)
    prev_gray = None
    best, best_n = None, -1
    t0 = time.perf_counter()
    with detector.lock:
        model = _track_model(detector)
        while idx < fps * max_seconds:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % step == 0:
                scale = min(1.0, 1920 / max(frame.shape[:2]))
                if scale < 1:
                    frame = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
                r = model.track(frame, persist=used > 0, tracker="bytetrack.yaml", imgsz=detector.imgsz,
                                conf=detector.conf, verbose=False)[0]
                used += 1
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if threshold is not None else None
                if r.boxes.id is not None:
                    for tid, c, xy in zip(r.boxes.id.int().tolist(), r.boxes.cls.int().tolist(), r.boxes.xyxy.tolist()):
                        obs.append((idx, tid, r.names[c]))
                        if gray is not None and prev_gray is not None and r.names[c].startswith("fan_"):
                            ratios[tid].append(motion_ratio(prev_gray, gray, xy))
                prev_gray = gray
                if len(r.boxes) > best_n:
                    best_n, best = len(r.boxes), r.plot(line_width=max(2, frame.shape[1] // 500))
            idx += 1
    cap.release()
    if used == 0:
        raise ValueError("Video không có khung hình đọc được")
    if threshold is not None:
        obs = apply_fan_motion(obs, ratios, threshold)
    return VideoResult(aggregate_tracks(obs), encode_jpeg(best), used, (time.perf_counter() - t0) * 1000,
                       {t: median(rs) for t, rs in ratios.items() if rs})
