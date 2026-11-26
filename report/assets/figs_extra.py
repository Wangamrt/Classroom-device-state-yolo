"""Hình bổ sung cho báo cáo: sơ đồ hệ thống cảnh báo, kết quả làm giàu dữ liệu, ví dụ ảnh hoán đổi.
Chạy từ thư mục gốc repo:  .venv\\Scripts\\python report\\assets\\figs_extra.py
(cần outputs/enriched_*.csv từ scripts/run_enriched.py và data/dataset_enriched_full từ scripts/enrich_dataset.py)
"""
from pathlib import Path

import cv2
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
OUT, FIG, ASSET = ROOT / "outputs", ROOT / "outputs" / "figures", ROOT / "report" / "assets"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
GRAY, BLUE = "#b3b3b3", "#257de0"
BLUES = {"D0 gốc": GRAY, "D1 nhân bản biến đổi": "#84b9f3", "D2 hoán đổi điều hòa": "#519ced", "D3 kết hợp": "#1757ac"}
plt.rcParams.update({"font.size": 11, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False})


def system_diagram():
    fig, ax = plt.subplots(figsize=(14.6, 5.4))
    ax.set_xlim(0, 14.6); ax.set_ylim(0, 5.4); ax.axis("off")

    def box(x, y, w, h, title, body, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04", fc=fc, ec="#333", lw=1.2))
        ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", fontsize=12, weight="bold", color=TEXT)
        ax.text(x + w / 2, y + h - 0.72, body, ha="center", va="top", fontsize=10, color=TEXT, linespacing=1.35)

    def arrow(x1, y1, x2, y2, label="", dy=0.15):
        ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#333"))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + dy, label, ha="center", va="bottom", fontsize=9.5, color=TEXT2)

    box(0.2, 1.4, 2.9, 2.9, "App Android", "Kotlin, Jetpack Compose\nCameraX\n• chọn tòa, phòng\n• chụp ảnh / quay video\n  ≤ 15 giây\n• xem kết quả, kết luận",
        "#e8eef7")
    box(4.9, 0.3, 5.0, 4.8, "Server FastAPI (laptop có GPU)",
        "1. Nhận ảnh/video (POST /api/reports)\n2. Nhận diện bằng YOLO26s (models/best.pt)\n"
        "    ảnh: 1 lần suy luận\n    video: ~3 khung/giây + ByteTrack,\n    mỗi thiết bị đếm 1 lần, trạng thái theo đa số\n"
        "3. Tra lịch phòng tại thời điểm chụp\n4. Quy tắc cảnh báo:\n    thiết bị bật VÀ phòng không có ca học\n"
        "    (nới 15 phút), chống gửi lặp 30 phút\n5. Lưu báo cáo, ảnh đã vẽ khung\n6. Trang web /alerts, /rooms/<id>",
        "#fde9d9")
    box(11.4, 3.0, 3.0, 2.1, "PostgreSQL (Docker)", "tòa nhà, phòng, ca học\n(giả lập: 9 tòa, 261 phòng,\n66.888 ca học), giờ hành chính,\nbáo cáo, cảnh báo",
        "#e2f0d9")
    box(11.4, 0.3, 3.0, 2.1, "Telegram Bot API", "sendPhoto: ảnh đã vẽ khung\n+ phòng, thiết bị đang bật,\ncông suất, lý do, link\nchi tiết", "#e2f0d9")
    arrow(3.2, 3.25, 4.85, 3.25, "ảnh/video, mã phòng")
    arrow(4.85, 2.35, 3.2, 2.35, "kết quả JSON + ảnh", dy=-0.42)
    arrow(9.95, 4.05, 11.35, 4.05, "tra lịch, lưu")
    arrow(9.95, 1.35, 11.35, 1.35, "nếu cần cảnh báo")
    ax.text(4.02, 0.55, "Wi-Fi nội bộ hoặc\nCloudflare Tunnel", ha="center", fontsize=9.5, color=TEXT2, style="italic")
    plt.tight_layout()
    plt.savefig(ASSET / "system.png", dpi=170)
    plt.close()


def enriched_chart():
    s = pd.read_csv(OUT / "enriched_summary.csv", encoding="utf-8-sig")
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.6), gridspec_kw={"width_ratios": [1, 1.5]})

    # (a) ablation trên E3
    ax = axes[0]
    e3 = s[s["Cấu hình"] == "E3_yolo26s_960"].set_index("Dữ liệu").loc[list(BLUES)]
    metrics = [("mAP@0.5", "mAP@0.5"), ("recall_on", "Recall điều hòa bật")]
    x = np.arange(len(metrics)); w = 0.2
    for i, (lab, row) in enumerate(e3.iterrows()):
        vals = [row[f"{m} mean"] for m, _ in metrics]
        errs = [row[f"{m} std"] for m, _ in metrics]
        bars = ax.bar(x + (i - 1.5) * w, vals, w * 0.92, yerr=errs, color=BLUES[lab], label=lab,
                      error_kw=dict(ecolor=TEXT2, lw=1, capsize=3))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, 0.02, f"{v:.2f}".replace(".", ","), ha="center", va="bottom",
                    fontsize=8.5, color="white" if lab == "D3 kết hợp" else TEXT, rotation=90)
    ax.set_xticks(x, [t for _, t in metrics]); ax.set_ylim(0, 1); ax.set_ylabel("Giá trị (trung bình ± độ lệch chuẩn, 3 seed)")
    ax.set_title("(a) Ablation trên E3 YOLO26s 960", fontsize=12, color=TEXT, loc="left")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=2)

    # (b) D0 vs D3 trên 5 cấu hình
    ax = axes[1]
    cfgs = ["E1_yolo26n_640", "E2_yolo26n_960", "E3_yolo26s_960", "E4_yolo11n_960", "E5_yolo26n_960_noaug"]
    short = ["E1", "E2", "E3", "E4", "E5"]
    groups = [(m, t) for m, t in [("mAP@0.5", "mAP@0.5"), ("recall_on", "Recall điều hòa bật")]]
    xs = np.arange(len(cfgs)); w = 0.2
    for gi, (m, t) in enumerate(groups):
        for di, lab in enumerate(["D0 gốc", "D3 kết hợp"]):
            v = [s[(s["Cấu hình"] == c) & (s["Dữ liệu"] == lab)][f"{m} mean"].iloc[0] for c in cfgs]
            pos = xs + (gi * 2 + di - 1.5) * w
            hatch = None if gi == 0 else "//"
            ax.bar(pos, v, w * 0.92, color=BLUES[lab], hatch=hatch, edgecolor="white", lw=0,
                   label=f"{t}, {lab}")
    ax.set_xticks(xs, short); ax.set_ylim(0, 1)
    ax.set_title("(b) D0 so với D3 trên 5 cấu hình (trung bình 3 seed)", fontsize=12, color=TEXT, loc="left")
    ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=2)
    plt.tight_layout()
    plt.savefig(FIG / "enriched_comparison.png", dpi=170)
    plt.close()


