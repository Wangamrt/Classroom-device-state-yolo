# Thiết kế: App Android báo thiết bị điện quên tắt trong phòng học

Ngày: 26/11/2026. Trạng thái: chờ duyệt.

## 1. Mục đích

Đây là phần ứng dụng của BTL Thị giác máy tính. Mô hình đã có (E3: YOLO26s, ảnh 960, `models/best.pt`, mAP@0.5 = 0,785 ± 0,040 trên phòng chưa thấy) được đưa vào một hệ thống dùng thật:

1. Sinh viên mở app Android, chọn phòng, rồi chụp ảnh hoặc quay video ngắn các thiết bị trong phòng.
2. Server nhận diện thiết bị và trạng thái bật/tắt.
3. Nếu còn thiết bị đang bật mà lúc đó phòng không có ca học (hoặc ngoài giờ hành chính với tòa hành chính), server gửi cảnh báo qua Telegram cho người quản lý và lưu vào lịch sử.

Phần chấm điểm của môn là thị giác máy tính: nhận diện trên ảnh, gộp kết quả trên video, và (thử nghiệm) nhận biết quạt quay từ chuyển động. Phần còn lại (lịch học, thông báo) chỉ cần đủ để demo chạy đúng.

## 2. Mục tiêu, không làm, không được xảy ra

**Mục tiêu**
- App Android (Kotlin) chụp ảnh và quay video, gửi lên server, hiển thị ảnh đã vẽ khung, danh sách thiết bị bật/tắt và kết luận có cảnh báo hay không.
- Server FastAPI dùng đúng `models/best.pt` và cùng cách tiền xử lý (imgsz 960) như trong báo cáo.
- Cơ sở dữ liệu PostgreSQL chứa lịch học giả lập của các tòa A2 đến A9 và tòa 15 tầng.
- Gửi cảnh báo Telegram kèm ảnh, tên phòng, thiết bị đang bật, giờ chụp và lý do (không có ca học).
- Trang web đơn giản do server phục vụ, xem lịch sử cảnh báo và lịch của từng phòng.
- Chế độ demo: chỉnh "giờ giả lập" để tạo được tình huống phòng trống bất kỳ lúc nào khi trình bày.

**Không làm**
- Không có tài khoản, đăng nhập hay phân quyền cho người quản lý (đã chọn phương án a: chỉ Telegram).
- Không chạy mô hình trên điện thoại (đã chọn cách A: suy luận trên server).
- Không train lại mô hình, không thu thêm dữ liệu trong phạm vi này.
- Không dùng lịch học thật của trường. Dữ liệu là giả lập và được ghi rõ như vậy.
- Không phát hành lên Google Play. App cài bằng file APK.
- Chưa cập nhật báo cáo BTL. Việc này làm riêng sau khi app chạy được.

**Không được xảy ra**
- Báo động giả khi phòng đang có lớp. Kiểm tra lịch phải chạy trước khi gửi.
- Spam Telegram: một phòng bị chụp nhiều lần liên tiếp không được tạo ra hàng loạt tin nhắn.
- Gọi dữ liệu giả lập là "lịch của trường" ở bất kỳ đâu (app, web, báo cáo).
- Đếm một thiết bị nhiều lần khi quay video lia qua phòng.

## 3. Ràng buộc

- Máy phát triển: Windows 11, GPU RTX 5060 Laptop, Python 3.12 với `.venv` đã có torch 2.11 (CUDA 12.8) và ultralytics 8.4.219, Java 21, Docker Desktop. **Chưa có Android SDK**, phải cài thêm (Android Studio hoặc command-line tools).
- Server chạy trực tiếp trong `.venv` trên laptop để dùng GPU. Chỉ PostgreSQL chạy trong Docker (GPU trong Docker trên Windows phức tạp, không cần thiết).
- Khi demo, điện thoại và laptop dùng chung Wi-Fi. Server lắng nghe `0.0.0.0:8000`. Nếu mạng trường chặn kết nối giữa các thiết bị thì dùng tunnel (cloudflared) làm phương án dự phòng.
- Múi giờ: `Asia/Ho_Chi_Minh`.
- Không đưa token Telegram lên git. Token để trong `.env`, có `.env.example` mẫu.

## 4. Các phương án đã cân nhắc

