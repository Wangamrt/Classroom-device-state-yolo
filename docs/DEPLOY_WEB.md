# Đưa web giám sát lên Vercel, DB lên Neon

Mô hình sau khi setup:

```
App Android ──ảnh/video──► Server FastAPI + YOLO (laptop, có GPU) ──► Telegram (không đổi)
                                     │ ghi
                                     ▼
                              PostgreSQL trên Neon ◄──đọc── Web giám sát (Next.js trên Vercel)
```

- Server YOLO **vẫn chạy trên laptop** như cũ (Vercel không chạy được model YOLO). Chỉ đổi chỗ lưu DB từ Docker sang Neon.
- Web giám sát đọc thẳng DB Neon, nên **vẫn xem được lịch sử cảnh báo khi laptop tắt**.
- Telegram **không bị ảnh hưởng**: server vẫn gửi tin như trước. Nếu điền `DASHBOARD_URL`, link "Chi tiết" trong tin nhắn sẽ mở trang web trên Vercel thay vì trang trên laptop.
- Ảnh kết quả (đã vẽ khung, thu nhỏ còn cạnh dài 1280 px, khoảng 100–200 KB/ảnh) được lưu thêm vào bảng `report_images` để web hiển thị. Gói Neon miễn phí có 0,5 GB, đủ cho vài nghìn báo cáo. Đặt `STORE_IMAGES_IN_DB=false` nếu không cần ảnh trên web.

Người setup dùng **tài khoản Neon và Vercel của mình**. Không cần sửa code.

---

## Bước 1. Tạo DB trên Neon

1. Vào <https://console.neon.tech>, tạo project mới. Chọn region **AWS Asia Pacific (Singapore)** cho gần Việt Nam. Postgres 16 hoặc 17 đều được.
2. Bấm **Connect**, bật **Connection pooling**, rồi copy connection string. Chuỗi có dạng:
   ```
   postgresql://neondb_owner:xxxx@ep-abc-123-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```
   Gọi chuỗi này là **NEON_URL**. Giữ bí mật, không commit lên git.

## Bước 2. Tạo bảng và nạp lịch học

Chọn **một** trong hai cách.

**Cách A, qua GitHub Actions (không cần cài gì):**
1. Vào repo GitHub → **Settings → Secrets and variables → Actions → New repository secret**, tạo `NEON_DATABASE_URL` = NEON_URL.
2. Vào tab **Actions → Setup DB (Neon) → Run workflow**, giữ `mode = init`, rồi bấm Run.
   - `init` chỉ nạp khi DB còn trống, nên chạy lại cũng không mất dữ liệu.
   - `reset` xóa hết rồi nạp lại. Phải gõ `XOA-HET-DU-LIEU` vào ô confirm thì mới chạy.

**Cách B, trên laptop đã cài môi trường:** sửa `DATABASE_URL` trong `.env` như ở Bước 3, rồi chạy:
```
.venv\Scripts\python -m app.server.seed --if-empty
```

## Bước 3. Cho server trên laptop ghi vào Neon

Sửa file `.env` ở thư mục gốc repo:

```
DATABASE_URL=<NEON_URL>             # dán nguyên chuỗi, server tự đổi sang driver psycopg
DASHBOARD_URL=https://<ten-project>.vercel.app   # điền sau Bước 4
```

Giữ nguyên `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID`. Khi `DATABASE_URL` trỏ tới Neon, `run_server.bat` tự bỏ qua bước bật Docker Postgres. Docker chỉ còn cần cho `run_tunnel.bat`.

> Dữ liệu cũ trong Postgres Docker (lịch sử cảnh báo trên laptop) **không tự chuyển sang Neon**. Muốn chuyển thì dùng `pg_dump`/`pg_restore`. Với bài tập lớn, nạp lại lịch giả lập là đủ.

`TEST_DATABASE_URL` vẫn để Postgres Docker local, vì test sẽ xóa và tạo lại bảng. **Không trỏ `TEST_DATABASE_URL` vào Neon.**

