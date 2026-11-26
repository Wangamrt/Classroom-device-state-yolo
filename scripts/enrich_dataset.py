"""Làm giàu tập TRAIN (valid/test giữ nguyên) để giảm nhầm aircon_on -> aircon_off.

Phân tích models/best.pt: 15/22 điều hòa đang bật ở valid+test bị nhận là tắt. Tập train gần như chỉ có
máy Casper treo tường ở trạng thái tắt, nên mô hình học "Casper = tắt" thay vì nhìn cánh gió mở / đèn số.

Hai cách làm giàu, chỉ dùng ảnh train (không lấy gì từ valid/test):
  1. aug_*  : mỗi ảnh có thiết bị đang bật (aircon_on, board_on, fan_on) sinh thêm K bản biến đổi
              (cắt-phóng nhẹ, lật ngang, độ sáng/tương phản/gamma, mờ nhẹ, nén JPEG). Không đổi màu sắc (hue).
  2. swap_* : hoán đổi đối tượng điều hòa. Ảnh có aircon_off -> dán crop aircon_on (lấy từ ảnh train khác)
              đè lên vị trí đó và đổi nhãn; ảnh có aircon_on -> dán crop aircon_off. Mô hình buộc phải
              nhìn chính cái máy chứ không dựa vào bối cảnh phòng / hãng máy.

Chạy:  .venv\\Scripts\\python scripts\\enrich_dataset.py [aug|swap|full ...]   (mặc định cả 3 biến thể)
Kết quả: data/dataset_enriched_<biến thể>/ (train mới + data.yaml trỏ valid/test về data/dataset_split),
         outputs/figures/enrich_preview_<biến thể>.jpg, outputs/enrich_summary_<biến thể>.csv
Biến thể: aug = chỉ (1), swap = chỉ (2), full = (1) + (2). Train/đánh giá: scripts/run_enriched.py
"""
import shutil
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "dataset_split"
DST = ROOT / "data" / "dataset_enriched"
NAMES = yaml.safe_load(open(SRC / "data.yaml", encoding="utf-8"))["names"]
AC_OFF, AC_ON = NAMES.index("aircon_off"), NAMES.index("aircon_on")
ON_CLASSES = {NAMES.index(n) for n in ("aircon_on", "board_on", "fan_on")}
K_AUG = 2          # số bản biến đổi cho mỗi ảnh có thiết bị đang bật
SEED = 0
MAX_AR_GAP = 0.3   # |log(tỉ lệ khung crop / tỉ lệ khung box)| tối đa khi hoán đổi (~ lệch 35%)
VARIANTS = {"aug": (True, False), "swap": (False, True), "full": (True, True)}   # (nhân bản biến đổi, hoán đổi)


