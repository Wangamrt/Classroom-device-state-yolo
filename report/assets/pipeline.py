import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
steps = [("Ảnh / video /\nwebcam", "#e8eef7"), ("Letterbox resize\n960×960, chuẩn hóa [0,1]", "#e8eef7"),
         ("YOLO26s\nbackbone → neck → head\n(không NMS)", "#fde9d9"), ("Box + nhãn (8 lớp)\n+ độ tin cậy", "#e8eef7"),
         ("Lọc theo ngưỡng\nconf (mặc định 0,25)", "#e8eef7"), ("Đếm thiết bị bật/tắt\nước tính công suất", "#e2f0d9"),
         ("Cảnh báo nếu phòng\nkhông người mà còn\nthiết bị bật", "#e2f0d9"), ("Giao diện Gradio\n(ảnh, video, webcam)", "#e2f0d9")]
fig, ax = plt.subplots(figsize=(14, 4.2)); ax.set_xlim(0, 4); ax.set_ylim(0, 2); ax.axis("off")
pos = [(i % 4, 1 - i // 4) for i in range(8)]
W, H = 0.8, 0.62
for (x, y), (t, c) in zip(pos, steps):
    ax.add_patch(FancyBboxPatch((x + 0.1, y + 0.19), W, H, boxstyle="round,pad=0.02", fc=c, ec="#333", lw=1.2))
    ax.text(x + 0.5, y + 0.5, t, ha="center", va="center", fontsize=11)
for i in range(7):
    (x1, y1), (x2, y2) = pos[i], pos[i + 1]
    if y1 == y2: ax.annotate("", (x2 + 0.1, y2 + 0.5), (x1 + 0.9, y1 + 0.5), arrowprops=dict(arrowstyle="-|>", lw=1.5))
    else:
        ym = 1.0
        ax.plot([x1 + 0.5, x1 + 0.5, x2 + 0.5], [y1 + 0.19, ym, ym], color="k", lw=1.5)
        ax.annotate("", (x2 + 0.5, y2 + 0.81), (x2 + 0.5, ym), arrowprops=dict(arrowstyle="-|>", lw=1.5))
ax.text(0.1, 1.93, "Suy luận bằng mô hình YOLO (Ultralytics)", fontsize=10, color="#a05a00")
ax.text(1.1, 0.07, "Phần ứng dụng do nhóm tự viết (app/gradio_app.py)", fontsize=10, color="#3a6b1f")
plt.tight_layout(); plt.savefig("report/assets/pipeline.png", dpi=170)
