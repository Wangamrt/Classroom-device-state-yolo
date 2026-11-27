"""Thu nhỏ ảnh đã vẽ khung trước khi lưu vào DB (giữ DB nhỏ, trang web tải nhanh)."""
import cv2
import numpy as np


def shrink_jpeg(jpeg: bytes, max_side: int, quality: int = 82) -> tuple[bytes, int, int]:
    img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Không đọc được ảnh JPEG")
    h, w = img.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    if scale < 1.0:
        img = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
        h, w = img.shape[:2]
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("Không mã hóa được ảnh JPEG")
    return buf.tobytes(), w, h