## Bước 4. Tạo project Vercel

1. Vào <https://vercel.com/new>, chọn **Import** repo GitHub này.
2. **Root Directory**: chọn `web`. Framework sẽ tự nhận là Next.js.
3. Mục **Environment Variables**, thêm:

   | Tên | Giá trị |
   |---|---|
   | `DATABASE_URL` | NEON_URL (dạng `postgresql://…`, nên dùng host có `-pooler`) |
   | `DASHBOARD_PASSWORD` | mật khẩu đăng nhập web, dùng chung cho người quản lý |
   | `AUTH_SECRET` | chuỗi ngẫu nhiên dài, tạo bằng `openssl rand -hex 32` |

4. Bấm **Deploy**. Mở `https://<ten-project>.vercel.app/api/health`. Thấy `{"ok":true,"db":"ok"}` là web đã nối được DB.
5. Quay lại Bước 3 để điền `DASHBOARD_URL`, rồi chạy lại `run_server.bat`.

> File `web/vercel.json` đã tắt deploy tự động theo Git của Vercel (`git.deploymentEnabled: false`), để chỉ GitHub Actions deploy và tránh deploy hai lần. Lần deploy đầu ở bước 4 bấm tay vẫn chạy bình thường. Nếu muốn dùng deploy tự động của Vercel thay cho Actions, xóa file đó và **không** tạo các secret `VERCEL_*` ở Bước 5.

## Bước 5. Bật CD: push lên `main` là web tự cập nhật

Workflow `.github/workflows/deploy-web.yml` cần 3 secret. Tạo chúng ở **GitHub → Settings → Secrets and variables → Actions**:

| Secret | Lấy ở đâu |
|---|---|
| `VERCEL_TOKEN` | <https://vercel.com/account/tokens> → Create Token |
| `VERCEL_ORG_ID` | Vercel → Team/Account **Settings → General → Team ID** (tài khoản cá nhân: User ID ở Account Settings) |
| `VERCEL_PROJECT_ID` | Project → **Settings → General → Project ID** |

Mẹo: chạy `npx vercel link` trong thư mục `web` thì file `web/.vercel/project.json` có sẵn cả `orgId` lẫn `projectId`. Thư mục `.vercel` đã nằm trong `.gitignore`.

Sau khi có secret:
- Push lên `main` mà có sửa trong `web/` → deploy **Production**, sau đó gọi `/api/health` để kiểm tra.
- Mở Pull Request sửa `web/` → deploy **Preview**. Link nằm ở trang tóm tắt của job.
- Chạy tay: **Actions → Deploy web (Vercel) → Run workflow**.
- Chưa có secret thì job chỉ in thông báo rồi bỏ qua, không báo đỏ.

Workflow `ci.yml` luôn chạy trên mọi push và PR: test server (Postgres trong GitHub Actions, không cần GPU), cùng với lint, typecheck và build web. Workflow `android.yml` build APK, xem mục bên dưới.

## Tùy chọn: user chỉ đọc cho web

Web chỉ đọc DB (`SELECT`). Để an toàn hơn, chạy SQL sau trong **Neon → SQL Editor** rồi dùng connection string của user `dashboard_ro` làm `DATABASE_URL` trên Vercel:

```sql
CREATE ROLE dashboard_ro WITH LOGIN PASSWORD 'doi-mat-khau-dai';
GRANT CONNECT ON DATABASE neondb TO dashboard_ro;
GRANT USAGE ON SCHEMA public TO dashboard_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO dashboard_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public GRANT SELECT ON TABLES TO dashboard_ro;
```

## App Android kết nối thế nào

App **vẫn gửi ảnh và video tới server trên laptop**, không gửi tới Vercel. Phần này giữ nguyên:

- **Cùng Wi-Fi:** nhập `http://<IP-laptop>:8000` ở màn Cài đặt (xem `app/server/README.md` về mở cổng tường lửa).
- **Qua Internet:** chạy `run_tunnel.bat`, rồi dán link `https://….trycloudflare.com` vào app. Link Quick Tunnel **đổi mỗi lần chạy**. Muốn link cố định thì dùng Cloudflare Named Tunnel, cần một domain đã thêm vào Cloudflare: `cloudflared tunnel create devicewatch` → trỏ `api.<domain>` tới `http://localhost:8000` → nhập `https://api.<domain>` vào app một lần là xong.
- Nếu báo cáo đã gửi thành công mà tải ảnh kết quả bị lỗi, app vẫn hiện kết quả, chỉ thiếu ảnh. Cảnh báo Telegram vẫn được gửi.

## APK tự build (workflow `android.yml`)

Mỗi lần push có sửa trong `app/android/`, GitHub Actions sẽ chạy unit test rồi build APK:

- **Tải APK:** vào tab **Actions → Android APK →** chọn lần chạy → mục **Artifacts**. Cách này phải đăng nhập GitHub và tải về dạng zip.
- **Tải thẳng trên điện thoại:** sau mỗi push lên `main`, APK được đăng ở **Releases → apk-latest** (`https://github.com/<owner>/<repo>/releases/tag/apk-latest`). Mở link trên điện thoại, tải file `.apk`, rồi cho phép "Cài ứng dụng không rõ nguồn gốc".
- **Bản có số phiên bản:** `git tag v1.0 && git push origin v1.0` sẽ tạo một Release riêng kèm APK.
- Chạy tay: **Actions → Android APK → Run workflow**.

**Cài bản mới đè lên bản cũ (nên làm):** APK phải luôn được ký bằng cùng một khóa. Tạo khóa **một lần** trên máy có JDK:

```
keytool -genkeypair -v -keystore devicewatch.jks -alias devicewatch -keyalg RSA -keysize 2048 -validity 10000
```

Sau đó tạo các secret sau trên GitHub (Settings → Secrets and variables → Actions):

| Secret | Giá trị |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | nội dung file `.jks` ở dạng base64. Windows PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("devicewatch.jks")) \| Set-Clipboard` |
| `ANDROID_KEYSTORE_PASSWORD` | mật khẩu keystore |
| `ANDROID_KEY_ALIAS` | `devicewatch` |
| `ANDROID_KEY_PASSWORD` | mật khẩu khóa (bỏ trống thì dùng mật khẩu keystore) |

**Không commit file `.jks` lên git**, và cất file này cẩn thận. Nếu không tạo các secret này, mỗi lần build sẽ ký bằng một khóa khác, nên phải gỡ app cũ trước khi cài bản mới.

**Điền sẵn địa chỉ server:** vào Settings → Secrets and variables → Actions → tab **Variables**, tạo `DEFAULT_SERVER_URL`, ví dụ `https://api.<domain>` (Named Tunnel) hoặc `http://192.168.1.10:8000`. App mới cài sẽ dùng sẵn địa chỉ này, người dùng vẫn sửa được trong Cài đặt. Nếu không điền thì mặc định là `http://192.168.1.10:8000`.

## Gỡ lỗi nhanh

| Triệu chứng | Kiểm tra |
|---|---|
| `/api/health` trả 503 | `DATABASE_URL` trên Vercel sai, hoặc chưa chạy Bước 2. Xem Vercel → Logs. |
| Web vào được nhưng không có cảnh báo | Server laptop vẫn đang ghi vào Postgres Docker: kiểm tra `DATABASE_URL` trong `.env` rồi chạy lại `run_server.bat`. |
| Web không có ảnh | Báo cáo tạo trước khi nâng cấp, hoặc `STORE_IMAGES_IN_DB=false`. |
| Link Telegram vẫn mở laptop | Chưa điền `DASHBOARD_URL`, hoặc chưa khởi động lại server. |
| Request đầu tiên chậm vài giây | Neon tự ngủ khi rảnh và cần thời gian khởi động lại. Đây là bình thường. |