def load_split(split):
    items = []
    for p in sorted((SRC / split / "images").glob("*.jpg")):
        im = cv2.imread(str(p))
        H, W = im.shape[:2]
        boxes = []
        for line in (SRC / split / "labels" / f"{p.stem}.txt").read_text().splitlines():
            q = line.split()
            if q:
                c, cx, cy, w, h = int(q[0]), *map(float, q[1:5])
                boxes.append([c, (cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H])
        items.append((p, im, np.array(boxes, dtype=float).reshape(-1, 5)))
    return items


def save(name, im, boxes):
    H, W = im.shape[:2]
    cv2.imwrite(str(DST / "train" / "images" / f"{name}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
    lines = []
    for c, x1, y1, x2, y2 in boxes:
        lines.append(f"{int(c)} {(x1 + x2) / 2 / W:.6f} {(y1 + y2) / 2 / H:.6f} {(x2 - x1) / W:.6f} {(y2 - y1) / H:.6f}")
    (DST / "train" / "labels" / f"{name}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))


def photometric(im, rng):
    out = im.astype(np.float32)
    out = out * rng.uniform(0.8, 1.2) + rng.uniform(-25, 25)            # tương phản, độ sáng
    out = 255 * (np.clip(out, 0, 255) / 255) ** rng.uniform(0.8, 1.25)   # gamma
    out = np.clip(out, 0, 255).astype(np.uint8)
    if rng.random() < 0.3:
        out = cv2.GaussianBlur(out, (5, 5), 0)
    q = int(rng.integers(60, 96))                                       # nén JPEG như ảnh điện thoại gửi qua mạng
    return cv2.imdecode(cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR)


def geometric(im, boxes, rng):
    """Cắt ngẫu nhiên 80–100% ảnh rồi phóng về kích thước cũ; bỏ box còn thấy < 60%. Lật ngang 50%."""
    H, W = im.shape[:2]
    s = rng.uniform(0.8, 1.0)
    cw, ch = int(W * s), int(H * s)
    x0, y0 = int(rng.integers(0, W - cw + 1)), int(rng.integers(0, H - ch + 1))
    out = cv2.resize(im[y0:y0 + ch, x0:x0 + cw], (W, H))
    nb = []
    for c, x1, y1, x2, y2 in boxes:
        a = (x2 - x1) * (y2 - y1)
        cx1, cy1, cx2, cy2 = max(x1, x0), max(y1, y0), min(x2, x0 + cw), min(y2, y0 + ch)
        if cx2 <= cx1 or cy2 <= cy1 or (cx2 - cx1) * (cy2 - cy1) < 0.6 * a:
            continue
        nb.append([c, (cx1 - x0) / s, (cy1 - y0) / s, (cx2 - x0) / s, (cy2 - y0) / s])
    nb = np.array(nb, dtype=float).reshape(-1, 5)
    if rng.random() < 0.5:
        out = out[:, ::-1].copy()
        nb[:, [1, 3]] = W - nb[:, [3, 1]]
    return out, nb


def crop_pool(items, cls):
    pool = []
    for p, im, boxes in items:
        for c, x1, y1, x2, y2 in boxes:
            if int(c) == cls:
                crop = im[int(y1):int(y2), int(x1):int(x2)]
                if crop.shape[0] >= 8 and crop.shape[1] >= 8:
                    pool.append((p.stem, crop))
    return pool


def paste(im, box, crop, rng):
    """Dán crop vào box: chọn đúng kích thước box, khớp độ sáng trung bình với vùng cũ, viền mềm."""
    x1, y1, x2, y2 = map(int, box)
    w, h = x2 - x1, y2 - y1
    region = im[y1:y2, x1:x2].astype(np.float32)
    c = cv2.resize(crop, (w, h)).astype(np.float32)
    c *= (region.mean() + 1) / (c.mean() + 1) * rng.uniform(0.92, 1.08)
    m = np.zeros((h, w), np.float32)
    b = max(1, min(w, h) // 12)
    m[b:h - b, b:w - b] = 1
    m = cv2.GaussianBlur(m, (0, 0), b / 2 + 0.5)[..., None]
    im[y1:y2, x1:x2] = np.clip(c * m + region * (1 - m), 0, 255).astype(np.uint8)


def swap(items, src_cls, dst_cls, pool, rng, prefix):
    made = []
    for p, im, boxes in items:
        idx = [i for i, b in enumerate(boxes) if int(b[0]) == src_cls]
        if not idx:
            continue
        out, nb = im.copy(), boxes.copy()
        chosen = [i for i in idx if rng.random() < 0.7] or [idx[int(rng.integers(len(idx)))]]
        for i in chosen:
            _, x1, y1, x2, y2 = nb[i]
            ar = (x2 - x1) / max(1.0, y2 - y1)
            # lấy crop có tỉ lệ khung gần nhất trong 8 crop ngẫu nhiên (không lấy từ chính ảnh này) để ít méo
            cands = [pool[j] for j in rng.choice(len(pool), size=min(8, len(pool)), replace=False) if pool[j][0] != p.stem]
            gap = lambda t: abs(np.log((t[1].shape[1] / t[1].shape[0]) / ar))
            stem, crop = min(cands, key=gap)
            if gap((stem, crop)) > MAX_AR_GAP:   # khác dáng quá (vd. máy âm trần vào chỗ máy treo tường): bỏ qua
                continue
            paste(out, nb[i, 1:], crop, rng)
            nb[i, 0] = dst_cls
        if (nb[:, 0] == boxes[:, 0]).all():
            continue
        name = f"{prefix}_{p.stem}"
        save(name, photometric(out, rng), nb)
        made.append(name)
    return made


def preview(names, path, n=8):
    tiles = []
    colors = {AC_OFF: (255, 128, 0), AC_ON: (0, 0, 255)}
    for name in names[:n]:
        im = cv2.imread(str(DST / "train" / "images" / f"{name}.jpg"))
        H, W = im.shape[:2]
        for line in (DST / "train" / "labels" / f"{name}.txt").read_text().splitlines():
            c, cx, cy, w, h = line.split()
            c = int(c)
            if c in colors:
                cx, cy, w, h = float(cx) * W, float(cy) * H, float(w) * W, float(h) * H
                cv2.rectangle(im, (int(cx - w / 2), int(cy - h / 2)), (int(cx + w / 2), int(cy + h / 2)), colors[c], 6)
                cv2.putText(im, NAMES[c], (int(cx - w / 2), int(cy - h / 2) - 8), cv2.FONT_HERSHEY_SIMPLEX, 1.6, colors[c], 4)
        tiles.append(cv2.resize(im, (480, int(480 * H / W))))
    h = min(t.shape[0] for t in tiles)
    tiles = [t[:h] for t in tiles]
    rows = [np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles) - len(tiles) % 4, 4)]
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), np.vstack(rows))


def count(dir_labels):
    cnt = {n: 0 for n in NAMES}
    files = list(dir_labels.glob("*.txt"))
    for f in files:
        for line in f.read_text().splitlines():
            if line.strip():
                cnt[NAMES[int(line.split()[0])]] += 1
    return len(files), cnt


def main(variant):
    global DST
    do_aug, do_swap = VARIANTS[variant]
    DST = ROOT / "data" / f"dataset_enriched_{variant}"
    rng = np.random.default_rng(SEED)
    if DST.exists():
        shutil.rmtree(DST)
    (DST / "train" / "images").mkdir(parents=True)
    (DST / "train" / "labels").mkdir(parents=True)
    train = load_split("train")

    for p, im, boxes in train:                      # giữ nguyên toàn bộ ảnh gốc
        shutil.copy2(p, DST / "train" / "images" / p.name)
        shutil.copy2(SRC / "train" / "labels" / f"{p.stem}.txt", DST / "train" / "labels" / f"{p.stem}.txt")

    aug_names, swap_on, swap_off = [], [], []
    for p, im, boxes in (train if do_aug else []):
        if not any(int(c) in ON_CLASSES for c in boxes[:, 0]):
            continue
        for k in range(K_AUG):
            out, nb = geometric(im, boxes, rng)
            name = f"aug{k}_{p.stem}"
            save(name, photometric(out, rng), nb)
            aug_names.append(name)

    if do_swap:
        on_pool, off_pool = crop_pool(train, AC_ON), crop_pool(train, AC_OFF)
        swap_on = swap(train, AC_OFF, AC_ON, on_pool, rng, "swapon")
        swap_off = swap(train, AC_ON, AC_OFF, off_pool, rng, "swapoff")

    yaml.safe_dump({"path": str(DST).replace("\\", "/"), "train": "train/images",
                    "val": str(SRC / "valid" / "images").replace("\\", "/"),
                    "test": str(SRC / "test" / "images").replace("\\", "/"),
                    "nc": len(NAMES), "names": NAMES}, open(DST / "data.yaml", "w", encoding="utf-8"),
                   allow_unicode=True, sort_keys=False)

    n0, c0 = count(SRC / "train" / "labels")
    n1, c1 = count(DST / "train" / "labels")
    df = pd.DataFrame({"Gốc": {"Số ảnh": n0, **c0}, "Sau làm giàu": {"Số ảnh": n1, **c1}})
    df["Tăng"] = df["Sau làm giàu"] - df["Gốc"]
    (ROOT / "outputs").mkdir(exist_ok=True)
    df.to_csv(ROOT / "outputs" / f"enrich_summary_{variant}.csv", encoding="utf-8-sig")
    print(f"== {variant}\n{df.to_string()}")
    print(f"aug: {len(aug_names)} ảnh, swapon: {len(swap_on)}, swapoff: {len(swap_off)}")
    if swap_on or swap_off:
        preview(swap_on[:4] + swap_off[:4], ROOT / "outputs" / "figures" / f"enrich_preview_{variant}.jpg")


if __name__ == "__main__":
    import sys
    for v in (sys.argv[1:] or list(VARIANTS)):
        main(v)

