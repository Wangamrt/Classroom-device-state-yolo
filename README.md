# Classroom-device-state-yolo

Bài tập lớn học phần **Thị giác máy tính**, Trường Đại học Giao thông Vận tải: phát hiện trạng thái bật/tắt của thiết bị điện trong phòng học bằng YOLO, và hệ thống cảnh báo thiết bị quên tắt.

Từ ảnh chụp phòng học, mô hình phát hiện 4 loại thiết bị (điều hòa, bảng chiếu, quạt trần, đèn) cùng trạng thái bật hoặc tắt, tổng cộng 8 lớp. Dự án gồm ba phần:

1. **Thực nghiệm mô hình.** Bộ dữ liệu tự chụp, chia tập theo phòng, so sánh 5 cấu hình YOLO, benchmark 11 mô hình, và làm giàu dữ liệu để giảm nhầm điều hòa bật thành tắt.
2. **App demo Gradio.** Nhận ảnh, video hoặc webcam, đếm thiết bị đang bật và ước tính công suất.
3. **Hệ thống cảnh báo.** Sinh viên chụp hoặc quay phòng học bằng app Android. Server nhận diện thiết bị và tra lịch học; nếu phòng không có ca học mà thiết bị vẫn bật, server gửi cảnh báo qua Telegram cho người quản lý.

Báo cáo đầy đủ: [`report/BAO_CAO_BTL.docx`](report/BAO_CAO_BTL.docx). Dàn ý có số liệu: [`report/BAO_CAO_DAN_Y.md`](report/BAO_CAO_DAN_Y.md).

## Kết quả chính

Bộ dữ liệu do nhóm tự chụp và gán nhãn: 139 ảnh, 1.565 đối tượng, 18 phòng ở 5 tòa nhà. Dữ liệu được **chia theo phòng**, nên tập test gồm 3 phòng không xuất hiện khi huấn luyện. Nếu chia ngẫu nhiên, mAP@0.5 trên test cao hơn 0,158 do rò rỉ dữ liệu. Mọi con số dưới đây là trung bình ± độ lệch chuẩn của 3 seed, đo trên tập test.

| Cấu hình | Dữ liệu gốc mAP@0.5 | Dữ liệu làm giàu mAP@0.5 | Recall điều hòa bật (gốc → làm giàu) |
|---|---|---|---|
| E1 YOLO26n, ảnh 640 | 0,685 ± 0,010 | 0,714 ± 0,016 | 0,26 → 0,24 |
| E2 YOLO26n, ảnh 960 | 0,721 ± 0,030 | 0,771 ± 0,002 | 0,30 → 0,32 |
| **E3 YOLO26s, ảnh 960** | 0,786 ± 0,040 | **0,844 ± 0,022** | **0,15 → 0,59** |
| E4 YOLO11n, ảnh 960 | 0,713 ± 0,026 | 0,767 ± 0,014 | 0,27 → 0,29 |
| E5 YOLO26n, ảnh 960, không augment | 0,664 ± 0,025 | 0,694 ± 0,015 | 0,11 → 0,15 |

- **Nguyên nhân lỗi điều hòa.** Gần như mọi máy Casper trong tập train đều đang tắt, nên mô hình học được quy tắc sai "máy Casper thì tắt".
- **Cách làm giàu.** Chỉ tập train được làm giàu, theo hai cách: nhân bản có biến đổi những ảnh có thiết bị đang bật, và hoán đổi điều hòa bật/tắt giữa các ảnh.
- **Hiệu quả.** mAP tăng ở cả 5 cấu hình, nhưng lỗi điều hòa bật chỉ được sửa rõ ở YOLO26s. Chi tiết ở mục 5.7 của báo cáo.
- **Benchmark 11 mô hình** (dữ liệu gốc): RT-DETR-l đạt cao nhất (mAP@0.5 = 0,884) nhưng chậm hơn YOLO26s khoảng 3 lần trên GPU. Xem mục 5.6 và `outputs/benchmark/`.
- **Mô hình dùng trong cả hai app** (`models/best.pt`): E3 YOLO26s 960, train trên dữ liệu làm giàu, seed 0.
- **Hạn chế còn lại.** Quạt đang quay vẫn khó nhận ra trong ảnh tĩnh (AP50 của fan_on khoảng 0,49).

## Cấu trúc thư mục

