# DÀN Ý BÁO CÁO BTL – Phát hiện trạng thái thiết bị điện trong phòng học bằng YOLO

> Cách đọc: 📊 là hình/bảng cần chèn, kèm đường dẫn trong thư mục `outputs/`. **[ĐIỀN]** là phần nhóm tự điền (thông tin cá nhân, ảnh chụp màn hình…).
> Số liệu đã được điền từ lần chạy notebook ngày 25–26/11/2026 trên **GPU NVIDIA GeForce RTX 5060 Laptop (8 GB)**, Ultralytics 8.4.218, PyTorch 2.11 (CUDA 12.8). Thí nghiệm làm giàu dữ liệu (mục 5.7) chạy ngày 26–27/11/2026 với Ultralytics 8.4.219.
> Báo cáo Word được dựng tự động bằng `sh report/assets/render.sh` (script `report/assets/build_report.py`); dàn ý này bám theo đúng cấu trúc của báo cáo đó: 1–5 như cũ, **5.7 Làm giàu dữ liệu**, **6 Hệ thống cảnh báo**, **7 Kết luận**.

---

## Phần đầu
- **Trang bìa**: tên trường, học phần, đề tài, giảng viên hướng dẫn, thành viên (họ tên, MSSV). **[ĐIỀN]**
- **Tóm tắt** (1 đoạn, khoảng 150–200 từ):
  > Đề tài xây dựng hệ thống phát hiện thiết bị điện (điều hòa, quạt trần, đèn, bảng chiếu) và trạng thái bật/tắt của chúng từ ảnh chụp phòng học, nhằm hỗ trợ giám sát và tiết kiệm điện. Nhóm tự thu thập và gán nhãn 139 ảnh từ 18 phòng học thuộc 5 tòa nhà (cùng một bộ ảnh chụp liên tiếp), gồm 8 lớp và 1.565 đối tượng. Dữ liệu được chia theo phòng để tránh rò rỉ dữ liệu. Nhóm so sánh 5 cấu hình (YOLO26n/s, YOLO11n; kích thước đầu vào 640/960; có và không có tăng cường dữ liệu). Mô hình tốt nhất **YOLO26s với ảnh đầu vào 960** đạt mAP@0.5 = **0,785 ± 0,040** và mAP@0.5:0.95 = **0,648 ± 0,035** (trung bình 3 seed) trên tập kiểm tra gồm các phòng chưa xuất hiện khi huấn luyện; lần train tốt nhất (seed 0, dùng cho app) đạt 0,829, tốc độ **64–66 ms/ảnh (≈15 FPS, tính cả đọc ảnh 4K)** trên GPU RTX 5060 Laptop. Lỗi chủ yếu đến từ việc phân biệt quạt đang quay với quạt tắt và **điều hòa đang bật với điều hòa tắt** (mỗi cặp bị nhầm 9 lần trên tập test). Với điều hòa, mô hình học lối tắt "máy Casper = tắt"; nhóm **làm giàu tập train** (nhân bản có biến đổi + hoán đổi điều hòa bật/tắt) và train lại 5 cấu hình × 3 seed: YOLO26s đạt mAP@0.5 = **0,844 ± 0,022**, recall điều hòa bật **0,15 → 0,59**. Mô hình này chạy trong **hệ thống cảnh báo**: app Android chụp/quay thiết bị, server tra lịch học (giả lập) và gửi cảnh báo Telegram khi phòng không có ca học mà thiết bị còn bật. Nhóm cũng giữ ứng dụng demo bằng Gradio, hỗ trợ ảnh, video và webcam.
- **Mục lục, danh mục hình, danh mục bảng.** Trong Word: References → Insert Table of Figures.

---

## 1. Giới thiệu bài toán
- **Lý do chọn đề tài**: thiết bị trong phòng học thường bị quên tắt khi không có người, gây lãng phí điện. Kiểm tra thủ công từng phòng tốn công sức, trong khi camera đã có sẵn ở nhiều phòng.
- **Bối cảnh ứng dụng**: giám sát phòng học hoặc văn phòng, cảnh báo cho bộ phận quản lý tòa nhà, thống kê điện năng.
- **Mục tiêu**:
  1. Phát hiện 4 loại thiết bị và trạng thái bật/tắt với mAP@0.5 ≥ **0,8** trên tập test.
  2. Đánh giá trung thực trên phòng **chưa thấy khi huấn luyện**.
  3. Xây dựng app demo có cảnh báo.
  4. Xây dựng hệ thống cảnh báo: app Android → server đối chiếu lịch học → Telegram cho người quản lý.
- **Phạm vi**: ảnh tĩnh hoặc video chụp trong phòng học ở các tòa A2, A3, A4, A5, A7. Có 4 loại thiết bị: điều hòa, quạt trần, đèn huỳnh quang, bảng chiếu. Đề tài **không** xét ổ cắm, máy tính, hay ảnh chụp ban đêm không có đèn. Lịch học dùng trong hệ thống cảnh báo là **giả lập** (tòa A2–A9 và tòa hành chính T15).
- **Đầu vào và đầu ra** (bắt buộc ghi rõ):
  - Đầu vào: ảnh RGB chụp phòng (dataset gốc có kích thước 4032×2268).
  - Đầu ra: danh sách bounding box, mỗi box gồm (x1, y1, x2, y2), nhãn trong 8 lớp `{aircon, board, fan, light} × {on, off}` và độ tin cậy. App thêm thống kê số thiết bị đang bật và cảnh báo.

## 2. Cơ sở lý thuyết và phương pháp liên quan
1. **CNN**: tích chập, pooling, trích xuất đặc trưng theo nhiều tầng.
2. **Bài toán phát hiện đối tượng**:
   - Bộ phát hiện hai giai đoạn (R-CNN, Faster R-CNN) so với một giai đoạn (YOLO, SSD).
   - Anchor-based so với anchor-free.
3. **Họ YOLO**:
   - Ý tưởng chung: backbone, neck (FPN/PAN), head.
   - Lịch sử ngắn: từ YOLOv1 (Redmon 2016) đến YOLO11 và YOLO26.
4. **YOLO26** (mô hình chính): suy luận end-to-end không cần NMS, bỏ DFL, nhẹ và phù hợp thiết bị biên. (Log huấn luyện YOLO26 chỉ có 3 thành phần loss: `box_loss`, `cls_loss`, `l1_loss`, không có `dfl_loss`, phù hợp với việc bỏ DFL.)
   ⚠️ Kiểm tra chi tiết kiến trúc trong tài liệu Ultralytics [5] trước khi viết.
