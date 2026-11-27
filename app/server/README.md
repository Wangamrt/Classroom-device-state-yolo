# App Android và server cảnh báo thiết bị quên tắt

Sinh viên chụp ảnh hoặc quay video phòng học bằng app Android. Server nhận diện thiết bị bằng mô hình E3 (`models/best.pt`) và tra lịch học. Nếu phòng không có ca học mà vẫn còn thiết bị bật, server gửi cảnh báo Telegram cho người quản lý.

```
App Android ──HTTP──> FastAPI (laptop, GPU) ──> PostgreSQL (Docker): phòng, lịch học, cảnh báo
                              │                └─> Telegram Bot API
                              └─> trang web /alerts: lịch sử cảnh báo
```

**Dữ liệu lịch học là giả lập**, không phải lịch thật của trường. Script `python -m app.server.seed` sinh dữ liệu cho:
- tòa A2–A9 (3, 5 hoặc 7 tầng, 5–6 phòng mỗi tầng, mã phòng kiểu `301-A5`);
- tòa 15 tầng hành chính `T15` (giờ hành chính thứ 2 đến thứ 6, 7:30–11:30 và 13:30–17:00);
- 5 ca học mỗi ngày từ thứ 2 đến thứ 7, học kỳ từ 07/09/2026 đến 10/01/2027.

## 1. Cài đặt (một lần)

1. Chạy `setup_env.bat` ở thư mục gốc. Script cài cả thư viện của server (`requirements-server.txt`).
2. Cài và mở **Docker Desktop**.
3. Sao chép `.env.example` thành `.env` rồi sửa theo mục 2 và 3 bên dưới.

## 2. Telegram

1. Trên Telegram, nhắn cho **@BotFather** lệnh `/newbot`, đặt tên rồi lưu lại token (dạng `123456:ABC...`).
2. Người quản lý mở bot vừa tạo và bấm **Start**. Muốn gửi vào nhóm thì thêm bot vào nhóm và nhắn một tin trong nhóm.
3. Mở `https://api.telegram.org/bot<TOKEN>/getUpdates` trên trình duyệt và tìm `"chat":{"id": ...}`. Đó là `chat_id`; id của nhóm là số âm.
4. Điền vào `.env`:
   ```
   TELEGRAM_BOT_TOKEN=123456:ABC...
   TELEGRAM_CHAT_ID=987654321
   PUBLIC_BASE_URL=http://<IP laptop>:8000
   ```
Nếu để trống token, server vẫn chạy và vẫn lưu cảnh báo, chỉ không gửi tin. Trang web hiển thị trạng thái "Chưa cấu hình Telegram".

## 3. Chạy server

```
run_server.bat
```
Script lần lượt:
1. bật PostgreSQL trong Docker (bỏ qua nếu `DATABASE_URL` trỏ tới Neon);
2. nạp lịch giả lập nếu DB còn trống;
3. mở trang http://127.0.0.1:8000/alerts;
4. chạy server ở cổng 8000.

Lần nhận diện đầu tiên mất vài giây vì server phải nạp mô hình.

**Chế độ demo:** đặt `DEMO_MODE=true` trong `.env`. App sẽ hiện ô "Giờ giả lập" trong Cài đặt. Đặt ví dụ `2026-11-26T22:00` để tạo tình huống phòng trống bất kỳ lúc nào. Khi `DEMO_MODE=false`, server luôn dùng giờ thật và bỏ qua giờ do app gửi.

**Điện thoại kết nối tới laptop:**
1. Cho điện thoại và laptop dùng chung một mạng Wi-Fi.
2. Tìm IP của laptop: chạy `ipconfig`, xem dòng `IPv4 Address` của Wi-Fi, ví dụ `192.168.1.10`.
3. Mở cổng 8000 trên Windows Firewall bằng PowerShell chạy quyền Administrator:
   ```
   netsh advfirewall firewall add rule name="DeviceWatch 8000" dir=in action=allow protocol=TCP localport=8000
   ```
4. Nếu mạng trường chặn kết nối giữa các thiết bị, hoặc điện thoại không dùng chung Wi-Fi: giữ `run_server.bat` đang chạy, rồi chạy `run_tunnel.bat` ở cửa sổ khác. Script chạy Cloudflare Quick Tunnel trong Docker (không cần cài cloudflared hay tài khoản Cloudflare) và in ra link `https://....trycloudflare.com`. Nhập link đó vào app ở **Cài đặt → Địa chỉ server**. Link đổi mỗi lần chạy lại tunnel. Tắt tunnel: `docker compose --profile tunnel stop tunnel`.

