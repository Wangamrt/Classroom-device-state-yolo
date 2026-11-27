# Hướng dẫn chạy và test toàn bộ hệ thống

Hệ thống có 4 phần. Chỉ cần làm lần lượt theo thứ tự dưới đây.

```
[1] App Android ──ảnh/video──► [2] Server YOLO trên laptop ──► Telegram
                                        │ ghi
                                        ▼
                                 [3] DB Neon ◄──đọc── [4] Web giám sát trên Vercel
```

| Phần | Chạy ở đâu | Ai làm | Làm mấy lần |
|---|---|---|---|
| Neon, Vercel, GitHub secrets | Trên cloud | Người setup | Một lần, theo [`DEPLOY_WEB.md`](DEPLOY_WEB.md) |
| Server YOLO | Laptop có GPU, Windows | Người demo | Mỗi buổi chạy |
| App Android | Điện thoại | Người test | Cài một lần, tải lại khi có bản mới |
| Web giám sát | Trình duyệt bất kỳ | Người quản lý | Mở link là dùng |

Không dùng cloud cũng chạy được: bỏ qua phần Neon và Vercel. Khi đó DB nằm trong Docker trên laptop, và lịch sử cảnh báo xem ở `http://127.0.0.1:8000/alerts`.

---

## A. Cài đặt lần đầu trên laptop

Cần có: Windows, Python 3.10–3.12, Git, **Docker Desktop** (dùng cho tunnel, và cho DB nếu không dùng Neon). Có GPU NVIDIA thì nhận diện nhanh hơn; không có thì server tự chạy bằng CPU.

1. Lấy mã nguồn:
   ```
   git clone https://github.com/Wangamrt/classroom-device-state-yolo.git
   cd classroom-device-state-yolo
   ```
2. Chạy `setup_env.bat`. Lần đầu mất khoảng 5–10 phút.
3. Sao chép `.env.example` thành `.env`, rồi sửa các dòng sau:

   | Biến | Điền gì |
   |---|---|
   | `DATABASE_URL` | Connection string Neon (dán nguyên `postgresql://…`). Không dùng Neon thì giữ nguyên dòng mặc định. |
   | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Lấy theo mục 2 của [`app/server/README.md`](../app/server/README.md). Để trống thì không gửi Telegram. |
   | `DASHBOARD_URL` | Link web Vercel, ví dụ `https://xxx.vercel.app`. Link "Chi tiết" trong tin Telegram sẽ mở trang này. |
   | `DEMO_MODE` | Đặt `true` khi test, để app gửi được "giờ giả lập". |

   File `.env` chứa mật khẩu và token. **Không commit, không gửi cho người khác.**

## B. Mỗi lần chạy

1. Mở **Docker Desktop** (bắt buộc nếu dùng DB local hoặc tunnel).
2. Chạy `run_server.bat` và để cửa sổ đó mở suốt buổi.
   - Lần đầu, server nạp lịch học giả lập vào DB.
   - Trang `http://127.0.0.1:8000/alerts` tự mở ra. Thấy trang này là server đã chạy.
   - Lần nhận diện đầu tiên chậm vài giây, vì server phải nạp mô hình.
3. Cho điện thoại kết nối tới laptop, chọn **một** trong hai cách:
   - **Cùng Wi-Fi:** chạy `ipconfig` để lấy IPv4 của laptop, ví dụ `192.168.1.10`. Địa chỉ server là `http://192.168.1.10:8000`. Lần đầu cần mở cổng tường lửa bằng PowerShell chạy quyền Admin:
     ```
     netsh advfirewall firewall add rule name="DeviceWatch 8000" dir=in action=allow protocol=TCP localport=8000
     ```
   - **Khác mạng, hoặc mạng trường chặn:** chạy thêm `run_tunnel.bat` ở cửa sổ thứ hai, rồi copy link `https://….trycloudflare.com` mà nó in ra. **Link đổi mỗi lần chạy tunnel**, nên phải nhập lại vào app.
4. Tắt máy: đóng cửa sổ `run_server.bat`. Tắt tunnel bằng `docker compose --profile tunnel stop tunnel`.

## C. Cài app trên điện thoại

1. Trên điện thoại, mở `https://github.com/Wangamrt/classroom-device-state-yolo/releases/tag/apk-latest` và tải file `DeviceWatch-….apk`.
   - Không thấy Release này: vào tab **Actions → Android APK**, chọn lần chạy mới nhất có dấu ✓, rồi tải ở mục **Artifacts**. File tải về là zip, cần giải nén.
2. Mở file APK. Nếu Android hỏi, cho phép **Cài ứng dụng không rõ nguồn gốc**.
   - Nếu báo "Ứng dụng xung đột" hoặc "chưa được cài đặt": gỡ bản cũ rồi cài lại. Lỗi này xảy ra khi chưa cấu hình khóa ký cố định, xem [`DEPLOY_WEB.md`](DEPLOY_WEB.md), mục "APK tự build".