| Phương án | Ưu điểm | Nhược điểm | Kết luận |
|---|---|---|---|
| **A. Suy luận trên server** | Dùng đúng mô hình đã đánh giá; xử lý video và chuyển động bằng Python/GPU; app đơn giản | Điện thoại cần kết nối được tới server | **Đã chọn** |
| B. Suy luận trên điện thoại (TFLite) | Không cần mạng khi nhận diện | Phải đánh giá lại sau khi chuyển đổi; YOLO26s 960 chậm trên điện thoại; video khó; vẫn cần server cho lịch và Telegram | Loại |
| C. Kết hợp cả hai | Xem trước ngay trên máy | Gấp đôi công sức, không thêm giá trị cho BTL | Loại |

Cơ sở dữ liệu: **PostgreSQL** thay vì NoSQL. Dữ liệu có cấu trúc và liên kết chặt (tòa, tầng, phòng, ca học, cảnh báo). Truy vấn chính là "phòng X lúc T có lớp không", tức truy vấn theo khoảng thời gian. PostgreSQL chặn được việc xếp trùng lịch bằng ràng buộc `EXCLUDE` trên `tstzrange`. Dữ liệu nhỏ, nên lợi thế của NoSQL không áp dụng.

App: **Kotlin, Jetpack Compose, CameraX**. Chỉ làm cho Android nên không cần Flutter.

## 5. Thiết kế

### 5.1. Kiến trúc

```
[App Android] --HTTP multipart--> [FastAPI server (.venv, GPU)]
                                     |-- Ultralytics YOLO (models/best.pt)
                                     |-- PostgreSQL (Docker): phòng, lịch, cảnh báo
                                     |-- Telegram Bot API (sendPhoto)
                                     '-- Trang web lịch sử (HTML do server render)
```

Thư mục trong repo:
```
app/
├── gradio_app.py       (giữ nguyên)
├── examples/
├── server/             backend FastAPI
│   ├── main.py, api/, services/ (detect, video, schedule, alert, telegram), db/
│   ├── seed/           script sinh dữ liệu lịch giả lập
│   ├── templates/      trang web lịch sử
│   └── tests/
└── android/            project Gradle Kotlin
docker-compose.yml      (thư mục gốc) PostgreSQL
.env.example
```

### 5.2. Dữ liệu giả lập

**Tòa nhà**
- A2, A3, A4, A5, A6, A7, A8, A9 là tòa giảng đường. Số tầng chọn trong {3, 5, 7}, gán cố định theo seed. Mỗi tầng có 5 hoặc 6 phòng.
- Tòa 15 tầng (mã `T15`) là tòa hành chính: phòng ban (Phòng Đào tạo, Phòng Công tác sinh viên, ...), không xếp ca học, chỉ có giờ hành chính.

**Mã phòng:** `<tầng><số thứ tự 2 chữ số>-<tòa>`, ví dụ `301-A5` hoặc `1203-T15`.

**Ca học (giả lập, kèm chú thích trên web và app)**

| Ca | Giờ |
|---|---|
| 1 | 07:00–09:25 |
| 2 | 09:35–12:00 |
| 3 | 12:55–15:20 |
| 4 | 15:30–17:55 |
| 5 | 18:00–20:25 |

- **Giờ hành chính của T15:** thứ 2 đến thứ 6, 07:30–11:30 và 13:30–17:00.
- **Học kỳ giả lập:** 18 tuần, từ 07/09/2026 đến 10/01/2027. Lịch thứ 2 đến thứ 7 lặp theo tuần. Tỉ lệ ca có lớp khoảng 55–65%; ca tối ít lớp hơn. Lịch được sinh thành các buổi học cụ thể có thời điểm bắt đầu và kết thúc, khoảng 60 nghìn dòng.
- **Môn học** lấy từ một danh sách tên môn chung chung. Mã lớp và giảng viên là mã giả (ví dụ `GV017`), **không dùng tên người thật**.
- Script seed chạy lại vẫn ra đúng bộ dữ liệu đó (seed cố định) và xóa dữ liệu cũ trước khi ghi.

**Bảng trong PostgreSQL (tối thiểu)**
- `buildings(code, name, kind ∈ {lecture, admin}, floors)`
- `rooms(id, code, building_code, floor, kind ∈ {classroom, office})`
- `class_sessions(id, room_id, course_name, class_code, lecturer_code, period(tstzrange))`, ràng buộc `EXCLUDE USING gist (room_id WITH =, period WITH &&)`
- `office_hours(building_code, weekday, start_time, end_time)`
- `reports(id, room_id, captured_at, media_type, reporter_note, result_json, annotated_image_path)`: mọi lần gửi
- `alerts(id, report_id, room_id, devices_on_json, reason, telegram_status, created_at)`

