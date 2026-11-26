# Classroom-device-state-yolo
Bài tập lớn môn học Thị giác máy tính. Phần mềm phát hiện trạng thái bật tắt của các thiết bị điện trong phòng học tại trường Đại học Giao thông vận tải.

## Phát hiện trạng thái bật/tắt của thiết bị điện trong phòng học bằng YOLO

Bài tập lớn học phần Thị giác máy tính. Từ ảnh chụp phòng học, mô hình phát hiện 4 loại thiết bị (điều hòa, bảng chiếu, quạt trần, đèn) và trạng thái bật hoặc tắt của từng thiết bị, tổng cộng 8 lớp. Ứng dụng demo đếm số thiết bị đang bật, ước tính công suất và cảnh báo khi phòng không có người mà thiết bị vẫn bật.

Báo cáo đầy đủ: [`BAO_CAO_BTL.docx`](BAO_CAO_BTL.docx).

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

| Đường dẫn | Nội dung |
|---|---|
| `data/PAKODQ_FNB.v4i.yolo26.zip` | Bộ dữ liệu gốc (export từ Roboflow, nhãn YOLO) |
| `docs/BTL-BC.pdf` | Mẫu báo cáo của học phần |
| `split_by_room.py` | Chia tập train/val/test theo phòng |
| `BTL_thuc_nghiem_local.ipynb` | Thống kê dữ liệu, train 5 cấu hình, phân tích lỗi, thí nghiệm rò rỉ dữ liệu |
| `BTL_benchmark_local.ipynb` | Benchmark 11 mô hình: độ chính xác, tốc độ GPU/CPU/ONNX |
| `run_seeds.py` | Lặp lại 5 cấu hình với seed 1 và 2, tính trung bình 3 seed |
| `*_executed.ipynb` | Bản notebook đã chạy, giữ nguyên output |
| `BTL_thuc_nghiem.ipynb`, `BTL_benchmark.ipynb` | Bản cho Google Colab |
| `app.py`, `run_app.bat`, `examples/` | Ứng dụng demo (Gradio) và ảnh mẫu |
| `outputs/` | Toàn bộ bảng CSV, hình và `best.pt` (mô hình dùng cho app) |
| `report_assets/` | Script dựng báo cáo Word, ảnh chụp app, sơ đồ |
| `BAO_CAO_DAN_Y.md`, `HUONG_DAN_BAN_GIAO.md` | Dàn ý có số liệu và hướng dẫn bàn giao |

Repo không chứa trọng số của từng lần train, dữ liệu giải nén và môi trường ảo; chạy lại notebook sẽ tạo lại các thứ này.

## Chạy trên Windows

Cần Python 3.10 đến 3.12. GPU NVIDIA là tùy chọn, không có GPU thì app vẫn chạy trên CPU.

1. Chạy `setup_env.bat` một lần để tạo `.venv` và cài thư viện (khoảng 5 đến 10 phút).
2. Chạy `run_app.bat`, rồi mở http://127.0.0.1:7860. Hoặc chạy lệnh:
   ```
   .venv\Scripts\python app.py --weights outputs\best.pt --imgsz 960
   ```

Chạy lại thực nghiệm (cần GPU):
```
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute BTL_thuc_nghiem_local.ipynb --output BTL_thuc_nghiem_local_executed.ipynb --ExecutePreprocessor.timeout=-1
.venv\Scripts\python run_seeds.py
```
Benchmark chạy tương tự với `BTL_benchmark_local.ipynb`, mất khoảng 7 giờ trên RTX 5060 Laptop. Các lần train đã xong sẽ được bỏ qua.

## Chạy trên Google Colab

1. Upload cả thư mục repo lên Google Drive thành `MyDrive/BTL/` (tối thiểu cần `data/`, `split_by_room.py`, `app.py`).
2. Mở `BTL_thuc_nghiem.ipynb` hoặc `BTL_benchmark.ipynb` bằng Colab, chọn GPU (Runtime, Change runtime type) rồi Run all.
3. Kết quả ghi vào `MyDrive/BTL/outputs/`. Nếu Colab ngắt giữa chừng, chạy lại; các cấu hình đã xong sẽ được bỏ qua.

## Thêm dữ liệu

Đặt tên ảnh theo quy ước `<Tòa>_<Phòng>_<STT>`, ví dụ `A6_P2_01.jpg`, để `split_by_room.py` nhận ra phòng. Công suất từng loại thiết bị dùng để ước tính điện năng khai báo trong biến `DEVICES` ở đầu `app.py`.