3. Mở app, vào **Cài đặt → Địa chỉ server**, rồi nhập địa chỉ đã lấy ở bước B.3.
4. Cấp quyền Camera khi app hỏi.

## D. Kịch bản test (khoảng 5 phút)

Chuẩn bị: `DEMO_MODE=true` trong `.env`, server đang chạy, app đã nhập địa chỉ server.

| # | Thao tác | Kết quả đúng |
|---|---|---|
| 1 | Vào **Cài đặt → Lưu và kết nối** | Hiện dòng "Đã kết nối server (chế độ demo)". Nếu báo lỗi, xem mục E. |
| 2 | Bấm **"22:00 hôm nay"** rồi lưu. Chọn tòa nhà và phòng, bấm **Chụp / quay thiết bị**, rồi chụp chỗ có đèn hoặc quạt đang bật | Màn kết quả có ảnh đã vẽ khung, bảng thiết bị bật/tắt và công suất ước tính, kèm dòng đỏ **"Đã gửi cảnh báo cho quản lý"**. |
| 3 | Xem Telegram | Có tin cảnh báo kèm link "Chi tiết". |
| 4 | Mở web Vercel (hoặc `/alerts` trên laptop) | Cảnh báo mới hiện ở đầu danh sách trong vòng 15 giây. Bấm vào xem được ảnh. |
| 5 | Bấm **Chụp lại** cho đúng phòng đó | Hiện **"Đã ghi nhận (vừa cảnh báo gần đây, không gửi lại)"**, không có tin Telegram mới (chống spam 30 phút). |
| 6 | Trong Cài đặt bấm **Dùng giờ thật**, rồi chụp một phòng đang ghi "Đang sử dụng" | Hiện **"Không cần cảnh báo"**. |
| 7 | Quay video ngắn (dưới 60 MB) | Kết quả giống như với ảnh. |
| 8 | Tắt laptop, mở lại web Vercel | Lịch sử vẫn còn, vì web đọc từ Neon. |

Bước 2 hiện "Cần cảnh báo nhưng chưa gửi được Telegram": kiểm tra token và chat id trong `.env`. App và web đều hiện lý do cụ thể.

## E. Lỗi thường gặp

| Triệu chứng | Cách xử lý |
|---|---|
| `run_server.bat` báo "Khong khoi dong duoc PostgreSQL" | Docker Desktop chưa mở. Nếu dùng Neon mà vẫn thấy lỗi này, kiểm tra `DATABASE_URL` trong `.env`. |
| App báo không kết nối được server | Mở địa chỉ đó bằng trình duyệt **trên điện thoại**. Không mở được nghĩa là sai IP, chưa mở tường lửa, hoặc khác mạng: chuyển sang dùng tunnel. |
| Dùng tunnel thì hôm trước chạy, hôm sau lỗi | Link trycloudflare đã đổi. Chạy lại `run_tunnel.bat` và nhập link mới vào app. |
| Ảnh "22:00 hôm nay" vẫn không ra cảnh báo | `DEMO_MODE` chưa là `true`, hoặc chưa chạy lại server sau khi sửa `.env`. |
| Web Vercel trống hoặc không có cảnh báo mới | Server laptop chưa ghi vào Neon. Kiểm tra `DATABASE_URL` rồi chạy lại `run_server.bat`. Mở `<link-vercel>/api/health`, phải thấy `"ok":true`. |
| Web báo sai mật khẩu | Dùng `DASHBOARD_PASSWORD` đã đặt trên Vercel. Sửa biến xong phải **Redeploy** thì mới có hiệu lực. |
| Màn kết quả có bảng thiết bị nhưng không có ảnh | Mạng chập chờn khi tải ảnh. Báo cáo và Telegram vẫn đã xử lý, mở web để xem ảnh. |
| Quạt đang quay bị nhận là tắt | Hạn chế đã biết của mô hình với ảnh tĩnh. Thử quay video và bật `FAN_MOTION=true` (thử nghiệm). |

## F. Khi sửa code

- Push lên `main` thì GitHub Actions tự chạy:
  - **CI:** test server, build web.
  - **Deploy web:** cập nhật bản trên Vercel (khi có sửa trong `web/`).
  - **Android APK:** build lại APK và cập nhật `apk-latest` (khi có sửa trong `app/android/`).
- Laptop lấy code mới bằng `git pull`, rồi chạy lại `run_server.bat`. Nếu `requirements*.txt` có thay đổi thì chạy lại `setup_env.bat` trước.
- Chạy test server trên laptop: `docker compose up -d db`, rồi `.venv\Scripts\python -m pytest -q -m "not gpu"`.