### 5.3. Quy tắc quyết định cảnh báo

Khi nhận một lần gửi cho phòng R tại thời điểm T (giờ thật, hoặc giờ giả lập ở chế độ demo):

1. Nhận diện, ra số thiết bị đang bật theo loại (aircon, board, fan, light).
2. Nếu không có thiết bị nào bật thì không cảnh báo.
3. **Phòng học:** "đang có lớp" nếu T nằm trong một buổi học của R, tính rộng thêm 15 phút trước giờ bắt đầu và 15 phút sau giờ kết thúc. Nếu đang có lớp thì không cảnh báo.
4. **Phòng ban T15:** "trong giờ làm việc" nếu T nằm trong giờ hành chính. Nếu đang trong giờ thì không cảnh báo.
5. Ngược lại thì tạo cảnh báo. **Chống spam:** nếu phòng R đã có cảnh báo trong 30 phút gần nhất với cùng tập thiết bị đang bật, chỉ lưu vào lịch sử, không gửi Telegram lần nữa.

Hai khoảng 15 phút và 30 phút là cấu hình, đặt trong `.env`.

### 5.4. Nhận diện ảnh

- Gọi `model.predict(imgsz=960, conf=0.25)`, giống app Gradio và báo cáo.
- Trả về danh sách box, đếm theo lớp, ảnh đã vẽ khung (JPEG), thời gian xử lý.
- Công suất ước tính dùng chung bảng `DEVICES` với `app/gradio_app.py`. Bảng này được đưa vào một module dùng chung để tránh hai nơi khai báo lệch nhau.

### 5.5. Video

- App quay tối đa 15 giây rồi gửi file.
- Server lấy mẫu khoảng 3 khung/giây, chạy `model.track(..., persist=True)` (ByteTrack có sẵn trong Ultralytics) để gán ID cho từng thiết bị qua các khung.
- **Đếm thiết bị:** mỗi ID là một thiết bị. Loại thiết bị lấy theo đa số phiếu. Trạng thái bật/tắt lấy theo đa số phiếu trên các khung có ID đó. ID xuất hiện dưới 3 khung bị bỏ để lọc nhiễu. Cách này giải quyết việc đếm lặp khi lia máy.
- Kết quả gửi về app gồm số thiết bị đã gộp và một ảnh đại diện (khung có nhiều thiết bị nhất, đã vẽ khung) để gửi kèm Telegram.
- **Thử nghiệm, làm sau khi phần chính chạy được:** nhận biết quạt quay. Với mỗi track quạt, so độ chênh lệch giữa hai khung liên tiếp bên trong box với vùng viền quanh box để trừ chuyển động của tay cầm máy. Tỉ số vượt ngưỡng thì coi là quạt quay, ghi đè kết quả `fan_off` của mô hình. Phải đánh giá trên vài video tự quay (có và không bật quạt) trước khi bật mặc định. Nếu không ổn định thì để tắt và ghi nhận trong báo cáo như một hướng thử.

### 5.6. API

| Phương thức | Đường dẫn | Việc |
|---|---|---|
| GET | `/api/buildings` | danh sách tòa |
| GET | `/api/buildings/{code}/rooms` | danh sách phòng theo tầng |
| GET | `/api/rooms/{id}/status?at=` | đang có lớp không, ca hiện tại/kế tiếp |
| POST | `/api/reports` | multipart: `room_id`, `file` (ảnh hoặc video), `note` tùy chọn, `at` tùy chọn (chỉ dùng khi bật chế độ demo). Trả về kết quả nhận diện, quyết định cảnh báo, URL ảnh đã vẽ khung |
| GET | `/api/reports/{id}/image` | ảnh đã vẽ khung |
| GET | `/` , `/alerts`, `/rooms/{id}` | trang web: lịch sử cảnh báo, lịch của phòng |

- Bật/tắt chế độ demo bằng `DEMO_MODE=true` trong `.env`. Khi tắt, tham số `at` bị bỏ qua và server luôn dùng giờ thật.
- Giới hạn file: ảnh tối đa 15 MB, video tối đa 60 MB.

### 5.7. App Android

