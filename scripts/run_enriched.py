"""Thí nghiệm làm giàu dữ liệu (cần chạy scripts/enrich_dataset.py trước).

Phần 1 - ablation trên E3_yolo26s_960 (mô hình dùng cho app): D1 = aug, D2 = swap, D3 = full.
Phần 2 - độ tổng quát: D3 = full trên cả 5 cấu hình E1-E5.
Mỗi lần train 3 seed (0, 1, 2), siêu tham số giống hệt scripts/run_seeds.py; chỉ khác tập train.
D0 (dữ liệu gốc) lấy lại từ outputs/runs (seed 0) và outputs/runs_seeds (seed 1, 2), chỉ đánh giá lại.

Đánh giá trên test (như cũ) + ma trận nhầm điều hòa bật/tắt trên valid+test (conf 0.25, IoU 0.5).

Chạy:  .venv\\Scripts\\python scripts\\run_enriched.py            (train phần còn thiếu rồi đánh giá)
       .venv\\Scripts\\python scripts\\run_enriched.py --eval     (chỉ đánh giá)
Kết quả: outputs/runs_enriched/<biến thể>/<cấu hình>_s<seed>/,
         outputs/enriched_raw.csv, enriched_summary.csv, enriched_per_class_map50.csv, enriched_aircon.csv,
         enriched_aircon_raw.csv (ma trận nhầm điều hòa theo từng seed)
"""
import json
import sys
import time
from pathlib import Path

import cv2
import pandas as pd
import torch
from ultralytics import YOLO

import run_seeds as base   # dùng lại EXPS, COMMON, run_dir (import sẽ chdir vào models/pretrained)

ROOT, OUT = base.ROOT, base.OUT
NAMES = base.NAMES
RUNS = OUT / "runs_enriched"
SEEDS = [0, 1, 2]
SPLIT = ROOT / "data" / "dataset_split"
AC_OFF, AC_ON = NAMES.index("aircon_off"), NAMES.index("aircon_on")
JOBS = ([("E3_yolo26s_960", v) for v in ("aug", "swap", "full")]
        + [(n, "full") for n in base.EXPS if n != "E3_yolo26s_960"])
VARIANT_LABEL = {"orig": "D0 gốc", "aug": "D1 nhân bản biến đổi", "swap": "D2 hoán đổi điều hòa", "full": "D3 kết hợp"}


def data_yaml(variant):
    return str(ROOT / "data" / f"dataset_enriched_{variant}" / "data.yaml")


def run_dir(name, variant, s):
    return base.run_dir(name, s) if variant == "orig" else RUNS / variant / f"{name}_s{s}"


def train_all():
    for name, variant in JOBS:
        if not Path(data_yaml(variant)).exists():
            sys.exit(f"Thiếu {data_yaml(variant)} - chạy scripts/enrich_dataset.py trước")
        for s in SEEDS:
            d = run_dir(name, variant, s)
            if (d / "seed_meta.json").exists():
                print(f"== {variant}/{d.name}: đã có, bỏ qua", flush=True)
                continue
            print(f"\n================ {variant}/{d.name} ================", flush=True)
            cfg = dict(base.EXPS[name])
            common = dict(base.COMMON, data=data_yaml(variant), project=str(RUNS / variant))
            t0 = time.time()
            model = YOLO(cfg.pop("model"))
            try:
                model.train(name=d.name, seed=s, **common, **cfg)
            except Exception as e:
                print("LỖI khi train", d.name, ":", e, flush=True)
                torch.cuda.empty_cache()
                continue
            # Ultralytics tự giảm batch khi thiếu bộ nhớ GPU -> lần train đó không còn so sánh được với D0
            used_batch = int(model.trainer.batch_size)
            if used_batch != cfg["batch"]:
                print(f"LỖI {variant}/{d.name}: batch bị tự giảm {cfg['batch']} -> {used_batch}, sẽ train lại", flush=True)
                torch.cuda.empty_cache()
                continue
            df = pd.read_csv(d / "results.csv")
            df.columns = df.columns.str.strip()
            json.dump({"train_time_min": (time.time() - t0) / 60, "epochs_run": int(df["epoch"].max()),
                       "best_epoch": int(df.loc[df["metrics/mAP50-95(B)"].idxmax(), "epoch"]),
                       "batch": used_batch},
                      open(d / "seed_meta.json", "w"))
            torch.cuda.empty_cache()


def _iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)