def swap_examples(n=6):
    """Cặp trước/sau: vùng điều hòa gốc và sau khi hoán đổi (tập D3)."""
    src, dst = ROOT / "data" / "dataset_split" / "train", ROOT / "data" / "dataset_enriched_full" / "train"
    tiles = []
    for pref in ("swapon", "swapoff"):
        for lab in sorted((dst / "labels").glob(pref + "_*.txt")):
            if len([t for t in tiles if t[0] == pref]) >= n // 2:
                break
            stem = lab.stem[len(pref) + 1:]
            a, b = cv2.imread(str(src / "images" / f"{stem}.jpg")), cv2.imread(str(dst / "images" / f"{lab.stem}.jpg"))
            H, W = a.shape[:2]
            old = [l.split() for l in (src / "labels" / f"{stem}.txt").read_text().splitlines() if l.strip()]
            new = [l.split() for l in lab.read_text().splitlines() if l.strip()]
            for o, nw in zip(old, new):
                if o[0] != nw[0]:
                    cx, cy, w, h = map(float, nw[1:])
                    x1, y1 = max(0, int((cx - w) * W)), max(0, int((cy - h) * H))
                    x2, y2 = int((cx + w) * W), int((cy + h) * H)
                    tiles.append((pref, cv2.cvtColor(a[y1:y2, x1:x2], cv2.COLOR_BGR2RGB),
                                  cv2.cvtColor(b[y1:y2, x1:x2], cv2.COLOR_BGR2RGB)))
                    break
    fig, axes = plt.subplots(2, n, figsize=(15, 4.6))
    for j, (pref, a, b) in enumerate(tiles[:n]):
        new_lab = "aircon_on" if pref == "swapon" else "aircon_off"
        old_lab = "aircon_off" if pref == "swapon" else "aircon_on"
        for i, (im, t) in enumerate(((a, f"Gốc: {old_lab}"), (b, f"Sau hoán đổi: {new_lab}"))):
            axes[i, j].imshow(im); axes[i, j].set_title(t, fontsize=9.5, color=TEXT); axes[i, j].axis("off")
    plt.tight_layout()
    plt.savefig(FIG / "enrich_swap_examples.png", dpi=150)
    plt.close()


if __name__ == "__main__":
    system_diagram()
    enriched_chart()
    swap_examples()
    print("Đã vẽ:", ASSET / "system.png", FIG / "enriched_comparison.png", FIG / "enrich_swap_examples.png")