5. **Các chỉ số đánh giá**:
   - IoU = diện tích giao / diện tích hợp.
   - Precision = TP/(TP+FP), Recall = TP/(TP+FN).
   - AP là diện tích dưới đường Precision–Recall; mAP là trung bình AP của các lớp.
   - **mAP@0.5**: một dự đoán được tính là TP nếu IoU ≥ 0.5 và đúng lớp. **mAP@0.5:0.95**: trung bình mAP với 10 ngưỡng IoU từ 0.5 đến 0.95 (bước 0.05), theo chuẩn COCO.
6. **Transfer learning**: dùng trọng số pretrained trên COCO rồi fine-tune trên dữ liệu nhỏ.
7. **Lý do chọn YOLO**: chạy thời gian thực, dễ huấn luyện với ít dữ liệu nhờ pretrained, có sẵn công cụ export và triển khai. So sánh ngắn với Faster R-CNN: chính xác hơn nhưng chậm hơn.

## 3. Dữ liệu và quy trình xử lý
- **Nguồn**: nhóm tự chụp bằng điện thoại tại các phòng học tòa A2, A3, A4, A5, A7, cộng thêm 34 ảnh chụp liên tiếp ngày 30/09/2026. Gán nhãn bằng Roboflow (bounding box) [7].
- **Quy mô**: 139 ảnh, 1.565 đối tượng, 8 lớp, từ 18 phòng (cộng 1 bộ ảnh chụp liên tiếp).

| Lớp | aircon_off | aircon_on | board_off | board_on | fan_off | fan_on | light_off | light_on |
|---|---|---|---|---|---|---|---|---|
| Số đối tượng | 112 | 61 | 44 | 19 | 437 | 82 | 394 | 416 |

  📊 `figures/class_distribution.png`, `class_distribution.csv`
  - **Nhận xét**: dữ liệu mất cân bằng nặng. `board_on` (19) và `fan_on` (82) ít hơn nhiều so với `fan_off` (437).
- **Ví dụ dữ liệu**: 📊 `figures/dataset_samples.png`
- **Kích thước đối tượng**: 📊 `figures/object_size_hist.png`, `object_size_distribution.csv`. Kích thước tính bằng sqrt(diện tích box / diện tích ảnh):

| Lớp | nhỏ (<6%) | vừa (6–12%) | lớn (>12%) |
|---|---|---|---|
| aircon_off | 16 | 71 | 25 |
| aircon_on | 11 | 31 | 19 |
| board_off | 0 | 1 | 43 |
| board_on | 0 | 1 | 18 |
| fan_off | 46 | 144 | 247 |
| fan_on | 2 | 23 | 57 |
| light_off | 105 | 183 | 106 |
| light_on | 145 | 185 | 86 |

  Đèn là lớp có nhiều đối tượng nhỏ nhất (250/810 đèn có cạnh < 6% ảnh), đây là lý do thử kích thước đầu vào 960.
- **Chia tập theo phòng (quan trọng)**:
  - Ban đầu Roboflow chia ngẫu nhiên, khiến các ảnh gần như giống nhau của cùng một phòng (chụp cách nhau 1 giây) nằm ở cả train và test. Kết quả trên test vì vậy bị ảo: phiên bản v3 đạt mAP@0.5 = 0.98 trên test nhưng chỉ 0.80 trên val.
  - Nhóm chia lại bằng `split_by_room.py`: mỗi phòng chỉ thuộc một tập, tỉ lệ khoảng 70/15/15, và đảm bảo mọi lớp có mặt trong val và test.
  - 📊 Bảng chia tập (`split_report.csv`, `dataset_summary.csv`):

| Tập | Phòng | Số ảnh | Số đối tượng | aircon_off | aircon_on | board_off | board_on | fan_off | fan_on | light_off | light_on |
|---|---|---|---|---|---|---|---|---|---|---|---|
| train | A2_P2, A2_PK, A3_PK, A4_P1, A4_P3, A4_P4, A4_PK, A5_P1, A5_P3, A7_P1, A7_P2, A7_TT + bộ ảnh 30/09 | 97 | 1.046 | 69 | 39 | 33 | 12 | 280 | 62 | 258 | 293 |
| val | A4_P2, A5_PK, A7_P4 | 22 | 245 | 25 | 10 | 5 | 3 | 73 | 7 | 59 | 63 |
| test | A2_P1, A3_P1, A5_P2 | 20 | 274 | 18 | 12 | 6 | 4 | 84 | 13 | 77 | 60 |

  - **Định lượng rò rỉ dữ liệu** (mục 8 của notebook): train lại đúng cấu hình E2 (yolo26n, 960, có augment) trên cách chia ngẫu nhiên của Roboflow, rồi đánh giá trên tập test của chính cách chia đó:

| Cách chia | mAP@0.5 (test) | mAP@0.5:0.95 (test) |
|---|---|---|
| Ngẫu nhiên (Roboflow) | 0,856 | 0,659 |
| Theo phòng (của nhóm) | 0,698 | 0,572 |
| **Chênh lệch** | **+0,158** | **+0,087** |

    → Cùng mô hình, cùng siêu tham số, nhưng chia ngẫu nhiên cho mAP@0.5 cao hơn 0,158. Phần chênh lệch này là "ảo" do ảnh gần giống nhau của cùng một phòng nằm ở cả train và test, mô hình chỉ cần "nhớ" phòng đó. Đây là bằng chứng định lượng cho việc phải chia theo phòng.
- **Tiền xử lý**: resize giữ tỉ lệ về 640 hoặc 960 (letterbox), chuẩn hóa về [0,1].
- **Tăng cường dữ liệu** (chỉ áp dụng cho train): lật ngang 0.5, xoay ±5°, scale 0.5, dịch 0.1, HSV (h 0.015, s 0.7, v 0.4), mosaic 1.0 (tắt ở 10 epoch cuối), mixup 0.1.

## 4. Thiết kế và triển khai phương pháp
- 📊 **Sơ đồ pipeline** (tự vẽ bằng draw.io hoặc PowerPoint):
  `Ảnh/Video/Webcam → Letterbox resize (960) → YOLO26 (Backbone → Neck → Head, không NMS) → Box + nhãn + độ tin cậy → Lọc theo ngưỡng conf → Đếm thiết bị bật/tắt → Ước tính công suất + cảnh báo → Giao diện Gradio`
