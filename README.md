# Classroom-device-state-yolo
Bài tập lớn môn học Thị giác máy tính. Phần mềm phát hiện trạng thái bật tắt của các thiết bị điện trong phòng học tại trường Đại học Giao thông vận tải.

## Phát hiện trạng thái bật/tắt của thiết bị điện trong phòng học bằng YOLO

Bài tập lớn học phần Thị giác máy tính. Từ ảnh chụp phòng học, mô hình phát hiện 4 loại thiết bị (điều hòa, bảng chiếu, quạt trần, đèn) và trạng thái bật hoặc tắt của từng thiết bị, tổng cộng 8 lớp. Ứng dụng demo đếm số thiết bị đang bật, ước tính công suất và cảnh báo khi phòng không có người mà thiết bị vẫn bật.

Báo cáo đầy đủ: [`report/BAO_CAO_BTL.docx`](report/BAO_CAO_BTL.docx).

## Kết quả

Bộ dữ liệu do nhóm tự chụp và gán nhãn, gồm 139 ảnh và 1.565 đối tượng. Dữ liệu được chia theo phòng: tập test gồm 3 phòng không xuất hiện khi huấn luyện. Mỗi cấu hình được train 3 lần (seed 0, 1, 2).

| Cấu hình | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|
| E1 YOLO26n, ảnh 640 | 0,684 ± 0,010 | 0,532 ± 0,017 |
| E2 YOLO26n, ảnh 960 | 0,720 ± 0,030 | 0,583 ± 0,022 |
| E3 YOLO26s, ảnh 960 | 0,785 ± 0,040 | 0,648 ± 0,035 |
| E4 YOLO11n, ảnh 960 | 0,712 ± 0,027 | 0,544 ± 0,046 |
| E5 YOLO26n, ảnh 960, không augment | 0,663 ± 0,026 | 0,541 ± 0,032 |

Benchmark 11 mô hình (YOLOv5n đến YOLO26s và RT-DETR-l, 3 seed mỗi mô hình): RT-DETR-l đạt cao nhất (mAP@0.5 = 0,884) nhưng chậm hơn YOLO11s và YOLO26s khoảng 3 lần trên GPU. Chi tiết ở mục 5.6 của báo cáo và trong `outputs/benchmark/`.

Nếu chia tập ngẫu nhiên thay vì theo phòng, mAP@0.5 trên tập test cao hơn 0,158 do rò rỉ dữ liệu.

## Cấu trúc thư mục

```
├── app/                    Ứng dụng
│   ├── gradio_app.py       App demo (Gradio): ảnh, video, webcam
│   ├── devices.py          Bảng thiết bị và công suất ước tính (dùng chung)
│   ├── server/             Server cảnh báo (FastAPI + PostgreSQL + Telegram), xem app/server/README.md
│   ├── android/            App Android (Kotlin, Jetpack Compose, CameraX)
│   └── examples/           Ảnh mẫu cho app
├── data/                   Bộ dữ liệu gốc PAKODQ_FNB.v4i.yolo26.zip (export Roboflow, nhãn YOLO).
│                           Notebook giải nén và chia tập vào data/raw_v4/, data/dataset_split/ (không đưa lên git)
├── models/
│   ├── best.pt             Mô hình dùng cho app (E3: YOLO26s, ảnh 960)
│   └── pretrained/         Trọng số COCO yolo*.pt tự tải về khi train (không đưa lên git)
├── notebooks/
│   ├── BTL_thuc_nghiem_local.ipynb    Thống kê dữ liệu, train 5 cấu hình, phân tích lỗi, thí nghiệm rò rỉ dữ liệu
│   ├── BTL_benchmark_local.ipynb      Benchmark 11 mô hình: độ chính xác, tốc độ GPU/CPU/ONNX
│   ├── *_executed.ipynb               Bản đã chạy, giữ nguyên output
│   └── BTL_thuc_nghiem.ipynb, BTL_benchmark.ipynb   Bản cho Google Colab
├── scripts/
│   ├── split_by_room.py    Chia tập train/val/test theo phòng
│   └── run_seeds.py        Lặp lại 5 cấu hình với seed 1 và 2, tính trung bình 3 seed
├── outputs/                Bảng CSV, hình, log train của mọi thực nghiệm; outputs/benchmark/ cho benchmark
├── report/
│   ├── BAO_CAO_BTL.docx    Báo cáo
│   ├── BAO_CAO_DAN_Y.md    Dàn ý có số liệu
│   └── assets/             Script dựng báo cáo Word, ảnh chụp app, sơ đồ
├── docs/                   Mẫu báo cáo của học phần (BTL-BC.pdf), hướng dẫn bàn giao
├── logs/                   Log các lần chạy (không đưa lên git)
├── docker-compose.yml      PostgreSQL cho server cảnh báo
├── setup_env.bat, run_app.bat, run_server.bat, requirements.txt, requirements-server.txt
```

