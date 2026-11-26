# Hướng dẫn bàn giao BTL: phát hiện trạng thái thiết bị điện bằng YOLO

Mọi thứ đã chạy xong trên máy có GPU RTX 5060 Laptop (25–26/11/2026). Kết quả nằm sẵn trong `outputs/`, không cần train lại.

## 1. Việc còn lại của nhóm

1. Mở `report/BAO_CAO_BTL.docx` và điền các chỗ ghi `[ĐIỀN]`: tên trường, khoa, giảng viên, họ tên và MSSV, bảng phân công, link mã nguồn.
2. Sau khi sửa, cập nhật mục lục: bấm Ctrl+A rồi F9 trong Word, chọn "Update entire table".
3. Nếu muốn, sửa lại các giá trị công suất thiết bị trong biến `DEVICES` ở đầu `app/gradio_app.py` cho đúng thực tế.

## 2. Mở app demo

Lần đầu trên một máy mới, chạy `setup_env.bat`. Script tạo thư mục `.venv` và cài thư viện, mất khoảng 5–10 phút. Máy cần có sẵn Python 3.10–3.12.

Sau đó, mỗi lần muốn dùng app thì chạy `run_app.bat`. Trình duyệt sẽ mở http://127.0.0.1:7860; nếu trang chưa hiện, chờ vài giây rồi tải lại. Muốn tắt app thì đóng cửa sổ dòng lệnh.

App có 3 tab:
- Ảnh: tải ảnh lên rồi bấm "Phát hiện". Có sẵn 4 ảnh mẫu (thư mục `app/examples/`) để bấm thử.
- Video: tải video lên, app trả về video đã vẽ khung.
- Webcam: nhận diện trực tiếp.

Nếu tích ô "Phòng hiện không có người", app sẽ cảnh báo khi trong ảnh còn thiết bị đang bật.

Lệnh tương đương nếu không dùng file .bat:
```
.venv\Scripts\python app\gradio_app.py --weights models\best.pt --imgsz 960
```

## 3. Các file chính

| File / thư mục | Nội dung |
|---|---|
| `report/BAO_CAO_BTL.docx` | Báo cáo hoàn chỉnh theo mẫu `docs/BTL-BC.pdf` |
| `report/BAO_CAO_DAN_Y.md` | Dàn ý báo cáo đã điền số liệu (bản nháp dạng text) |
| `report/assets/` | Script dựng lại báo cáo, ảnh chụp app, sơ đồ pipeline |
| `data/PAKODQ_FNB.v4i.yolo26.zip` | Bộ dữ liệu gốc (139 ảnh, nhãn YOLO). Notebook tự giải nén và chia tập vào `data/` |
| `docs/BTL-BC.pdf` | Mẫu báo cáo của học phần |
| `app/gradio_app.py`, `app/examples/` | App demo và ảnh mẫu |
| `run_app.bat`, `setup_env.bat` | Script mở app và cài môi trường |
| `models/best.pt` | Mô hình tốt nhất (YOLO26s, ảnh 960) mà app dùng |
| `models/pretrained/` | Trọng số pretrained yolo*.pt tải về khi train |
| `scripts/split_by_room.py` | Script chia tập theo phòng |
| `scripts/run_seeds.py` | Lặp lại E1 đến E5 với seed 1, 2 và tính trung bình 3 seed |
| `outputs/*.csv`, `outputs/figures/` | Toàn bộ bảng và hình của notebook thực nghiệm |
| `outputs/benchmark/` | Kết quả benchmark 11 mô hình YOLO |
| `outputs/runs/<cấu hình>/` | Log, đường cong và trọng số của từng lần train |
| `notebooks/BTL_thuc_nghiem_local_executed.ipynb` | Notebook thực nghiệm đã chạy, giữ nguyên output |
| `notebooks/BTL_benchmark_local_executed.ipynb` | Notebook benchmark đã chạy, giữ nguyên output |
| `notebooks/BTL_thuc_nghiem_local.ipynb`, `notebooks/BTL_benchmark_local.ipynb` | Bản chạy trên máy (đường dẫn local, không cần Google Drive) |
| `notebooks/BTL_thuc_nghiem.ipynb`, `notebooks/BTL_benchmark.ipynb` | Bản gốc cho Google Colab |

## 4. Kết quả chính

Mỗi cấu hình train 3 lần (seed 0, 1, 2). Đây là kết quả chốt dùng trong báo cáo:

| Cấu hình (tập test, 3 phòng chưa thấy) | mAP@0.5 | mAP@0.5:0.95 | mAP@0.5 seed 0 |
|---|---|---|---|
| E1 YOLO26n, ảnh 640 | 0,684 ± 0,010 | 0,532 ± 0,017 | 0,688 |
| E2 YOLO26n, ảnh 960 | 0,720 ± 0,030 | 0,583 ± 0,022 | 0,698 |
| E3 YOLO26s, ảnh 960 | 0,785 ± 0,040 | 0,648 ± 0,035 | 0,829 (dùng trong app) |
| E4 YOLO11n, ảnh 960 | 0,712 ± 0,027 | 0,544 ± 0,046 | 0,682 |
| E5 YOLO26n, ảnh 960, không augment | 0,663 ± 0,026 | 0,541 ± 0,032 | 0,668 |

Kết luận vững: ảnh 960 tốt hơn 640, bản small tốt hơn nano, tăng cường dữ liệu giúp tăng mAP@0.5. YOLO26n và YOLO11n chưa phân biệt được.

Khi chia tập ngẫu nhiên (cách mặc định của Roboflow), mAP@0.5 của E2 đạt 0,856; chia theo phòng chỉ còn 0,698. Phần chênh lệch đó là do rò rỉ dữ liệu, nên báo cáo dùng cách chia theo phòng.

Lỗi chính của mô hình là đoán quạt đang quay và điều hòa đang bật thành đang tắt.

Benchmark 11 mô hình, mỗi mô hình train 3 lần với seed 0, 1, 2 (chi tiết ở mục 5.6 của báo cáo và trong `outputs/benchmark/benchmark_table.md`):

| Mô hình | mAP@0.5 (trung bình 3 seed) | mAP@0.5:0.95 | GPU, ms/ảnh |
|---|---|---|---|
| RT-DETR-l | 0,884 | 0,734 | 48,1 |
| YOLO11s | 0,796 | 0,662 | 15,1 |
| YOLO26s | 0,785 | 0,648 | 15,9 |
| Các bản nano (YOLOv5n đến YOLO26n) | 0,711 đến 0,745 | 0,566 đến 0,598 | 13,1 đến 27,4 |

Hai điểm cần biết khi trình bày:
- Mô hình trong app là E3 seed 0, lần tốt nhất trong 3 seed. Khi trình bày, dùng số trung bình (0,785) làm kết quả chính.
- RT-DETR-l chính xác nhất nhưng chậm hơn khoảng 3 lần. App vẫn dùng E3. Muốn đổi sang RT-DETR-l thì phải sửa `app/gradio_app.py`, nạp bằng lớp `RTDETR` thay cho `YOLO`; trọng số nằm ở `outputs/benchmark/runs/RT-DETR-l_s0/weights/best.pt`.

## 5. Muốn chạy lại

- Chạy lại toàn bộ thực nghiệm (khoảng 30 phút trên RTX 5060):
  `.venv\Scripts\python -m jupyter nbconvert --to notebook --execute notebooks\BTL_thuc_nghiem_local.ipynb --output BTL_thuc_nghiem_local_executed.ipynb --ExecutePreprocessor.timeout=-1`
  Các cấu hình đã có trong `outputs/runs/` sẽ được bỏ qua. Muốn train lại từ đầu thì xóa thư mục tương ứng.
- Lặp lại 5 cấu hình với seed 1 và 2 (khoảng 50 phút): `.venv\Scripts\python scripts\run_seeds.py`.
- Chạy lại benchmark (khoảng 6 đến 7 giờ cho 33 lần train): tương tự với `notebooks\BTL_benchmark_local.ipynb`. Lần train nào đã có `train_meta.json` sẽ được bỏ qua; lần nào bị dừng giữa chừng sẽ được train lại.
- Dựng lại báo cáo sau khi có số liệu mới: `sh report/assets/render.sh` (cần Git Bash và Microsoft Word). Lưu ý lệnh này ghi đè `report/BAO_CAO_BTL.docx`, nên những gì đã điền tay trong Word sẽ mất.
- Các notebook local tự lấy thư mục cha của `notebooks/` làm gốc và đọc dữ liệu từ `data/PAKODQ_FNB.v4i.yolo26.zip`, nên chuyển cả thư mục sang máy khác là chạy được, không cần sửa đường dẫn.
- Thư mục `.venv` đã được xóa trước khi bàn giao (nó không mang sang máy khác được). Trên máy mới chỉ cần chạy `setup_env.bat`.
