"""Đánh giá thử nghiệm nhận biết quạt quay trên video tự quay.

Đặt video vào data/fan_videos/on/ (quạt đang quay) và data/fan_videos/off/ (quạt tắt), mỗi video vài giây,
quay chậm qua quạt. Chạy:  .venv\Scripts\python scripts\eval_fan_motion.py
In trung vị motion_ratio của từng quạt và ngưỡng tách tốt nhất; ghi outputs/fan_motion_eval.csv.
Chỉ bật FAN_MOTION=true trong .env khi hai nhóm tách được rõ.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.server.config import get_settings  # noqa: E402
from app.server.services.detect import Detector  # noqa: E402

if __name__ == "__main__":
    s = get_settings()
    det = Detector(s.weights, s.imgsz, s.conf)
    det.fan_motion_threshold = float("inf")  # tính tỉ số nhưng không ghi đè kết quả
    rows = []
    for label in ("on", "off"):
        for v in sorted((ROOT / "data" / "fan_videos" / label).glob("*")):
            r = det.detect_video_path(v)
            for tid, ratio in r.fan_ratios.items():
                rows.append({"video": v.name, "label": label, "track": tid, "ratio": round(ratio, 3)})
                print(f"{label:3} {v.name:30} track {tid:3}  ratio {ratio:.2f}")
    if not rows:
        print("Không có video trong data/fan_videos/{on,off}/")
        raise SystemExit(1)
    out = ROOT / "outputs" / "fan_motion_eval.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    best = max(sorted({r["ratio"] for r in rows}),
               key=lambda t: sum((r["ratio"] > t) == (r["label"] == "on") for r in rows))
    acc = sum((r["ratio"] > best) == (r["label"] == "on") for r in rows) / len(rows)
    print(f"\nNgưỡng tốt nhất ≈ {best:.2f}, đúng {acc:.0%} trên {len(rows)} quạt. Đã ghi {out}")
