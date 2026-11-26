"""Nhận diện thiết bị trên ảnh bằng mô hình YOLO đã huấn luyện (models/best.pt)."""
import io
import threading
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


@dataclass
class Box:
    cls_name: str
    conf: float
    xyxy: tuple[float, float, float, float]


@dataclass
class ImageResult:
    boxes: list[Box]
    counts: dict[str, int]
    annotated_jpeg: bytes
    ms: float
    width: int
    height: int


def encode_jpeg(bgr: np.ndarray, quality: int = 85) -> bytes:
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("Không mã hóa được ảnh JPEG")
    return buf.tobytes()


def result_to_image(r, ms: float) -> ImageResult:
    names = r.names
    boxes = [Box(names[int(c)], float(p), tuple(float(v) for v in xy))
             for c, p, xy in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist())]
    h, w = r.orig_shape
    lw = max(2, w // 500)
    return ImageResult(boxes, dict(Counter(b.cls_name for b in boxes)), encode_jpeg(r.plot(line_width=lw)), ms, w, h)


class Detector:
    def __init__(self, weights: Path, imgsz: int, conf: float):
        from ultralytics import YOLO
        self.model = YOLO(str(weights))
        self.imgsz, self.conf = imgsz, conf
        self.lock = threading.Lock()  # một model dùng chung cho mọi request
        self.fan_motion_threshold: float | None = None  # None = tắt thử nghiệm quạt quay

    def detect_bgr(self, img: np.ndarray) -> ImageResult:
        with self.lock:
            t = time.perf_counter()
            r = self.model.predict(img, imgsz=self.imgsz, conf=self.conf, verbose=False)[0]
            ms = (time.perf_counter() - t) * 1000
        return result_to_image(r, ms)

    def detect_bytes(self, data: bytes) -> ImageResult:
        try:
            img = Image.open(io.BytesIO(data))
            img = ImageOps.exif_transpose(img).convert("RGB")  # ảnh dọc từ điện thoại
        except (UnidentifiedImageError, OSError) as e:
            raise ValueError(f"Không đọc được ảnh: {e}") from e
        return self.detect_bgr(np.asarray(img)[:, :, ::-1].copy())

    def detect_video_path(self, path: Path):
        from app.server.services.video import detect_video
        return detect_video(self, path)