**DB trên Neon và web giám sát trên Vercel:** xem [`docs/DEPLOY_WEB.md`](../../docs/DEPLOY_WEB.md). Server dùng `DATABASE_URL` của Neon (dán nguyên chuỗi `postgresql://…` cũng được) và `DASHBOARD_URL` để link trong tin Telegram mở trang web. Mỗi báo cáo lưu thêm một ảnh thu nhỏ vào bảng `report_images`. Lỗi khi lưu ảnh chỉ ghi log, không chặn cảnh báo Telegram.

Các trang web: http://localhost:8000/alerts (lịch sử cảnh báo), `/rooms/<id>` (lịch của phòng), `/docs` (tài liệu API).

## 4. App Android

**Build APK** (cần JDK 17 trở lên và Android SDK; đặt `sdk.dir` trong `app/android/local.properties`):
```
cd app\android
gradlew assembleDebug
```
File APK tạo ra là `app\android\app\build\outputs\apk\debug\app-debug.apk`. Để cài, chép file sang điện thoại rồi mở (cho phép "cài từ nguồn không xác định"), hoặc cắm USB và chạy `adb install -r app-debug.apk`.

**Dùng app:**
1. Vào **Cài đặt**, nhập địa chỉ server, ví dụ `http://192.168.1.10:8000`. Có thể nhập MSSV người báo cáo.
2. Chọn tòa nhà và phòng. Thẻ phía trên cho biết lịch hiện tại của phòng.
3. Bấm **Chụp / quay thiết bị**. Chọn chế độ Ảnh hoặc Video (tối đa 15 giây, tự dừng khi đủ 15 giây; có thể lia máy chậm qua phòng), hoặc chọn từ Thư viện. Video trong thư viện dài hơn 15 giây sẽ bị từ chối kèm thông báo.
4. Màn kết quả hiện ảnh đã vẽ khung, bảng thiết bị bật/tắt, công suất ước tính và một trong các kết luận:
   - "Đã gửi cảnh báo cho quản lý";
   - "Đã ghi nhận (vừa cảnh báo gần đây)";
   - "Không cần cảnh báo".

## 5. Quy tắc cảnh báo

- **Phòng học:** coi là "đang có lớp" từ 15 phút trước giờ vào tới 15 phút sau giờ ra của mỗi ca (`GRACE_MINUTES`).
- **Phòng ban T15:** coi là "đang làm việc" trong giờ hành chính.
- **Cảnh báo** khi có ít nhất một thiết bị đang bật mà phòng không trong thời gian sử dụng.
- **Chống spam:** cùng một phòng, cùng các thiết bị đang bật, trong 30 phút (`COOLDOWN_MINUTES`) thì chỉ lưu lịch sử, không gửi Telegram lần nữa.
- **Video:** server lấy khoảng 3 khung mỗi giây và theo dõi từng thiết bị qua các khung (ByteTrack). Mỗi thiết bị chỉ được đếm một lần; trạng thái bật/tắt lấy theo đa số phiếu.

## 6. Kiểm thử

```
.venv\Scripts\python -m pytest              # toàn bộ test server (cần Docker đang chạy)
.venv\Scripts\python -m pytest -m "not gpu" # bỏ các test chạy mô hình YOLO thật
cd app\android && gradlew testDebugUnitTest  # unit test app Android
```

**Checklist khi chạy thử trên điện thoại thật:**
- [ ] Chụp một phòng đang có lớp (hoặc đặt giờ giả lập trong ca): app báo "Không cần cảnh báo", không có tin Telegram.
- [ ] Đặt giờ giả lập 22:00 rồi chụp: Telegram nhận được ảnh kèm tên phòng và thiết bị đang bật.
- [ ] Chụp lại ngay: app báo "Đã ghi nhận", Telegram không nhận thêm tin.
- [ ] Quay video 10 giây lia qua phòng: số thiết bị hợp lý, không bị nhân lên.
- [ ] Chụp ảnh dọc: khung vẽ đúng vị trí thiết bị.
- [ ] Tắt server rồi gửi: app báo "Không kết nối được server…".
