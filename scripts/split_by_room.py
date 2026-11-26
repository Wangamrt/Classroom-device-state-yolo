"""
Chia lại dataset theo PHÒNG để tránh rò rỉ dữ liệu (data leakage).

Ảnh cùng một phòng (cùng tiền tố tên file, ví dụ A5_P1_*) luôn nằm chung một tập.
Ảnh chụp liên tiếp ngày 30/09 (ResizedImage_2026-09-30_*) được coi là một nhóm riêng
và luôn được đặt vào tập train.

Script tìm cách gán phòng vào train/val/test sao cho:
  - tỉ lệ số ảnh gần 70/15/15
  - mọi class đều có mặt trong val và test (càng nhiều càng tốt)
  - phân bố class trong mỗi tập gần với phân bố chung

Cách dùng:
    python scripts/split_by_room.py --src data/raw_v4 --dst data/dataset_split
"""
import argparse
import random
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import yaml

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS = ["train", "valid", "test"]
TARGET = {"train": 0.70, "valid": 0.15, "test": 0.15}


def group_of(stem: str) -> str:
    """Tên nhóm (phòng) từ tên file. Roboflow thêm hậu tố '_jpg.rf.xxx' nên chỉ lấy phần đầu."""
    m = re.match(r"(A\d+_[A-Za-z0-9]+?)_\d+", stem)
    if m:
        return m.group(1)
    if stem.startswith("ResizedImage_2026-09-30"):
        return "SESSION_0930"
    return "OTHER_" + stem.split("_")[0]


def collect(src: Path, nc: int):
    items = []  # (img_path, label_path, group, Counter)
    for split in SPLITS:
        img_dir = src / split / "images"
        if not img_dir.exists():
            continue
        for img in sorted(img_dir.iterdir()):
            if img.suffix.lower() not in IMG_EXT:
                continue
            lbl = src / split / "labels" / (img.stem + ".txt")
            cnt = Counter()
            if lbl.exists():
                for line in lbl.read_text().splitlines():
                    if line.strip():
                        cnt[int(line.split()[0])] += 1
            items.append((img, lbl, group_of(img.stem), cnt))
    return items


def score(assign, groups, total_imgs, total_cls, nc):
    imgs = Counter()
    cls = {s: Counter() for s in SPLITS}
    for g, s in assign.items():
        imgs[s] += groups[g]["n"]
        cls[s].update(groups[g]["cls"])
    cost = 0.0
    for s in SPLITS:
        cost += 10 * abs(imgs[s] / total_imgs - TARGET[s])
    for s in ("valid", "test"):
        for c in range(nc):
            if total_cls[c] == 0:
                continue
            if cls[s][c] == 0:
                cost += 5  # thiếu hẳn một class -> phạt nặng
            cost += abs(cls[s][c] / total_cls[c] - TARGET[s])
    return cost


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="thư mục dataset Roboflow (có data.yaml)")
    ap.add_argument("--dst", required=True, help="thư mục đầu ra")
    ap.add_argument("--iters", type=int, default=50000)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    cfg = yaml.safe_load((src / "data.yaml").read_text())
    names, nc = cfg["names"], cfg["nc"]

    items = collect(src, nc)
    groups = defaultdict(lambda: {"n": 0, "cls": Counter()})
    for _, _, g, cnt in items:
        groups[g]["n"] += 1
        groups[g]["cls"].update(cnt)
    total_imgs = len(items)
    total_cls = Counter()
    for g in groups.values():
        total_cls.update(g["cls"])

    fixed = {g: "train" for g in groups if g.startswith("SESSION_")}
    free = sorted(g for g in groups if g not in fixed)

    rng = random.Random(args.seed)
    best, best_cost = None, float("inf")
    for _ in range(args.iters):
        assign = dict(fixed)
        for g in free:
            r = rng.random()
            assign[g] = "train" if r < 0.70 else ("valid" if r < 0.85 else "test")
        c = score(assign, groups, total_imgs, total_cls, nc)
        if c < best_cost:
            best, best_cost = assign, c

    # Ghi dữ liệu
    if dst.exists():
        shutil.rmtree(dst)
    for s in SPLITS:
        (dst / s / "images").mkdir(parents=True)
        (dst / s / "labels").mkdir(parents=True)
    for img, lbl, g, _ in items:
        s = best[g]
        shutil.copy2(img, dst / s / "images" / img.name)
        if lbl.exists():
            shutil.copy2(lbl, dst / s / "labels" / lbl.name)

    new_cfg = {
        "path": str(dst.resolve()),
        "train": "train/images",
        "val": "valid/images",
        "test": "test/images",
        "nc": nc,
        "names": names,
    }
    (dst / "data.yaml").write_text(yaml.dump(new_cfg, sort_keys=False, allow_unicode=True))

    # Báo cáo
    lines = ["split,groups,images," + ",".join(names)]
    print(f"\n{'split':6s} {'#img':>5s}  " + " ".join(f"{n[:10]:>10s}" for n in names))
    for s in SPLITS:
        gs = sorted(g for g in best if best[g] == s)
        n = sum(groups[g]["n"] for g in gs)
        cc = Counter()
        for g in gs:
            cc.update(groups[g]["cls"])
        print(f"{s:6s} {n:5d}  " + " ".join(f"{cc[c]:10d}" for c in range(nc)))
        print(f"       phòng: {', '.join(gs)}")
        lines.append(f"{s},{' '.join(gs)},{n}," + ",".join(str(cc[c]) for c in range(nc)))
    (dst / "split_report.csv").write_text("\n".join(lines), encoding="utf-8")
    print(f"\nĐã ghi dataset vào {dst.resolve()}  (cost={best_cost:.3f})")


if __name__ == "__main__":
    main()