- **Mô hình**: YOLO26s (9,95 triệu tham số), khởi tạo từ trọng số pretrained COCO. Các mô hình nano: YOLO26n 2,54 triệu, YOLO11n 2,61 triệu tham số.
- **Cấu hình huấn luyện**: tối đa 100 epoch, early stopping patience 30, optimizer auto → Ultralytics chọn **AdamW (lr = 0,000833, momentum 0,9)**, weight decay 0,0005, batch 16 (ảnh 640) hoặc 8 (ảnh 960), seed 0, deterministic, AMP, GPU **NVIDIA GeForce RTX 5060 Laptop 8 GB**.
- **Hàm mất mát**: YOLO26 gồm `box_loss` (hồi quy box theo IoU), `cls_loss` (phân loại, BCE) và `l1_loss` (L1 trên tọa độ box). YOLO11 dùng `box_loss`, `cls_loss`, `dfl_loss` (Distribution Focal Loss). Mô tả theo tài liệu Ultralytics.
- **Phần nhóm tự triển khai**:
  1. Thu thập và gán nhãn dữ liệu.
  2. Thuật toán chia tập theo phòng (`split_by_room.py`): tìm ngẫu nhiên phép gán phòng vào tập sao cho tối thiểu độ lệch tỉ lệ và phạt khi thiếu lớp.
  3. Module phân tích lỗi: khớp dự đoán với nhãn thật theo IoU ≥ 0.5, phân loại TP, FP, FN và nhầm lớp, tính recall theo kích thước và độ sáng.
  4. Làm giàu dữ liệu và thí nghiệm ablation (`scripts/enrich_dataset.py`, `scripts/run_enriched.py`), mục 5.7.
  5. Ứng dụng demo.
  6. Hệ thống cảnh báo (chương 6): server FastAPI `app/server/`, PostgreSQL lịch học giả lập, Telegram, app Android `app/android/`.
- **Mô hình đang dùng trong app**: E3 (YOLO26s, 960) train trên dữ liệu làm giàu D3, seed 0 (`models/best.pt`; bản cũ giữ ở `models/best_D0_s0_backup.pt`, không commit).
- **Ứng dụng demo**: mô tả luồng sử dụng (chọn tab, tải ảnh lên, chỉnh ngưỡng, bật cảnh báo "phòng không có người"). App ước tính công suất theo bảng: điều hòa 1000 W, bảng chiếu/máy chiếu 250 W, quạt trần 60 W, đèn 36 W.
  - Ví dụ chạy thử trên ảnh test `A2_P1_01` **với mô hình phiên bản đầu**: phát hiện 1 điều hòa bật, 2 điều hòa tắt, 6 quạt tắt, 2 đèn tắt → "1 thiết bị đang BẬT, ≈ 1.000 W", kèm cảnh báo khi tích "phòng không có người". Mô hình mới (D3) trên ảnh này: 5 quạt tắt, 3 đèn tắt, 1 điều hòa tắt (đúng quạt, đèn; vẫn sót 2 điều hòa bật ở mép ảnh).
  - 📊 Đã có: `report/assets/app_result.png`, `app_video_tab.png`, `app_webcam_tab.png`, `app_home.png`.

## 5. Thực nghiệm, kết quả và thảo luận
- **Tổ chức thực nghiệm**: 5 cấu hình E1–E5. Tất cả **dùng cùng tập test, cùng seed, cùng số epoch tối đa**.

| ID | Mô hình | imgsz | Augment | Mục đích so sánh |
|---|---|---|---|---|
| E1 | yolo26n | 640 | có | baseline |
| E2 | yolo26n | 960 | có | ảnh hưởng của độ phân giải đầu vào |
| E3 | yolo26s | 960 | có | mô hình lớn hơn |
| E4 | yolo11n | 960 | có | so với thế hệ YOLO trước |
| E5 | yolo26n | 960 | không | ảnh hưởng của tăng cường dữ liệu |

- **Chỉ số**: Precision, Recall, mAP@0.5, mAP@0.5:0.95, thời gian suy luận (ms/ảnh).
- 📊 **Bảng 1 – So sánh các cấu hình trên tập test, chỉ seed 0** (`comparison_test.csv`, `figures/comparison_bar.png`). Báo cáo chính thức dùng trung bình 3 seed ở bảng tiếp theo; nhận xét bên dưới bảng này là theo seed 0:

| Cấu hình | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 | Tham số (M) | Inference (ms/ảnh) | Epoch chạy (best) | Thời gian train |
|---|---|---|---|---|---|---|---|---|
| E1 yolo26n 640 | 0,658 | 0,696 | 0,688 | 0,539 | 2,54 | 47,7 | 100 (77) | 4,8 phút |
| E2 yolo26n 960 | 0,638 | 0,687 | 0,698 | 0,572 | 2,54 | 41,4 | 60 (30) | 3,4 phút |
| **E3 yolo26s 960** | **0,801** | **0,755** | **0,829** | **0,687** | 9,95 | 38,8 | 71 (41) | 5,2 phút |
| E4 yolo11n 960 | 0,804 | 0,663 | 0,682 | 0,491 | 2,61 | 27,3 | 46 (16) | 2,1 phút |
| E5 yolo26n 960, không aug | 0,588 | 0,637 | 0,668 | 0,538 | 2,54 | 28,2 | 84 (54) | 4,1 phút |

  *Inference đo bằng `model.val` với batch 1 (lần chạy thứ hai). Số này dao động giữa các lần chạy (lần đầu E1 đo được 34,2 ms), nên so sánh tốc độ dùng kết quả benchmark; cột "Epoch chạy (best)" là số epoch thực tế do early stopping và epoch cho kết quả tốt nhất trên val.*

- **Kết quả chốt: trung bình ± độ lệch chuẩn 3 seed (0, 1, 2)** (`outputs/seeds_summary.csv`, `seeds_raw.csv`, `seeds_per_class_map50.csv`; script `run_seeds.py`). Seed 0 lặp lại đúng bảng trên.