```
├── app/
│   ├── gradio_app.py        App demo Gradio: ảnh, video, webcam
│   ├── devices.py           Bảng thiết bị và công suất ước tính (dùng chung cho app demo và server)
│   ├── server/              Server cảnh báo: FastAPI, PostgreSQL, Telegram, trang web /alerts (xem app/server/README.md)
│   ├── android/             App Android: Kotlin, Jetpack Compose, CameraX
│   └── examples/            Ảnh mẫu (thuộc tập test)
├── web/                     Web giám sát cảnh báo (Next.js, deploy Vercel, đọc DB Neon). Xem docs/DEPLOY_WEB.md
├── .github/workflows/       CI (test server + build web), deploy web lên Vercel, khởi tạo DB Neon
├── data/
│   └── PAKODQ_FNB.v4i.yolo26.zip   Bộ dữ liệu gốc (export Roboflow, nhãn YOLO). Các thư mục giải nén,
│                                    chia tập và làm giàu đều tạo lại được, không đưa lên git
├── models/
│   ├── best.pt              Mô hình dùng cho app (E3 + dữ liệu làm giàu D3, seed 0)
│   └── pretrained/          Trọng số COCO tự tải khi train (không đưa lên git)
├── notebooks/
│   ├── BTL_thuc_nghiem_local.ipynb   Thống kê dữ liệu, train 5 cấu hình, phân tích lỗi, thí nghiệm rò rỉ
│   ├── BTL_benchmark_local.ipynb     Benchmark 11 mô hình: độ chính xác, tốc độ GPU/CPU/ONNX
│   ├── *_executed.ipynb              Bản đã chạy, giữ nguyên output
│   └── BTL_thuc_nghiem.ipynb, BTL_benchmark.ipynb   Bản cho Google Colab
├── scripts/
│   ├── split_by_room.py     Chia train/val/test theo phòng
│   ├── run_seeds.py         Lặp lại 5 cấu hình với seed 1 và 2
│   ├── enrich_dataset.py    Làm giàu tập train: 3 biến thể aug / swap / full
│   ├── run_enriched.py      Train 21 lần trên dữ liệu làm giàu, đánh giá, lập bảng so sánh
│   └── eval_fan_motion.py   Đánh giá thử nghiệm nhận biết quạt quay từ video
├── outputs/                 Bảng CSV, hình, kết quả từng lần train (không có trọng số)
│   ├── runs/, runs_seeds/   5 cấu hình × 3 seed trên dữ liệu gốc
│   ├── runs_enriched/       21 lần train trên dữ liệu làm giàu
│   ├── benchmark/           Benchmark 11 mô hình
│   └── enriched_*.csv       Kết quả thí nghiệm làm giàu dữ liệu
├── report/
│   ├── BAO_CAO_BTL.docx     Báo cáo (dựng tự động, xem mục "Dựng lại báo cáo")
│   ├── BAO_CAO_DAN_Y.md     Dàn ý có số liệu
│   └── assets/              Script dựng báo cáo, sơ đồ, ảnh chụp app
├── docs/                    Mẫu báo cáo học phần, hướng dẫn bàn giao, thiết kế và kế hoạch của hệ thống cảnh báo
├── docker-compose.yml       PostgreSQL cho server; Cloudflare Tunnel (profile "tunnel")
├── setup_env.bat            Tạo .venv và cài thư viện
├── run_app.bat              Chạy app demo Gradio
├── run_server.bat           Chạy server cảnh báo
└── run_tunnel.bat           Đưa server ra Internet bằng Cloudflare Quick Tunnel
```

## Cài đặt (Windows)

Cần Python 3.10 đến 3.12. GPU NVIDIA là tùy chọn: app vẫn chạy được trên CPU, nhưng train và benchmark cần GPU.

Chạy `setup_env.bat` một lần. Script tạo `.venv` và cài toàn bộ thư viện cho thực nghiệm, app demo và server, mất khoảng 5 đến 10 phút.

## Chạy app demo Gradio

Chạy `run_app.bat`, rồi mở http://127.0.0.1:7860. Lệnh tương đương:
```
.venv\Scripts\python app\gradio_app.py --weights models\best.pt --imgsz 960
```

## Chạy hệ thống cảnh báo

1. Cài và mở **Docker Desktop**.
2. Sao chép `.env.example` thành `.env`, rồi điền `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID`. Nếu để trống, server vẫn chạy và lưu cảnh báo, chỉ không gửi Telegram.
3. Chạy `run_server.bat`. Script bật PostgreSQL, nạp lịch học giả lập ở lần chạy đầu, rồi chạy server ở cổng 8000. Lịch sử cảnh báo xem tại http://127.0.0.1:8000/alerts.
4. Nếu điện thoại không dùng chung Wi-Fi với laptop, hoặc mạng trường chặn kết nối giữa các thiết bị: chạy thêm `run_tunnel.bat` và dùng link `https://….trycloudflare.com` mà script in ra.
5. Build app Android. Cần JDK 17 trở lên và Android SDK; khai báo `sdk.dir` trong `app/android/local.properties`.
   ```
   cd app\android
   gradlew assembleDebug
   ```
   Cài file `app\android\app\build\outputs\apk\debug\app-debug.apk` lên điện thoại. Mở app, vào **Cài đặt** và nhập địa chỉ server, ví dụ `http://192.168.1.10:8000` hoặc link tunnel.

**Hướng dẫn chạy và test từng bước (laptop, điện thoại, web):** [`docs/HUONG_DAN_CHAY.md`](docs/HUONG_DAN_CHAY.md).