- Kotlin, Jetpack Compose, CameraX (chụp ảnh và quay video), OkHttp/Retrofit. `minSdk` 26.
- **Các màn hình**
  1. **Chọn phòng:** chọn tòa, rồi chọn phòng (nhóm theo tầng). Hiện trạng thái lịch của phòng ngay lúc đó.
  2. **Chụp/Quay:** nút chụp ảnh, nút quay (tối đa 15 giây), hoặc chọn từ thư viện.
  3. **Kết quả:** ảnh đã vẽ khung, bảng thiết bị bật/tắt và công suất ước tính, kết luận ("Đã gửi cảnh báo cho quản lý", "Phòng đang có lớp, không cảnh báo", "Tất cả đã tắt").
  4. **Cài đặt:** địa chỉ server, ghi chú người báo cáo (MSSV, tùy chọn), giờ giả lập (chỉ hiện khi server báo đang ở chế độ demo).
- Cho phép HTTP thường (không HTTPS) với địa chỉ do người dùng nhập, qua `network_security_config`, vì server chạy trong mạng LAN.
- Không lưu dữ liệu nhạy cảm trên máy. Chỉ lưu địa chỉ server và ghi chú (DataStore).

### 5.8. Telegram

- Người quản lý tạo bot qua BotFather, lấy `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID` (cá nhân hoặc nhóm), điền vào `.env`.
- Server gọi `sendPhoto` với ảnh đã vẽ khung và chú thích tiếng Việt: phòng, thời điểm, thiết bị đang bật, công suất ước tính, lý do, link xem chi tiết trên trang web.
- Nếu chưa cấu hình token, server chỉ ghi cảnh báo vào DB với `telegram_status = "not_configured"` và vẫn chạy bình thường.
- Gửi Telegram lỗi thì không làm hỏng request của app. Lỗi được ghi vào `telegram_status`.

### 5.9. Kiểm thử

- `pytest` cho phần logic: quy tắc cảnh báo (rìa 15 phút, giờ hành chính, chống spam), gộp kết quả video (đa số phiếu, lọc track ngắn), seed (không trùng lịch, số tầng/phòng đúng khoảng).
- Test API dùng PostgreSQL thật trong Docker, database test riêng, vì `EXCLUDE`/`tstzrange` là tính năng riêng của PostgreSQL.
- Test nhận diện: chạy trên `app/examples/` và một ảnh test đã biết kết quả (A2_P1_01: 1 aircon_on, 2 aircon_off, 6 fan_off, 2 light_off).
- App Android: build được APK debug và một lượt chạy thử thủ công trên điện thoại thật (danh sách kiểm tra trong README).

## 6. Quyết định đã chốt với người dùng

- Phía quản lý chỉ dùng Telegram, kèm trang web lịch sử (phương án a).
- PostgreSQL.
- Suy luận trên server (cách A).
- Android viết bằng Kotlin.
- Dữ liệu lịch là giả lập; tòa A2 đến A9 có 3, 5 hoặc 7 tầng, mỗi tầng 5–6 phòng; tòa 15 tầng là tòa hành chính.
- Hỗ trợ cả chụp ảnh và quay video.

## 7. Quyết định của Claude (người dùng có thể sửa)

- Giờ các ca học (bảng 5.2), học kỳ 18 tuần, tỉ lệ ca có lớp 55–65%, giờ hành chính T15.
- Mã phòng `301-A5`, mã tòa hành chính `T15`.
- Rìa 15 phút quanh ca học, chống spam 30 phút.
- Sinh viên chọn phòng thủ công từ danh sách (ảnh không cho biết phòng nào).
- Video tối đa 15 giây, lấy mẫu 3 khung/giây, gộp bằng tracking và đa số phiếu.
- Nhận biết quạt quay bằng chuyển động là thử nghiệm, không bắt buộc.
- Trang web lịch sử không có đăng nhập; chỉ dùng trong LAN khi demo.
- Server chạy trong `.venv`, chỉ PostgreSQL chạy trong Docker.
- Thư mục `app/server/` và `app/android/`.

## 8. Để người làm tự quyết

- Cấu trúc module chi tiết trong server và app, tên hàm, thư viện phụ nhỏ.
- Giao diện cụ thể của các màn hình (miễn đủ thông tin ở 5.7).
- Có dùng Alembic hay chỉ một file SQL khởi tạo (dữ liệu được seed lại được, nên một file SQL là đủ).
- Ngưỡng cụ thể cho thử nghiệm quạt quay.