| Cấu hình | P | R | mAP@0.5 | mAP@0.5:0.95 |
|---|---|---|---|---|
| E1 yolo26n 640 | 0,693 | 0,680 | 0,684 ± 0,010 | 0,532 ± 0,017 |
| E2 yolo26n 960 | 0,692 | 0,706 | 0,720 ± 0,030 | 0,583 ± 0,022 |
| **E3 yolo26s 960** | 0,802 | 0,743 | **0,785 ± 0,040** | **0,648 ± 0,035** |
| E4 yolo11n 960 | 0,731 | 0,691 | 0,712 ± 0,027 | 0,544 ± 0,046 |
| E5 yolo26n 960 no-aug | 0,631 | 0,629 | 0,663 ± 0,026 | 0,541 ± 0,032 |

  - 640 lên 960 và nano lên small: cải thiện ở cả 3 seed, kết luận vững.
  - YOLO26n so với YOLO11n: chưa phân biệt được (khoảng cách chủ yếu do E4 seed 0 dừng sớm; benchmark cho thứ tự ngược lại).
  - Tắt augmentation: mAP@0.5 giảm ở cả 3 seed, mAP@0.5:0.95 giảm ở 2/3 seed.
  - Theo lớp (E3, trung bình 3 seed): aircon_on 0,457, fan_on 0,468.
  - 📊 Hình mới: `figures/seeds_comparison_bar.png`, `figures/seeds_per_class_map50.png` (thay cho bản seed 0 trong báo cáo).

  Nhận xét theo từng cặp:
  - **E1 so với E2 (kích thước đầu vào)**: tăng từ 640 lên 960 giúp mAP@0.5:0.95 tăng 0,539 → 0,572 (+0,033), mAP@0.5 tăng nhẹ 0,688 → 0,698; (thời gian đo bằng `val` dao động giữa các lần chạy nên không dùng để so tốc độ). Lợi ích rõ nhất ở `light_off` (0,810 → 0,860) và `board_on` (0,888 → 0,995), những lớp có nhiều đối tượng nhỏ hoặc cần chi tiết.
  - **E2 so với E3 (mô hình lớn hơn)**: đây là cải thiện lớn nhất: mAP@0.5 0,698 → 0,829 (+0,131), mAP@0.5:0.95 0,572 → 0,687 (+0,115), Precision 0,638 → 0,801. Đáng chú ý ở các lớp "đang bật" khó: `aircon_on` 0,205 → 0,753, `fan_on` 0,126 → 0,528. Đổi lại số tham số tăng gần 4 lần (2,5 → 10 triệu); chi phí tốc độ xem ở phần benchmark.
  - **E2 so với E4 (YOLO26 so với YOLO11)**: mAP@0.5 tương đương (0,698 so với 0,682) nhưng YOLO26n hơn rõ ở mAP@0.5:0.95 (0,572 so với 0,491), tức là box chính xác hơn. YOLO11n có Precision cao (0,804) nhưng Recall thấp (0,663), và hội tụ sớm (best ở epoch 16, dừng ở 46). Lưu ý: trung bình 3 seed trong benchmark cho kết quả ngược lại (YOLO11n 0,598, YOLO26n 0,571).
  - **E2 so với E5 (tăng cường dữ liệu)**: bỏ augmentation làm mAP@0.5 giảm 0,698 → 0,668 và mAP@0.5:0.95 0,572 → 0,538. Mô hình E5 overfit mạnh: train box_loss giảm xuống 0,23 trong khi val cls_loss cao nhất trong 5 cấu hình (≈1,62–1,66). Với 97 ảnh train, augmentation là cần thiết.
- **Benchmark các phiên bản YOLO** (từ `BTL_benchmark_local.ipynb`, thư mục `outputs/benchmark/`), đã chạy xong 33/33 lần train:
  - Thiết lập: cùng dữ liệu, imgsz 960, tối đa 100 epoch (patience 30), cùng augmentation, 3 seed (0, 1, 2), báo cáo mean ± std. Batch 16 (nano), 8 (small), 4 (RT-DETR-l). Tốc độ đo trên trọng số seed 0, batch 1: GPU RTX 5060 Laptop FP32/FP16 (20 ảnh test), CPU và ONNX Runtime (8 ảnh).
  - 📊 Bảng benchmark: `benchmark/benchmark_table.md` (trong báo cáo là Bảng 13 và 14).

| Mô hình | mAP@0.5 | mAP@0.5:0.95 | Tham số (M) | GPU FP32 (ms) | CPU (ms) | Pareto |
|---|---|---|---|---|---|---|
| RT-DETR-l | 0,884 ± 0,035 | 0,734 ± 0,035 | 32,82 | 48,1 | 773 | có |
| YOLO11s | 0,796 ± 0,008 | 0,662 ± 0,007 | 9,43 | 15,1 | 101 | có |
| YOLO26s | 0,785 ± 0,040 | 0,648 ± 0,035 | 9,95 | 15,9 | 104 | |
| YOLO11n | 0,745 ± 0,008 | 0,598 ± 0,033 | 2,61 | 20,0 | 47 | |
| YOLO12n | 0,726 ± 0,006 | 0,591 ± 0,010 | 2,58 | 24,5 | 69 | |
| YOLOv8s | 0,711 ± 0,008 | 0,584 ± 0,017 | 11,14 | 15,3 | 109 | |
| YOLOv5n | 0,720 ± 0,035 | 0,579 ± 0,025 | 2,64 | 13,1 | 40 | có |
| YOLOv9t | 0,727 ± 0,034 | 0,576 ± 0,037 | 2,11 | 27,4 | 62 | |
| YOLO26n | 0,714 ± 0,004 | 0,571 ± 0,015 | 2,54 | 16,5 | 43 | |
| YOLOv10n | 0,711 ± 0,015 | 0,568 ± 0,018 | 2,74 | 16,9 | 43 | |
| YOLOv8n | 0,714 ± 0,005 | 0,566 ± 0,008 | 3,14 | 14,3 | 53 | |

  - Nhận xét chính:
    - RT-DETR-l chính xác nhất nhưng chậm hơn YOLO11s khoảng 3 lần trên GPU và gần 8 lần trên CPU.
    - Các bản nano chỉ chênh nhau 0,032 mAP@0.5:0.95 (0,566 đến 0,598), nhỏ hơn độ lệch giữa các seed, nên không kết luận được thế hệ mới tốt hơn.
    - Nano lên small: +0,064 (YOLO11) và +0,077 (YOLO26) mAP@0.5:0.95, rõ rệt.
    - YOLO26s seed 0 trùng E3 (0,829 / 0,687); seed 1 và 2 chỉ 0,751 và 0,775, nên E3 là lần may nhất. Trung bình 3 seed YOLO11n hơn YOLO26n, ngược với nhận xét E2 so với E4.
    - Mọi mô hình đều yếu ở aircon_on và fan_on; RT-DETR-l đạt 0,763 và 0,738, YOLO tốt nhất chỉ 0,499 và 0,468.
    - Hậu xử lý chỉ 0,9 đến 2,3 ms ở mọi mô hình, nên bỏ NMS (YOLO26n 1,47 ms) tiết kiệm không quá 1 ms.
    - FP16 chỉ giúp RT-DETR-l, YOLO11n, YOLOv8s; ONNX Runtime mặc định chậm hơn PyTorch trên CPU ở 10/11 mô hình.
    - YOLO12n train mất trung bình 62 phút, các bản nano khác 4 đến 7 phút.
    - Lần chạy đầu, RT-DETR-l seed 0 và 2 dừng giữa chừng (epoch 18 và 10) không rõ lỗi; chạy lại thì hoàn tất.
  - 📊 Hình dùng trong báo cáo: `benchmark/figures/accuracy_vs_latency.png`, `per_class_heatmap.png`, `qualitative_A5_P2_03_jpe.png`. Còn có thêm `map_bar.png`, `complexity_bar.png`, `latency_breakdown.png`, `latency_platforms.png`, `convergence.png`.
