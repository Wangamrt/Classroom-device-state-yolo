"""THỬ NGHIỆM: nhận biết quạt đang quay từ chuyển động giữa các khung video.

Ý tưởng: trong ảnh tĩnh quạt quay và quạt tắt gần như giống nhau (lỗi lớn nhất của mô hình), nhưng giữa hai khung
liên tiếp, vùng cánh quạt đang quay thay đổi nhiều hơn hẳn vùng xung quanh. So độ chênh lệch bên trong box với một
vùng viền quanh box để trừ chuyển động chung của cả khung (tay cầm máy rung, lia máy).
"""
from statistics import median

import numpy as np


def motion_ratio(prev_gray: np.ndarray, cur_gray: np.ndarray, xyxy, ring: float = 0.25) -> float:
    h, w = cur_gray.shape[:2]
    x1, y1, x2, y2 = (int(round(v)) for v in xyxy)
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    dx, dy = int((x2 - x1) * ring), int((y2 - y1) * ring)
    ox1, oy1, ox2, oy2 = max(0, x1 - dx), max(0, y1 - dy), min(w, x2 + dx), min(h, y2 + dy)
    diff = np.abs(cur_gray.astype(np.int16) - prev_gray.astype(np.int16)).astype(np.float32)
    inner = diff[y1:y2, x1:x2]
    outer = diff[oy1:oy2, ox1:ox2]
    ring_sum, ring_n = outer.sum() - inner.sum(), outer.size - inner.size
    ring_mean = ring_sum / ring_n if ring_n > 0 else 0.0
    return float(inner.mean() / (ring_mean + 1.0))


def apply_fan_motion(obs: list[tuple[int, int, str]], ratios: dict[int, list[float]],
                     threshold: float) -> list[tuple[int, int, str]]:
    """Đổi mọi phiếu của track quạt có trung vị motion_ratio > threshold thành 'fan_on'."""
    spinning = {t for t, rs in ratios.items() if rs and median(rs) > threshold}
    return [(f, t, "fan_on" if t in spinning and c.startswith("fan_") else c) for f, t, c in obs]