def _aircon_gt():
    out = []
    for split in ("valid", "test"):
        for p in sorted((SPLIT / split / "images").glob("*.jpg")):
            H, W = cv2.imread(str(p)).shape[:2]
            g = []
            for line in (SPLIT / split / "labels" / f"{p.stem}.txt").read_text().splitlines():
                q = line.split()
                if q and int(q[0]) in (AC_OFF, AC_ON):
                    cx, cy, w, h = map(float, q[1:5])
                    g.append((int(q[0]), [(cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H]))
            if g:
                out.append((p, g))
    return out


def aircon_confusion(model, imgsz, gt):
    """Hàng = nhãn thật (on/off), cột = dự đoán khớp IoU>=0.5 (on/off/miss)."""
    m = {f"{a}->{b}": 0 for a in ("on", "off") for b in ("on", "off", "miss")}
    for p, g in gt:
        r = model.predict(str(p), imgsz=imgsz, conf=0.25, verbose=False)[0]
        preds = [(int(c), b.tolist()) for c, b in zip(r.boxes.cls, r.boxes.xyxy) if int(c) in (AC_OFF, AC_ON)]
        for c, box in g:
            best = max(preds, key=lambda t: _iou(box, t[1]), default=None)
            got = "miss" if best is None or _iou(box, best[1]) < 0.5 else ("on" if best[0] == AC_ON else "off")
            m[f"{'on' if c == AC_ON else 'off'}->{got}"] += 1
    m["recall_on"] = m["on->on"] / max(1, m["on->on"] + m["on->off"] + m["on->miss"])
    m["recall_off"] = m["off->off"] / max(1, m["off->on"] + m["off->off"] + m["off->miss"])
    return m


def evaluate_all():
    gt = _aircon_gt()
    rows, cls_rows, ac_rows = [], [], []
    pairs = sorted({(n, "orig") for n, _ in JOBS} | set(JOBS), key=lambda t: (t[0], list(VARIANT_LABEL).index(t[1])))
    for name, variant in pairs:
        imgsz = base.EXPS[name]["imgsz"]
        for s in SEEDS:
            d = run_dir(name, variant, s)
            w = d / "weights" / "best.pt"
            if not w.exists() or (variant != "orig" and not (d / "seed_meta.json").exists()):
                print("Thiếu hoặc train lỗi:", variant, d.name, flush=True)
                continue
            model = YOLO(str(w))
            r = model.val(data=base.DATA_YAML, split="test", imgsz=imgsz, batch=1, plots=False,
                          project=str(OUT / "test_eval_enriched"), name=f"{variant}_{name}_s{s}", exist_ok=True,
                          verbose=False)
            key = {"Cấu hình": name, "Dữ liệu": VARIANT_LABEL[variant], "seed": s}
            rows.append({**key, "Precision": r.box.mp, "Recall": r.box.mr, "mAP@0.5": r.box.map50, "mAP@0.5:0.95": r.box.map})
            ap50 = dict(zip(r.box.ap_class_index, r.box.ap50))
            cls_rows.append({**key, **{NAMES[c]: ap50.get(c, float("nan")) for c in range(len(NAMES))}})
            ac_rows.append({**key, **aircon_confusion(model, imgsz, gt)})
            print(f"{variant:5s} {name}_s{s}: mAP50={r.box.map50:.3f} recall_on={ac_rows[-1]['recall_on']:.2f}", flush=True)
            del model
            torch.cuda.empty_cache()

    raw, cls, ac = pd.DataFrame(rows), pd.DataFrame(cls_rows), pd.DataFrame(ac_rows)
    raw.to_csv(OUT / "enriched_raw.csv", index=False, encoding="utf-8-sig")
    ac.to_csv(OUT / "enriched_aircon_raw.csv", index=False, encoding="utf-8-sig")   # theo từng seed
    keys = ["Cấu hình", "Dữ liệu"]
    g = raw.drop(columns="seed").groupby(keys, sort=False)
    summ = g.mean().add_suffix(" mean").join(g.std().add_suffix(" std"))
    acg = ac.drop(columns="seed").groupby(keys, sort=False)
    summ = summ.join(acg[["recall_on", "recall_off"]].mean().add_suffix(" mean"))
    summ = summ.join(acg[["recall_on"]].std().add_suffix(" std"))
    summ["số seed"] = g.size()
    summ.round(4).to_csv(OUT / "enriched_summary.csv", encoding="utf-8-sig")
    cls.drop(columns="seed").groupby(keys, sort=False).mean().round(3).to_csv(
        OUT / "enriched_per_class_map50.csv", encoding="utf-8-sig")
    ac.drop(columns="seed").groupby(keys, sort=False).sum(numeric_only=True).drop(
        columns=["recall_on", "recall_off"]).to_csv(OUT / "enriched_aircon.csv", encoding="utf-8-sig")
    pd.set_option("display.width", 200)
    print(summ[["mAP@0.5 mean", "mAP@0.5 std", "mAP@0.5:0.95 mean", "recall_on mean", "recall_on std",
                "recall_off mean", "số seed"]].round(3).to_string(), flush=True)


if __name__ == "__main__":
    if "--eval" not in sys.argv:
        for attempt in range(2):   # lượt 2 train lại các lần bị lỗi (hết bộ nhớ, bị giảm batch)
            train_all()
    evaluate_all()