- 📊 **Đường cong huấn luyện**: `figures/training_curves.png`. Nhận xét:
  - Các cấu hình 960 hội tụ nhanh: best trên val ở epoch 16–54, sau đó early stopping dừng (E2 ở epoch 60, E3 ở 71, E4 ở 46, E5 ở 84). Riêng E1 (640) chạy đủ 100 epoch, best ở epoch 77.
  - Dấu hiệu overfitting: train box_loss tiếp tục giảm (E3: 1,59 → 0,91) trong khi val cls_loss chạm đáy ở epoch 40 (0,87) rồi tăng lại (0,98 ở epoch cuối). Rõ nhất ở E5 (không augmentation).
- 📊 **mAP@0.5 theo lớp trên tập test** (`per_class_map50_test.csv`, `figures/per_class_map50.png`):

| Lớp | E1 | E2 | **E3** | E4 | E5 |
|---|---|---|---|---|---|
| aircon_off | 0,611 | 0,623 | **0,712** | 0,673 | 0,561 |
| aircon_on | 0,167 | 0,205 | **0,753** | 0,381 | 0,283 |
| board_off | 0,995 | 0,995 | **0,995** | 0,995 | 0,995 |
| board_on | 0,888 | 0,995 | **0,995** | 0,995 | 0,870 |
| fan_off | 0,879 | 0,891 | **0,924** | 0,811 | 0,857 |
| fan_on | 0,270 | 0,126 | **0,528** | 0,150 | 0,113 |
| light_off | 0,810 | 0,860 | **0,835** | 0,690 | 0,820 |
| light_on | 0,882 | 0,891 | **0,889** | 0,759 | 0,842 |

  Lưu ý: `board_on` (4 đối tượng) và `board_off` (6 đối tượng) trên test rất ít nên AP = 0,995 không có nhiều ý nghĩa thống kê.
- 📊 **Ma trận nhầm lẫn** của mô hình tốt nhất (E3): `figures/confusion_matrix_best.png`. Các lỗi tập trung ở cặp on/off của cùng một thiết bị.
- **Phân tích lỗi** (mô hình E3, conf 0,25, IoU 0,5, trên 20 ảnh / 274 đối tượng của tập test):
  - 📊 Ảnh dự đoán tốt: `figures/error_analysis/good_*.jpg`. Các ảnh `A3_P1_04`, `A3_P1_05`, `A3_P1_08` không có lỗi nào (13, 10 và 15 đối tượng, đúng hết).
  - 📊 Ảnh dự đoán sai: `figures/error_analysis/bad_*.jpg` (`A5_P2_01`, `A5_P2_02`, `A5_P2_04`, `A5_P2_05`). Quy ước màu: xanh lá = bỏ sót, xanh dương = đúng, đỏ = sai.
    Cả 4 ảnh lỗi nhiều nhất đều thuộc phòng **A5_P2**, là phòng đông đối tượng (17–26 đối tượng/ảnh) và sáng hơn (độ sáng TB 131–155, cao nhất tập test). Ảnh `A5_P2_02` có 16 lỗi (11 FP, 4 FN, 1 nhầm lớp), `A5_P2_01` có 16 lỗi (9 FP, 4 FN, 3 nhầm lớp). Nguyên nhân (đã viết trong báo cáo mục 5.4): dãy đèn xa cuối phòng nhỏ, sát nhau, chồng lên cánh quạt → nhiều box trùng/lệch và nhầm đèn bật/tắt; điều hòa âm trần bị cắt ở mép ảnh nên bị sót.
  - 📊 `class_confusions.csv`, các cặp lớp hay bị nhầm (nhãn thật → dự đoán):

| Nhãn thật | Dự đoán thành | Số lần |
|---|---|---|
| fan_on | fan_off | 9 |
| aircon_on | aircon_off | 9 |
| light_on | light_off | 4 |
| fan_off | fan_on | 1 |

    Lỗi gần như luôn theo hướng **"đang bật" → "tắt"**. Với quạt, trong ảnh tĩnh quạt đang quay chỉ thấy cánh hơi mờ; với điều hòa, trạng thái bật chỉ thể hiện qua đèn báo nhỏ hoặc cánh đảo gió. Lớp "tắt" lại chiếm đa số trong dữ liệu train (fan_off 280 so với fan_on 62), nên mô hình thiên về đoán "tắt".
  - 📊 Recall theo lớp (`recall_by_class.csv`): `aircon_on` chỉ 0,167 (2/12), `fan_on` 0,308 (4/13); trong khi `fan_off` 0,940, `light_off` 0,909, `board_*` 1,0.
  - 📊 `recall_by_size.csv`: đối tượng nhỏ bị bỏ sót nhiều hơn rõ rệt:

| Kích thước | Số đối tượng | Recall |
|---|---|---|
| nhỏ (<6%) | 51 | 0,725 |
| vừa (6–12%) | 123 | 0,846 |
| lớn (>12%) | 100 | 0,870 |

  - 📊 `recall_by_brightness.csv` (độ sáng trung bình của cả ảnh chứa đối tượng, chia 3 nhóm đều):

| Độ sáng | Số đối tượng | Recall |
|---|---|---|
| tối | 96 | 0,885 |
| trung bình | 94 | 0,862 |
| sáng | 84 | 0,738 |

    Trái với dự đoán, ảnh **sáng** lại kém nhất. Có thể do đèn đang bật và vùng cửa sổ gây chói làm mất chi tiết, đồng thời các ảnh sáng tập trung ở phòng A5_P2 vốn khó (đông đối tượng).
  - `error_per_image.csv`: chi tiết GT/TP/FP/FN/nhầm lớp cho từng ảnh test.
