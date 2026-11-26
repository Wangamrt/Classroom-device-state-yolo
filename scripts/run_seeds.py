"""Lặp lại 5 cấu hình E1–E5 với seed 1 và 2 (seed 0 là các run trong outputs/runs/),
đánh giá cả 3 seed trên tập test và ghi bảng trung bình ± độ lệch chuẩn.

Chạy:  .venv\\Scripts\\python scripts\\run_seeds.py
Kết quả: outputs/runs_seeds/<cấu hình>_s<seed>/, outputs/seeds_raw.csv, seeds_summary.csv, seeds_per_class_map50.csv
Lần train nào đã có seed_meta.json sẽ được bỏ qua.
"""
import json
import os
import time
from pathlib import Path

import pandas as pd
import torch
import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent   # thư mục gốc repo
OUT = ROOT / "outputs"
RUNS0 = OUT / "runs"                 # seed 0 (notebook thực nghiệm)
RUNS = OUT / "runs_seeds"            # seed 1, 2
DATA_YAML = str(ROOT / "data" / "dataset_split" / "data.yaml")
NAMES = yaml.safe_load(open(DATA_YAML))["names"]
SEEDS = [0, 1, 2]

# trọng số pretrained (yolo26n.pt, ...) được tìm/tải vào models/pretrained/
PRETRAINED = ROOT / "models" / "pretrained"
PRETRAINED.mkdir(parents=True, exist_ok=True)
os.chdir(PRETRAINED)

# Giống hệt cell huấn luyện của BTL_thuc_nghiem_local.ipynb, chỉ khác seed
COMMON = dict(data=DATA_YAML, epochs=100, patience=30, deterministic=True, project=str(RUNS),
              exist_ok=True, plots=True, workers=2)
AUG = dict(fliplr=0.5, degrees=5, scale=0.5, translate=0.1, hsv_h=0.015, hsv_s=0.7, hsv_v=0.4, mosaic=1.0, mixup=0.1)
NO_AUG = dict(fliplr=0.0, degrees=0, scale=0.0, translate=0.0, hsv_h=0, hsv_s=0, hsv_v=0, mosaic=0.0, mixup=0.0,
              erasing=0.0, auto_augment=None)
EXPS = {
    "E1_yolo26n_640": dict(model="yolo26n.pt", imgsz=640, batch=16, **AUG),
    "E2_yolo26n_960": dict(model="yolo26n.pt", imgsz=960, batch=8, **AUG),
    "E3_yolo26s_960": dict(model="yolo26s.pt", imgsz=960, batch=8, **AUG),
    "E4_yolo11n_960": dict(model="yolo11n.pt", imgsz=960, batch=8, **AUG),
    "E5_yolo26n_960_noaug": dict(model="yolo26n.pt", imgsz=960, batch=8, **NO_AUG),
}


def run_dir(name, s):
    return RUNS0 / name if s == 0 else RUNS / f"{name}_s{s}"


def train_all():
    for s in SEEDS[1:]:
        for name, cfg in EXPS.items():
            d = run_dir(name, s)
            if (d / "weights" / "best.pt").exists() and (d / "seed_meta.json").exists():
                print(f"== {d.name}: đã có, bỏ qua", flush=True)
                continue
            print(f"\n================ {d.name} ================", flush=True)
            cfg = dict(cfg)
            t0 = time.time()
            try:
                YOLO(cfg.pop("model")).train(name=d.name, seed=s, **COMMON, **cfg)
            except Exception as e:  # ghi lỗi rồi chạy tiếp cấu hình khác
                print("LỖI khi train", d.name, ":", e, flush=True)
                torch.cuda.empty_cache()
                continue
            df = pd.read_csv(d / "results.csv")
            df.columns = df.columns.str.strip()
            json.dump({"train_time_min": (time.time() - t0) / 60, "epochs_run": int(df["epoch"].max()),
                       "best_epoch": int(df.loc[df["metrics/mAP50-95(B)"].idxmax(), "epoch"])},
                      open(d / "seed_meta.json", "w"))
            torch.cuda.empty_cache()


def evaluate_all():
    rows, cls_rows = [], []
    for name, cfg in EXPS.items():
        for s in SEEDS:
            d = run_dir(name, s)
            w = d / "weights" / "best.pt"
            if not w.exists() or (s > 0 and not (d / "seed_meta.json").exists()):
                print("Thiếu hoặc train lỗi:", d.name, flush=True)
                continue
            r = YOLO(str(w)).val(data=DATA_YAML, split="test", imgsz=cfg["imgsz"], batch=1, plots=False,
                                 project=str(OUT / "test_eval_seeds"), name=f"{name}_s{s}", exist_ok=True,
                                 verbose=False)
            df = pd.read_csv(d / "results.csv")
            df.columns = df.columns.str.strip()
            rows.append({"Cấu hình": name, "seed": s, "Precision": r.box.mp, "Recall": r.box.mr,
                         "mAP@0.5": r.box.map50, "mAP@0.5:0.95": r.box.map,
                         "Epoch chạy": int(df["epoch"].max()),
                         "Best epoch": int(df.loc[df["metrics/mAP50-95(B)"].idxmax(), "epoch"])})
            ap50 = dict(zip(r.box.ap_class_index, r.box.ap50))
            cls_rows.append({"Cấu hình": name, "seed": s, **{NAMES[c]: ap50.get(c, float("nan")) for c in range(len(NAMES))}})
    raw, cls = pd.DataFrame(rows), pd.DataFrame(cls_rows)
    raw.to_csv(OUT / "seeds_raw.csv", index=False)
    cls.to_csv(OUT / "seeds_per_class_raw.csv", index=False)
    g = raw.drop(columns="seed").groupby("Cấu hình", sort=False)
    summ = g.mean().add_suffix(" mean").join(g.std().add_suffix(" std"))
    summ["số seed"] = g.size()
    summ.round(4).to_csv(OUT / "seeds_summary.csv")
    cls.drop(columns="seed").groupby("Cấu hình", sort=False).mean().round(3).to_csv(OUT / "seeds_per_class_map50.csv")
    print(summ.round(3).to_string(), flush=True)


if __name__ == "__main__":
    train_all()
    evaluate_all()