Repo không chứa trọng số của từng lần train, dữ liệu giải nén và môi trường ảo; chạy lại notebook sẽ tạo lại các thứ này.

## Chạy trên Windows

Cần Python 3.10 đến 3.12. GPU NVIDIA là tùy chọn, không có GPU thì app vẫn chạy trên CPU.

1. Chạy `setup_env.bat` một lần để tạo `.venv` và cài thư viện (khoảng 5 đến 10 phút).
2. Chạy `run_app.bat`, rồi mở http://127.0.0.1:7860. Hoặc chạy lệnh:
   ```
   .venv\Scripts\python app\gradio_app.py --weights models\best.pt --imgsz 960
   ```

Chạy lại thực nghiệm (cần GPU):
```
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute notebooks\BTL_thuc_nghiem_local.ipynb --output BTL_thuc_nghiem_local_executed.ipynb --ExecutePreprocessor.timeout=-1
.venv\Scripts\python scripts\run_seeds.py
```
Benchmark chạy tương tự với `notebooks\BTL_benchmark_local.ipynb`, mất khoảng 7 giờ trên RTX 5060 Laptop. Các lần train đã xong sẽ được bỏ qua.

## App Android cảnh báo thiết bị quên tắt

Sinh viên chụp ảnh hoặc quay video phòng bằng app Android. Server nhận diện bằng `models/best.pt` rồi tra lịch học (dữ liệu giả lập trong PostgreSQL). Nếu phòng không có ca học mà vẫn còn thiết bị bật, server gửi cảnh báo Telegram cho người quản lý.

1. Mở Docker Desktop, sao chép `.env.example` thành `.env` (điền token Telegram nếu có).
2. Chạy `run_server.bat`. Lịch sử cảnh báo xem ở http://127.0.0.1:8000/alerts.
3. Build APK: `cd appndroid` rồi `gradlew assembleDebug`. Cài file `app-debug.apk` lên điện thoại và nhập địa chỉ `http://<IP laptop>:8000` trong Cài đặt.

Hướng dẫn đầy đủ (Telegram, mở cổng tường lửa, chế độ demo, checklist kiểm thử): [`app/server/README.md`](app/server/README.md).

## Chạy trên Google Colab

1. Upload cả thư mục repo lên Google Drive thành `MyDrive/BTL/` (tối thiểu cần `data/`, `scripts/`, `app/`).
2. Mở `notebooks/BTL_thuc_nghiem.ipynb` hoặc `notebooks/BTL_benchmark.ipynb` bằng Colab, chọn GPU (Runtime, Change runtime type) rồi Run all.
3. Kết quả ghi vào `MyDrive/BTL/outputs/`. Nếu Colab ngắt giữa chừng, chạy lại; các cấu hình đã xong sẽ được bỏ qua.

## Thêm dữ liệu

Đặt tên ảnh theo quy ước `<Tòa>_<Phòng>_<STT>`, ví dụ `A6_P2_01.jpg`, để `scripts/split_by_room.py` nhận ra phòng. Công suất từng loại thiết bị dùng để ước tính điện năng khai báo trong biến `DEVICES` ở `app/devices.py` (dùng chung cho app Gradio và server cảnh báo).
