"""
Demo: Phát hiện trạng thái thiết bị điện trong phòng (YOLO + Gradio)

Chạy local:   python app/gradio_app.py            (mặc định dùng models/best.pt)
Chạy Colab:   !python app/gradio_app.py --weights /content/drive/MyDrive/BTL/models/best.pt --imgsz 960 --share
"""
import argparse
import os
import tempfile
import time
from collections import Counter

import cv2
import gradio as gr
import numpy as np
from ultralytics import YOLO

DEVICES = {  # tên hiển thị, công suất ước tính (W) – chỉnh lại theo thực tế nếu cần
    "aircon": ("Điều hòa", 1000),
    "board": ("Bảng chiếu / máy chiếu", 250),
    "fan": ("Quạt trần", 60),
    "light": ("Đèn", 36),
}

ap = argparse.ArgumentParser()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # thư mục gốc repo
ap.add_argument("--weights", default=os.path.join(ROOT, "models", "best.pt"))
ap.add_argument("--imgsz", type=int, default=960)
ap.add_argument("--share", action="store_true", help="tạo link public (dùng trên Colab)")
ap.add_argument("--port", type=int, default=7860)
args, _ = ap.parse_known_args()

model = YOLO(args.weights)
NAMES = model.names


def summarize(classes, room_empty):
    cnt = Counter(NAMES[int(c)] for c in classes)
    rows, on_total, watt = [], 0, 0
    for key, (label, w) in DEVICES.items():
        on, off = cnt.get(f"{key}_on", 0), cnt.get(f"{key}_off", 0)
        if on + off == 0:
            continue
        rows.append([label, on, off, on * w])
        on_total += on
        watt += on * w
    if not rows:
        return [], "ℹ️ Không phát hiện thiết bị nào."
    msg = f"**{on_total} thiết bị đang BẬT**, công suất ước tính ≈ **{watt:,} W** (~{watt / 1000:.2f} kWh mỗi giờ)."
    if room_empty and on_total > 0:
        msg = "### ⚠️ CẢNH BÁO: Phòng không có người nhưng vẫn còn thiết bị đang bật!\n" + msg
    elif on_total == 0:
        msg = "✅ Tất cả thiết bị đã tắt."
    return rows, msg


def detect_image(img, conf, room_empty):
    if img is None:
        return None, [], ""
    t = time.time()
    r = model.predict(img[:, :, ::-1], imgsz=args.imgsz, conf=conf, verbose=False)[0]  # RGB -> BGR
    ms = (time.time() - t) * 1000
    rows, msg = summarize(r.boxes.cls.tolist(), room_empty)
    return r.plot(line_width=max(2, img.shape[1] // 500))[:, :, ::-1], rows, msg + f"\n\n_Thời gian xử lý: {ms:.0f} ms_"


def detect_video(path, conf, room_empty, stride):
    if not path:
        return None, [], ""
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, 1280 / max(W, H))
    W, H = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2
    out_path = os.path.join(tempfile.mkdtemp(), "result.mp4")
    writer = None
    for codec in ("avc1", "mp4v"):  # avc1 xem được trên trình duyệt; nếu không có thì dùng mp4v
        writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*codec), fps / stride, (W, H))
        if writer.isOpened():
            break
    peak, i = [], 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % stride == 0:
            frame = cv2.resize(frame, (W, H))
            r = model.predict(frame, imgsz=args.imgsz, conf=conf, verbose=False)[0]
            writer.write(r.plot())
            if len(r.boxes) > len(peak):
                peak = r.boxes.cls.tolist()
        i += 1
    cap.release()
    writer.release()
    rows, msg = summarize(peak, room_empty)
    return out_path, rows, "Thống kê tại khung hình có nhiều thiết bị nhất:\n\n" + msg


def detect_stream(frame, conf):
    if frame is None:
        return None
    r = model.predict(frame[:, :, ::-1], imgsz=640, conf=conf, verbose=False)[0]
    return r.plot()[:, :, ::-1]


TABLE_HEADERS = ["Thiết bị", "Đang bật", "Đang tắt", "Công suất bật (W)"]

with gr.Blocks(title="Giám sát thiết bị điện") as demo:
    gr.Markdown(
        "# 💡 Giám sát trạng thái thiết bị điện trong phòng\n"
        "Phát hiện **điều hòa, quạt, đèn, bảng chiếu** và trạng thái **bật/tắt** bằng YOLO. "
        f"Mô hình: `{os.path.basename(args.weights)}`, kích thước đầu vào {args.imgsz}."
    )
    with gr.Row():
        conf = gr.Slider(0.05, 0.95, value=0.25, step=0.05, label="Ngưỡng tin cậy (confidence)")
        room_empty = gr.Checkbox(label="Phòng hiện không có người (bật cảnh báo lãng phí điện)")

    with gr.Tab("📷 Ảnh"):
        with gr.Row():
            in_img = gr.Image(type="numpy", label="Ảnh đầu vào", sources=["upload", "clipboard", "webcam"])
            out_img = gr.Image(type="numpy", label="Kết quả")
        btn = gr.Button("Phát hiện", variant="primary")
        msg_img = gr.Markdown()
        tbl_img = gr.Dataframe(headers=TABLE_HEADERS, label="Thống kê", interactive=False)
        btn.click(detect_image, [in_img, conf, room_empty], [out_img, tbl_img, msg_img])
        ex_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples")
        if os.path.isdir(ex_dir):
            gr.Examples([[os.path.join(ex_dir, f)] for f in sorted(os.listdir(ex_dir))], inputs=[in_img])

    with gr.Tab("🎞️ Video"):
        with gr.Row():
            in_vid = gr.Video(label="Video đầu vào")
            out_vid = gr.Video(label="Kết quả")
        stride = gr.Slider(1, 10, value=3, step=1, label="Xử lý 1 trên N khung hình (tăng để chạy nhanh hơn)")
        btn_v = gr.Button("Phát hiện", variant="primary")
        msg_vid = gr.Markdown()
        tbl_vid = gr.Dataframe(headers=TABLE_HEADERS, label="Thống kê", interactive=False)
        btn_v.click(detect_video, [in_vid, conf, room_empty, stride], [out_vid, tbl_vid, msg_vid])

    with gr.Tab("🔴 Webcam trực tiếp"):
        gr.Markdown("Bấm vào ô bên trái để bật webcam. Kết quả cập nhật liên tục.")
        with gr.Row():
            cam = gr.Image(sources=["webcam"], type="numpy", streaming=True, label="Webcam")
            cam_out = gr.Image(type="numpy", label="Kết quả")
        cam.stream(detect_stream, [cam, conf], cam_out, stream_every=0.3)

if __name__ == "__main__":
    demo.launch(share=args.share, server_port=None if args.share else args.port)