- **Tốc độ**: mô hình E3 đạt **64–66 ms/ảnh ≈ 15 FPS** (hai lần đo: 65,7 và 64,1 ms) trên RTX 5060 Laptop, tính toàn bộ quá trình (đọc ảnh 4K từ ổ đĩa + tiền xử lý + suy luận + hậu xử lý), batch 1, imgsz 960. Khi ảnh đã nạp sẵn trong bộ nhớ, tiền xử lý + suy luận + hậu xử lý của YOLO26s chỉ ≈ 16 ms (benchmark). Bài toán giám sát phòng học chỉ cần khoảng 1 FPS nên dư sức chạy thời gian thực.

### 5.7. Làm giàu dữ liệu để giảm nhầm điều hòa bật → tắt
- **Nguyên nhân thật**: trên val + test (22 điều hòa bật), E3 seed 0 chỉ nhận đúng 5, **15 cái bị đoán là tắt**. Cắt riêng từng điều hòa thì thấy:
  - Dấu hiệu "bật" thật là cánh đảo gió mở (khe tối ở mép dưới) và đèn số nhiệt độ màu cam.
  - Train có 39 aircon_on: 12 máy âm trần, phần lớn còn lại là máy cũ màu kem, **chỉ 1 máy Casper trắng đang bật**. Gần như mọi máy Casper trong train đều tắt, còn trong test phần lớn điều hòa bật lại là Casper.
  - → Mô hình học lối tắt (shortcut learning, Geirhos 2020) "Casper = tắt". Không chụp thêm được nên làm giàu từ ảnh sẵn có.
- **Phương pháp** (chỉ sửa tập train, val/test giữ nguyên; `scripts/enrich_dataset.py`, seed 0):
  - **Nhân bản có biến đổi**: mỗi ảnh có thiết bị đang bật sinh thêm 2 bản: cắt 80–100% rồi phóng lại, lật ngang 0,5, tương phản ×0,8–1,2, độ sáng ±25, gamma 0,8–1,25, mờ Gauss (p 0,3), nén JPEG 60–95. Không đổi hue để giữ màu đèn số.
  - **Hoán đổi điều hòa** (copy-paste, Dwibedi 2017, Ghiasi 2021): dán crop aircon_on (từ ảnh train khác) đè lên aircon_off (xác suất 0,7 mỗi box) và đổi nhãn; làm ngược lại với ảnh có aircon_on. Khớp độ sáng, làm mềm viền, chọn crop có tỉ lệ khung gần nhất, bỏ qua nếu lệch quá ~35%.
  - Biến thể: **D0** gốc, **D1** chỉ nhân bản, **D2** chỉ hoán đổi, **D3** kết hợp. 📊 `outputs/enrich_summary_{aug,swap,full}.csv`, `figures/enrich_swap_examples.png`:

| | D0 gốc | D1 nhân bản | D2 hoán đổi | D3 kết hợp |
|---|---|---|---|---|
| Số ảnh | 97 | 205 | 169 | 275 |
| aircon_off | 69 | 145 | 134 | 213 |
| aircon_on | 39 | 106 | 116 | 175 |
| fan_on | 62 | 177 | 112 | 219 |
| board_on | 12 | 32 | 20 | 40 |

- **Tổ chức**: mỗi lần train 3 seed, siêu tham số giữ nguyên như mục 4.2. Phần 1: ablation D1/D2/D3 trên E3. Phần 2: D3 trên cả 5 cấu hình. D0 dùng lại 15 lần train cũ (đánh giá lại bằng 8.4.219, lệch ~0,001). Tổng **21 lần train mới** (`scripts/run_enriched.py`, ~4 giờ). Script tự train lại lần nào bị Ultralytics giảm batch do thiếu VRAM. Đo thêm ma trận nhầm điều hòa trên val + test (conf 0,25, IoU 0,5).
- 📊 **Ablation trên E3** (`outputs/enriched_summary.csv`; P, R, mAP, AP50 trên test; recall điều hòa trên val + test; mean ± std 3 seed):

| Dữ liệu | P | R | mAP@0.5 | mAP@0.5:0.95 | AP50 aircon_on | Recall đ.hòa bật | Recall đ.hòa tắt |
|---|---|---|---|---|---|---|---|
| D0 gốc | 0,802 | 0,743 | 0,786 ± 0,040 | 0,649 ± 0,035 | 0,459 | 0,15 ± 0,07 | 0,76 |
| D1 nhân bản | 0,726 | 0,734 | 0,774 ± 0,038 | 0,646 ± 0,031 | 0,475 | 0,33 ± 0,14 | 0,74 |
| D2 hoán đổi | 0,800 | 0,753 | 0,808 ± 0,033 | 0,673 ± 0,033 | 0,605 | 0,50 ± 0,21 | 0,78 |
| **D3 kết hợp** | **0,810** | **0,782** | **0,844 ± 0,022** | **0,703 ± 0,030** | **0,747** | **0,59 ± 0,08** | 0,78 |

- 📊 **Ma trận nhầm điều hòa E3** (`outputs/enriched_aircon.csv`, cộng dồn 3 seed: 66 lượt bật, 129 lượt tắt):

| Dữ liệu | Bật→bật | Bật→tắt | Bật→sót | Tắt→bật | Tắt→tắt | Tắt→sót |
|---|---|---|---|---|---|---|
| D0 | 10 | 45 | 11 | 1 | 98 | 30 |
| D1 | 22 | 30 | 14 | 3 | 96 | 30 |
| D2 | 33 | 19 | 14 | 2 | 101 | 26 |
| **D3** | **39** | **18** | **9** | 5 | 100 | 24 |

  - Hoán đổi (D2) đóng góp chính; nhân bản (D1) giúp một phần nhưng làm mAP chung giảm nhẹ và AP50 fan_on giảm (0,468 → 0,344).
  - D3 tốt nhất mọi chỉ số, std của recall điều hòa bật giảm (0,21 → 0,08).
  - Cái giá: tắt → bật tăng 1 → 5/129 (cảnh báo thừa, nhẹ hơn bỏ sót).
- 📊 **D0 → D3 trên 5 cấu hình** (`figures/enriched_comparison.png`):