**Web giám sát trên Vercel (tùy chọn).** Đặt DB lên Neon, rồi deploy thư mục `web/` lên Vercel để người quản lý xem lịch sử cảnh báo kèm ảnh từ bất kỳ đâu, kể cả khi laptop tắt. Server YOLO vẫn chạy trên laptop và Telegram vẫn gửi như cũ. Push lên `main` thì GitHub Actions tự deploy. Hướng dẫn từng bước: [`docs/DEPLOY_WEB.md`](docs/DEPLOY_WEB.md).

Để demo tình huống phòng trống bất kỳ lúc nào: đặt `DEMO_MODE=true` trong `.env`, rồi trong app chọn **Cài đặt → "22:00 hôm nay"**.

**Lịch học là dữ liệu giả lập**, không phải lịch thật của trường: 9 tòa nhà, 261 phòng, 66.888 ca học, học kỳ bắt đầu từ 07/09/2026. Hướng dẫn đầy đủ gồm cách tạo bot Telegram, mở cổng tường lửa, quy tắc cảnh báo và checklist chạy thử: [`app/server/README.md`](app/server/README.md).

## Chạy lại thực nghiệm

Cần GPU. Thời gian dưới đây đo trên RTX 5060 Laptop 8 GB.

```
:: 5 cấu hình (seed 0), phân tích lỗi, thí nghiệm rò rỉ; notebook tự giải nén và chia tập theo phòng
.venv\Scripts\python -m jupyter nbconvert --to notebook --execute notebooks\BTL_thuc_nghiem_local.ipynb --output BTL_thuc_nghiem_local_executed.ipynb --ExecutePreprocessor.timeout=-1

:: seed 1 và 2 cho 5 cấu hình (khoảng 50 phút)
.venv\Scripts\python scripts\run_seeds.py

:: làm giàu dữ liệu: tạo data\dataset_enriched_{aug,swap,full}\ (cần data\dataset_split\ từ bước trên)
.venv\Scripts\python scripts\enrich_dataset.py

:: train 21 lần trên dữ liệu làm giàu rồi đánh giá (khoảng 4 giờ); thêm --eval để chỉ đánh giá lại
.venv\Scripts\python scripts\run_enriched.py
```

- Nếu chưa chạy notebook, có thể tự tạo `data\dataset_split\`:
  ```
  powershell Expand-Archive data\PAKODQ_FNB.v4i.yolo26.zip data\raw_v4
  .venv\Scripts\python scripts\split_by_room.py --src data\raw_v4 --dst data\dataset_split
  ```
- **Benchmark** chạy bằng `notebooks\BTL_benchmark_local.ipynb`, mất khoảng 7 giờ.
- **Chạy tiếp sau khi bị ngắt:** mọi script và notebook đều tự bỏ qua những lần train đã xong.
- **Không chạy song song việc nặng GPU khi đang train:** nếu thiếu bộ nhớ, Ultralytics tự giảm batch và kết quả sẽ không còn so sánh được. Riêng `run_enriched.py` tự phát hiện trường hợp này và train lại.

## Kiểm thử

```
.venv\Scripts\python -m pytest              :: 81 test server (cần Docker đang chạy)
.venv\Scripts\python -m pytest -m "not gpu" :: bỏ 7 test chạy mô hình YOLO thật
cd app\android && gradlew testDebugUnitTest :: 22 unit test app Android
```

## Dựng lại báo cáo

Báo cáo Word được sinh từ `report/assets/build_report.py`, với số liệu đọc trực tiếp từ `outputs/`. Cần Microsoft Word, dùng để cập nhật mục lục và xuất PDF. Lệnh chạy trong Git Bash:
```
sh report/assets/render.sh
```
Lưu ý: lệnh này **ghi đè** `report/BAO_CAO_BTL.docx`. Những gì sửa tay trong Word (ví dụ thông tin trang bìa) cần được đưa vào `build_report.py`, nếu không sẽ mất khi dựng lại.

## Chạy trên Google Colab

1. Upload thư mục repo lên Google Drive thành `MyDrive/BTL/` (tối thiểu cần `data/`, `scripts/`, `app/`).
2. Mở `notebooks/BTL_thuc_nghiem.ipynb` hoặc `notebooks/BTL_benchmark.ipynb` bằng Colab, chọn GPU (Runtime → Change runtime type) rồi Run all.
3. Kết quả được ghi vào `MyDrive/BTL/outputs/`. Nếu Colab ngắt giữa chừng, chỉ cần chạy lại.

## Thêm dữ liệu

Đặt tên ảnh theo quy ước `<Tòa>_<Phòng>_<STT>`, ví dụ `A6_P2_01.jpg`, để `scripts/split_by_room.py` nhận ra phòng. Công suất từng loại thiết bị dùng để ước tính điện năng được khai báo trong `DEVICES` ở `app/devices.py`, dùng chung cho app demo và server cảnh báo.