| Cấu hình | mAP@0.5 | mAP@0.5:0.95 | Recall đ.hòa bật | Recall đ.hòa tắt |
|---|---|---|---|---|
| E1 yolo26n 640 | 0,685 → 0,714 | 0,534 → 0,570 | 0,26 → 0,24 | 0,48 → 0,64 |
| E2 yolo26n 960 | 0,721 → 0,771 | 0,584 → 0,635 | 0,30 → 0,32 | 0,56 → 0,72 |
| **E3 yolo26s 960** | **0,786 → 0,844** | **0,649 → 0,703** | **0,15 → 0,59** | 0,76 → 0,78 |
| E4 yolo11n 960 | 0,713 → 0,767 | 0,545 → 0,625 | 0,27 → 0,29 | 0,62 → 0,74 |
| E5 no-aug | 0,664 → 0,694 | 0,543 → 0,577 | 0,11 → 0,15 | 0,52 → 0,50 |

  - mAP tăng ở cả 5 cấu hình (+0,03 đến +0,06), nhưng **chỉ E3 sửa được lỗi điều hòa bật**. Nano: AP50 aircon_on có tăng (E2 0,264 → 0,495; E4 0,336 → 0,482) nhưng độ tin cậy thấp nên ở conf 0,25 vẫn sót. Giả thuyết: nano thiếu dung lượng để học chi tiết nhỏ (chưa kiểm chứng).
  - fan_on vẫn yếu ở mọi biến thể (E3 D3: 0,494).
- **Chọn mô hình cho app** (`outputs/enriched_aircon_raw.csv`, `enriched_raw.csv`):

| Mô hình E3 | mAP@0.5 test | mAP@0.5:0.95 test | Recall đ.hòa bật | Bật→tắt | Tắt→bật |
|---|---|---|---|---|---|
| D0 seed 0 (bản đầu) | 0,830 | 0,688 | 0,23 | 15/22 | 1/43 |
| **D3 seed 0 (đang dùng)** | **0,864** | **0,730** | **0,64** | **4/22** | 1/43 |
| D3 seed 1 | 0,847 | 0,708 | 0,64 | 6/22 | 2/43 |
| D3 seed 2 | 0,820 | 0,670 | 0,50 | 8/22 | 2/43 |

  Chọn dựa trên cả test (val ba seed gần như bằng nhau: 0,655 / 0,657 / 0,658), nên số riêng của seed 0 lạc quan; so sánh phương pháp phải dùng trung bình 3 seed.
- **Hạn chế thí nghiệm**: test chỉ 12 điều hòa bật (val + test 22); ma trận nhầm có tính val (tập chọn epoch); số ảnh train các biến thể khác nhau (205/169/275); ảnh hoán đổi là ảnh ghép, đôi khi dán máy âm trần vào chỗ máy treo tường.

## 6. Hệ thống cảnh báo thiết bị quên tắt
- 📊 **Kiến trúc**: `report/assets/system.png` (vẽ bằng `report/assets/figs_extra.py`). App Android → (Wi-Fi nội bộ hoặc Cloudflare Quick Tunnel) → server FastAPI trên laptop GPU → PostgreSQL 16 (Docker) + Telegram Bot API. Xử lý trên server để dùng chung một mô hình YOLO26s trên GPU.
- **Lịch học giả lập** (`python -m app.server.seed`, seed cố định; ghi rõ "giả lập" trên mọi trang web):
  - Tòa A2–A9: 3/5/7 tầng, 5–6 phòng/tầng, mã `301-A5`. Tòa hành chính T15: 15 tầng, 3–4 phòng ban/tầng. Tổng 9 tòa, 261 phòng.
  - 5 ca/ngày, thứ 2–7: 07:00–09:25, 09:35–12:00, 12:55–15:20, 15:30–17:55, 18:00–20:25; xác suất có lớp 0,65 (ban ngày), 0,35 (tối). 18 tuần từ 07/09/2026 → **66.888 ca**.
  - T15 làm việc giờ hành chính: thứ 2–6, 07:30–11:30 và 13:30–17:00.
  - Ràng buộc `EXCLUDE USING gist` chặn hai ca trùng giờ cùng phòng.
- **Quy tắc cảnh báo**:
  - Phòng học "đang dùng" từ 15 phút trước đến 15 phút sau mỗi ca; phòng ban theo giờ hành chính.
  - Cảnh báo khi có ≥ 1 thiết bị bật và phòng không trong thời gian sử dụng.
  - Chống gửi lặp 30 phút cho cùng phòng + cùng tập loại thiết bị; chỉ tính các cảnh báo đã gửi Telegram thành công.
  - Tin Telegram (sendPhoto): ảnh đã vẽ khung, phòng, thiết bị bật, công suất, lý do, link chi tiết.
  - `DEMO_MODE=true` cho phép app gửi giờ giả lập (vd. 22:00) để trình diễn.
- **Xử lý video**: ~3 khung/giây, tối đa 15 giây đầu; YOLO + ByteTrack (Zhang 2022); bỏ track < 3 khung; loại và trạng thái theo đa số, hòa thì chọn "bật". Thử nghiệm nhận biết quạt quay bằng chuyển động (`FAN_MOTION`) đang tắt vì chưa có video quạt quay thật để chọn ngưỡng (`scripts/eval_fan_motion.py`).
- **App Android** (Kotlin, Jetpack Compose, CameraX, OkHttp): 4 màn hình: chọn phòng (thẻ lịch hiện tại), chụp (ảnh / video ≤ 15 giây không ghi âm / thư viện, từ chối video > 15 giây), kết quả (4 kết luận: đã gửi / đã ghi nhận không gửi lại / cần cảnh báo nhưng chưa gửi được / không cần), cài đặt (địa chỉ server tự thêm http/https, MSSV, giờ giả lập).
- **Web**: `/alerts` lịch sử cảnh báo, `/rooms/<id>` lịch tuần của phòng, `/docs` tài liệu API.
- **Kiểm thử**: server **81 test** pytest (7 test chạy mô hình thật trên GPU), app **27 unit test**; chạy thử đầu cuối: phòng có lớp không cảnh báo, phòng trống cảnh báo + Telegram nhận tin, gửi lại không gửi lần hai; app đã cài trên điện thoại thật và gửi báo cáo tới server.

## 7. Kết luận và hướng phát triển
- Đối chiếu từng mục tiêu ở mục 1:
  1. mAP@0.5 ≥ 0,8: **đạt**. Dữ liệu gốc chỉ đạt ở seed 0 (0,829), trung bình 0,786; sau làm giàu, E3 đạt **0,844 ± 0,022** và cả 3 seed đều > 0,8. RT-DETR-l (dữ liệu gốc) cũng đạt (0,884). Nano chưa đạt.
  2. Đánh giá trên phòng chưa thấy: **đạt**, tập test gồm 3 phòng (A2_P1, A3_P1, A5_P2) không xuất hiện trong train/val.
  3. App demo có cảnh báo: **đạt** (ảnh, video, webcam; thống kê công suất; cảnh báo phòng không người).
  4. Hệ thống cảnh báo: **đạt ở mức chạy đầu cuối**; chưa thử với lịch thật và chưa chạy lâu dài.
- **Những gì đã hoàn thành**: bộ dữ liệu, cách chia tập không rò rỉ, 5 thực nghiệm, benchmark các phiên bản YOLO, phân tích lỗi, tìm nguyên nhân lỗi điều hòa và làm giàu dữ liệu (21 lần train), app demo, hệ thống cảnh báo (server, lịch học, app Android, Telegram).
- **Hạn chế**:
  - Dữ liệu nhỏ (139 ảnh) và mất cân bằng (`board_on` chỉ có 19 đối tượng).
  - Tập test chỉ gồm 3 phòng (20 ảnh), nên chênh lệch nhỏ giữa các cấu hình có thể do ngẫu nhiên.
  - fan_on vẫn yếu (AP50 0,494 sau làm giàu); recall điều hòa bật 0,59, còn ~40% bị sót hoặc nhầm.
  - Cải thiện điều hòa dựa trên ảnh ghép và chỉ rõ với YOLO26s.
  - Chưa có ảnh ban đêm / camera cố định. Lịch học giả lập; server chạy trên laptop, chưa có đăng nhập.
- **Hướng phát triển cụ thể**:
  - Thu thêm ảnh thật `fan_on`, `aircon_on` (nhất là máy Casper) và `board_on`, ưu tiên phòng mới.
  - Thu video quạt quay để đánh giá và chọn ngưỡng cho `FAN_MOTION`.
  - Kết nối lịch học thật; đăng nhập bằng tài khoản trường (email `@lms.utc.edu.vn` là Microsoft 365 → dùng đăng nhập Microsoft).
  - Thêm phát hiện người (lớp `person` của COCO) để biết phòng còn người ngoài giờ học.
  - Thử RT-DETR-l kết hợp dữ liệu làm giàu; triển khai trên Jetson với ONNX/TensorRT.

---

## Phần cuối
- **Tài liệu tham khảo** (gợi ý, kiểm tra lại thông tin trước khi nộp):
  1. J. Redmon et al., "You Only Look Once: Unified, Real-Time Object Detection", CVPR 2016.
  2. S. Ren et al., "Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks", NeurIPS 2015.
  3. T.-Y. Lin et al., "Microsoft COCO: Common Objects in Context", ECCV 2014.
  4. M. Everingham et al., "The PASCAL Visual Object Classes (VOC) Challenge", IJCV 2010 (định nghĩa mAP@0.5).
  5. Ultralytics, YOLO26 Documentation – https://docs.ultralytics.com/models/yolo26/
  6. Ultralytics, YOLO11 Documentation – https://docs.ultralytics.com/models/yolo11/ (tương tự cho YOLOv5/v8/v9/v10/12 trong mục Models)
  6b. A. Wang et al., "YOLOv10: Real-Time End-to-End Object Detection", NeurIPS 2024 (thiết kế không dùng NMS).
  6c. C.-Y. Wang et al., "YOLOv9: Learning What You Want to Learn Using Programmable Gradient Information", ECCV 2024.
  6d. Y. Zhao et al., "DETRs Beat YOLOs on Real-time Object Detection" (RT-DETR), CVPR 2024.
  7. Roboflow – https://roboflow.com
  8. A. Abid et al., "Gradio: Hassle-Free Sharing and Testing of ML Models in the Wild", arXiv:1906.02569, 2019.
  9. R. Geirhos et al., "Shortcut learning in deep neural networks", Nature Machine Intelligence, 2020.
  10. D. Dwibedi, I. Misra, M. Hebert, "Cut, Paste and Learn: Surprisingly Easy Synthesis for Instance Detection", ICCV 2017.
  11. G. Ghiasi et al., "Simple Copy-Paste is a Strong Data Augmentation Method for Instance Segmentation", CVPR 2021.
  12. Y. Zhang et al., "ByteTrack: Multi-Object Tracking by Associating Every Detection Box", ECCV 2022.
  13. FastAPI – https://fastapi.tiangolo.com; PostgreSQL 16 – https://www.postgresql.org/docs/16/; Telegram Bot API – https://core.telegram.org/bots/api
  (Danh sách đầy đủ, đánh số theo thứ tự trích dẫn [1]–[25], nằm trong báo cáo Word.)
- **Phân công công việc**: bảng gồm thành viên × (thu thập/gán nhãn, huấn luyện/thực nghiệm, phân tích, app demo, **hệ thống cảnh báo**, viết báo cáo). **[ĐIỀN]**
- **Phụ lục**:
  - Hướng dẫn chạy (copy từ `README.md`); hệ thống cảnh báo: `app/server/README.md` (`run_server.bat`, `run_tunnel.bat`, build/cài APK, checklist chạy thử).
  - Thí nghiệm làm giàu: `scripts/enrich_dataset.py` rồi `scripts/run_enriched.py`.
  - Link GitHub: https://github.com/Wangamrt/Classroom-device-state-yolo
  - Cấu hình đầy đủ: file `outputs/runs/<cấu hình>/args.yaml`.
  - Kết quả bổ sung: PR curve, F1 curve trong `outputs/test_eval/<cấu hình>/`.

---

## ✅ Checklist trước khi nộp
- [x] Chạy notebook trên **GPU** (log hiện `CUDA:0 (NVIDIA GeForce RTX 5060 Laptop GPU, 8151MiB)`)
- [ ] Điền đủ các chỗ [ĐIỀN] (còn: trang bìa – khoa/viện, giảng viên, họ tên + MSSV 3 thành viên; bảng phân công)
- [x] Thí nghiệm làm giàu dữ liệu: 21 lần train, bảng ablation + ma trận nhầm điều hòa (mục 5.7)
- [x] Mô tả hệ thống cảnh báo (chương 6) và ghi rõ lịch học là giả lập
- [ ] Bật Docker rồi chạy lại toàn bộ test server: `.venv\Scripts\python -m pytest`
- [x] Có ít nhất 1 kết quả định lượng trong phần Tóm tắt
- [x] Ghi rõ "mAP@0.5" và cách tính
- [x] Có cả ảnh dự đoán đúng **và** sai (`figures/error_analysis/`)
- [x] Giải thích cách chia tập theo phòng để tránh rò rỉ dữ liệu
- [x] Chụp màn hình app demo (`report/assets/app_*.png`)
- [ ] Trích dẫn nguồn cho mọi hình không do nhóm tự làm
