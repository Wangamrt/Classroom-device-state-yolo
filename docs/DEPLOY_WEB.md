# Đưa web giám sát lên Vercel, DB lên Neon

Tài liệu này hướng dẫn từng bước, cho người chưa dùng Neon hay Vercel bao giờ. Làm lần đầu mất khoảng 20–30 phút. Không cần sửa code.

## Mục lục

0. [Hiểu trước khi làm](#0-hiểu-trước-khi-làm)
1. [Tạo database trên Neon](#bước-1-tạo-database-trên-neon)
2. [Cho server trên laptop dùng Neon](#bước-2-cho-server-trên-laptop-dùng-neon)
3. [Tạo bảng và nạp lịch học](#bước-3-tạo-bảng-và-nạp-lịch-học)
4. [Đưa web lên Vercel](#bước-4-đưa-web-lên-vercel)
5. [Nối Telegram với web](#bước-5-nối-telegram-với-web)
6. [Tự động deploy khi push code (tùy chọn)](#bước-6-tự-động-deploy-khi-push-code-tùy-chọn)
7. [Thử toàn bộ hệ thống](#bước-7-thử-toàn-bộ-hệ-thống)

Phụ lục: [user chỉ đọc](#phụ-lục-a-user-chỉ-đọc-cho-web), [app Android](#phụ-lục-b-app-android-kết-nối-thế-nào), [APK tự build](#phụ-lục-c-apk-tự-build-workflow-androidyml), [gỡ lỗi](#gỡ-lỗi).

---

## 0. Hiểu trước khi làm

Khi chưa setup, mọi thứ chạy trên laptop: server YOLO nhận ảnh từ app Android, phát hiện thiết bị đang bật, ghi vào PostgreSQL (chạy trong Docker) và gửi Telegram. Laptop tắt là không ai xem được lịch sử cảnh báo.

Sau khi setup:

```
App Android ──ảnh/video──► Server FastAPI + YOLO (laptop, có GPU) ──► Telegram (không đổi)
                                     │ ghi
                                     ▼
                              PostgreSQL trên Neon ◄──đọc── Web giám sát (Next.js trên Vercel)
```

| Thành phần | Trước | Sau | Lý do |
|---|---|---|---|
| Server YOLO | Laptop | **Vẫn laptop** | Cần GPU, Vercel không chạy được model |
| Database | Docker trên laptop | **Neon** (Postgres trên mây, miễn phí) | Luôn bật, web đọc được bất cứ lúc nào |
| Web giám sát (thư mục `web/`) | Chưa có | **Vercel** (miễn phí) | Có link công khai, mở được trên điện thoại |

Một số điều cần biết:

- Telegram **không bị ảnh hưởng**. Nếu điền `DASHBOARD_URL` (Bước 5), link "Chi tiết" trong tin nhắn sẽ mở trang web trên Vercel.
- Ảnh kết quả (đã vẽ khung, thu nhỏ còn cạnh dài 1280 px, khoảng 100–200 KB/ảnh) được lưu vào bảng `report_images` để web hiển thị. Gói Neon miễn phí có 0,5 GB, đủ cho vài nghìn báo cáo. Đặt `STORE_IMAGES_IN_DB=false` trong `.env` nếu không cần ảnh trên web.
- Dữ liệu cũ trong Postgres Docker **không tự chuyển sang Neon**. Muốn chuyển thì dùng `pg_dump`/`pg_restore`. Với bài tập lớn, nạp lại lịch giả lập là đủ.
- Mỗi người setup dùng **tài khoản Neon và Vercel của mình**. Cả hai đăng nhập bằng GitHub được và không cần thẻ tín dụng.

**Cần chuẩn bị:** tài khoản GitHub có quyền admin repo này, laptop đã cài môi trường bằng `setup_env.bat` (có thư mục `.venv`).

**Ba giá trị bí mật** sẽ xuất hiện trong quá trình làm. Không commit chúng lên git, không gửi lên nhóm chat:

| Tên gọi | Là gì | Dùng ở đâu |
|---|---|---|
| NEON_URL | Chuỗi kết nối database, có chứa mật khẩu | `.env` trên laptop, Vercel |
| Mật khẩu web | Mật khẩu đăng nhập trang giám sát, do bạn tự đặt | Vercel |
| AUTH_SECRET | Chuỗi ngẫu nhiên để ký phiên đăng nhập | Vercel |

---

## Bước 1. Tạo database trên Neon

1. Mở <https://console.neon.tech>, chọn đăng nhập bằng **GitHub** hoặc Google.
2. Lần đầu vào, Neon sẽ hỏi tạo project. Nếu không hỏi thì bấm **New Project**. Điền như sau:
   - **Project name:** tùy chọn, ví dụ `classroom`.
   - **Postgres version:** giữ mặc định (16 hay 17 đều được).
   - **Region:** **AWS Asia Pacific (Singapore)**. Đây là region gần Việt Nam nhất nên web chạy nhanh hơn.
   - Bấm **Create project**.
3. Ở trang Dashboard của project, bấm nút **Connect** (góc trên bên phải).
4. Trong cửa sổ hiện ra:
   - Bật công tắc **Connection pooling**. Sau khi bật, trong chuỗi sẽ có chữ `-pooler`.
   - Chọn dạng hiển thị **Connection string**.
   - Bấm biểu tượng con mắt để hiện mật khẩu, rồi bấm **Copy**.
5. Chuỗi copy được (gọi là **NEON_URL**) có dạng:
   ```
   postgresql://neondb_owner:AbC123xyz@ep-ten-ngau-nhien-123456-pooler.c-2.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```
   Tạm dán chuỗi vào Notepad. Làm xong tất cả các bước thì xóa đi.

---

## Bước 2. Cho server trên laptop dùng Neon

1. Mở file `.env` ở thư mục gốc repo. Nếu chưa có file này, copy từ `.env.example`.
2. Tìm dòng bắt đầu bằng `DATABASE_URL=`. Dòng cũ thường trỏ tới Docker:
   ```
   DATABASE_URL=postgresql+psycopg://btl:...@localhost:5433/classroom
   ```
3. Thay **cả dòng** bằng `DATABASE_URL=` kèm NEON_URL dán ngay sau dấu `=`, không để dấu cách hay dấu ngoặc:
   ```
   DATABASE_URL=postgresql://neondb_owner:AbC123xyz@ep-...-pooler....neon.tech/neondb?sslmode=require&channel_binding=require
   ```
   Không cần đổi `postgresql://` thành `postgresql+psycopg://`, server tự đổi.
4. **Giữ nguyên dòng `TEST_DATABASE_URL`**, để nó vẫn trỏ tới Postgres Docker local. Test sẽ xóa sạch và tạo lại bảng, nên **nếu trỏ dòng này vào Neon sẽ mất dữ liệu thật.**
5. Lưu file bằng **Ctrl+S**. Nếu trên tab `.env` của VS Code có chấm tròn ● thì file chưa được lưu.

Khi `DATABASE_URL` trỏ ra ngoài `localhost`, `run_server.bat` tự bỏ qua bước bật Docker Postgres. Docker chỉ còn cần cho `run_tunnel.bat` và cho chạy test.

---

## Bước 3. Tạo bảng và nạp lịch học

Database Neon lúc này còn trống. Bước này tạo các bảng (tòa nhà, phòng, lịch học, báo cáo, cảnh báo...) và nạp lịch học **giả lập**. Chọn **một** trong hai cách.

**Cách A, trên laptop (nhanh nhất).** Mở terminal ở thư mục gốc repo và chạy:
```
.venv\Scripts\python -m app.server.seed --if-empty
```
Kết quả đúng sẽ in ra dòng tương tự:
```
Đã nạp: 9 tòa, 261 phòng, 66888 buổi học (dữ liệu GIẢ LẬP).
```

**Cách B, qua GitHub Actions (không cần môi trường Python):**
1. Vào repo GitHub → **Settings → Secrets and variables → Actions → New repository secret**, tạo secret tên `NEON_DATABASE_URL` với giá trị là NEON_URL.
2. Vào tab **Actions → Setup DB (Neon) → Run workflow**, giữ `mode = init`, rồi bấm **Run workflow**.

Về hai chế độ:
- `init` / `--if-empty`: chỉ nạp khi DB còn trống, nên chạy lại cũng không mất dữ liệu.
- `reset`: xóa hết rồi nạp lại. Phải gõ `XOA-HET-DU-LIEU` vào ô confirm thì mới chạy.

---

## Bước 4. Đưa web lên Vercel

### 4.1. Tạo project

1. Mở <https://vercel.com/signup> và chọn **Continue with GitHub**. Gói **Hobby** là gói miễn phí.
2. Mở <https://vercel.com/new>. Ở mục **Import Git Repository**:
   - Nếu không thấy repo này, bấm **Adjust GitHub App Permissions** rồi cấp quyền cho repo.
   - Bấm **Import** cạnh tên repo.
3. Màn **Configure Project**:
   - **Project Name:** tên này quyết định link web. Xem lưu ý ở 4.3.
   - **Root Directory:** bấm **Edit** và chọn thư mục **`web`**. **Đây là bước hay quên nhất.** Repo chứa cả Python và Android, còn trang web chỉ nằm trong `web/`.
   - **Framework Preset:** sau khi chọn `web` sẽ tự hiện **Next.js**, không cần sửa.

### 4.2. Nhập biến môi trường

Vẫn ở màn Configure Project, mở mục **Environment Variables** và thêm 3 biến. Mỗi biến nhập Key và Value:

| Key | Value |
|---|---|
| `DATABASE_URL` | NEON_URL (nên dùng chuỗi có `-pooler`). Chỉ dán phần chuỗi, **không** kèm chữ `DATABASE_URL=` |
| `DASHBOARD_PASSWORD` | mật khẩu đăng nhập web, cả nhóm quản lý dùng chung. Hãy ghi lại |
| `AUTH_SECRET` | chuỗi ngẫu nhiên dài, xem cách tạo bên dưới |

Cách tạo `AUTH_SECRET`, chọn một:
- Git Bash: `openssl rand -hex 32`
- PowerShell: `$b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); -join ($b | % { '{0:x2}' -f $_ })`

Kết quả là một chuỗi 64 ký tự 0–9 và a–f.

Một số lưu ý khi nhập:
- **Environments:** giữ **Production and Preview** cho cả 3 biến.
- **Không dùng nút "Import .env".** Nút này nạp cả file `.env` của laptop lên, kéo theo token Telegram và các biến web không cần.
- Trước khi Deploy, bấm biểu tượng con mắt ở từng ô để kiểm tra giá trị đã dán đủ và không có dấu cách ở đầu hay cuối.
- Công tắc **Sensitive** (ổ khóa) bật hay tắt đều được. Bật thì sau này không xem lại được giá trị.

Bấm **Deploy** và đợi 1–2 phút.

### 4.3. Tìm đúng link web của bạn

> **Cẩn thận:** link web **không chắc** là `https://<Project Name>.vercel.app`. Nếu tên đó đã có người khác dùng, Vercel sẽ gán cho bạn một link khác. Ví dụ, đặt tên `classroom-monitor` nhưng `classroom-monitor.vercel.app` là trang của người khác, trang đó có giao diện tiếng Anh và ô Email. **Đừng nhập mật khẩu vào trang lạ.**

Cách lấy đúng link:
1. Vào <https://vercel.com/dashboard> và bấm vào project.
2. Ở trang **Overview**, mục **Domains** ghi link chính thức. Bạn cũng có thể bấm nút **Visit**.
3. Muốn link đẹp hơn thì vào **Settings → Domains → Edit** và đổi sang tên chưa ai dùng.

### 4.4. Kiểm tra

1. Mở `https://<link-của-bạn>/api/health`:
   - `{"ok":true,"db":"ok"}`: web đã nối được DB.
   - HTTP 503: `DATABASE_URL` sai, hoặc chưa làm Bước 3.
   - Bị chuyển sang trang `/login`: đó không phải web của dự án này (xem 4.3).
2. Mở `https://<link-của-bạn>`. Trang đăng nhập tiếng Việt **chỉ có một ô Mật khẩu**, bạn nhập giá trị `DASHBOARD_PASSWORD`. Nếu trang báo "chưa được cấu hình" thì thiếu `DASHBOARD_PASSWORD` hoặc `AUTH_SECRET`. Thêm biến ở **Settings → Environment Variables**, rồi vào **Deployments → … → Redeploy**.
3. Lúc mới setup, các ô số liệu đều bằng **0**. Đây là bình thường, vì chưa có báo cáo nào được gửi lên.

---

## Bước 5. Nối Telegram với web

Mở `.env` trên laptop và thêm (hoặc sửa) dòng sau, dùng link ở 4.3:
```
DASHBOARD_URL=https://<link-của-bạn>
```
Giữ nguyên `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID`. Tắt server nếu đang chạy, rồi chạy lại `run_server.bat`. Từ giờ, link "Chi tiết" trong tin Telegram sẽ mở trang trên Vercel thay vì trang trên laptop.

---

## Bước 6. Tự động deploy khi push code (tùy chọn)

Bước này chỉ cần nếu còn sửa code web. File `web/vercel.json` đã **tắt** tính năng tự deploy của Vercel (`git.deploymentEnabled: false`), để việc deploy do workflow `.github/workflows/deploy-web.yml` trên GitHub đảm nhận và tránh deploy hai lần. Workflow cần 3 secret. Khi chưa có secret, nó chỉ in thông báo rồi bỏ qua, không báo lỗi đỏ.

> Nếu muốn dùng tính năng tự deploy của Vercel thay cho Actions: xóa `web/vercel.json` và **không** tạo các secret `VERCEL_*`.

### 6.1. `VERCEL_TOKEN`

1. Mở <https://vercel.com/account/tokens>.
2. Trong danh sách có thể đã có sẵn một dòng kiểu "Vercel Dashboard from Chrome…" với Type là **Sign-in session**. Đó là phiên đăng nhập của trình duyệt, **không dùng được** cho GitHub. **Đừng xóa**, xóa đi sẽ bị đăng xuất.
3. Bấm **Create Token** và điền: Name `github-actions`, Scope là tài khoản/team chứa project, Expiration tùy chọn (hết hạn thì tạo lại).
4. Bấm **Create**, rồi **copy ngay** chuỗi hiện ra, vì Vercel chỉ hiện nó một lần.

### 6.2. `VERCEL_ORG_ID` (Team ID, bắt đầu bằng `team_`)

Các tài khoản Vercel mới đều có sẵn một **team mặc định** (Hobby), và project nằm trong team đó. Vì vậy phải dùng **Team ID**, **không phải User ID**.

1. Mở <https://vercel.com/dashboard>. Góc trên bên trái có tên team kèm chữ **Hobby**, ví dụ `<tên>'s projects`.
2. Bấm tab **Settings** trên thanh menu ngang của dashboard. Đây là Settings của **team**, không phải Account Settings mở từ avatar.
3. Ở trang **General**, kéo xuống mục **Team ID** và copy chuỗi `team_...`.

Nếu dùng User ID, workflow sẽ lỗi ở bước Deploy với thông báo `Error: Project not found`.

### 6.3. `VERCEL_PROJECT_ID` (bắt đầu bằng `prj_`)

Vào project, chọn **Settings → General**, kéo xuống mục **Project ID** và copy.

Cách khác cho người đã cài Node: chạy `npx vercel link` trong thư mục `web`. File `web/.vercel/project.json` sẽ có sẵn cả `orgId` lẫn `projectId`. Thư mục `.vercel` đã nằm trong `.gitignore`.

### 6.4. Nhập vào GitHub

1. Vào repo → **Settings → Secrets and variables → Actions**.
2. Ở tab **Secrets**, bấm nút xanh **New repository secret** trong mục **Repository secrets**. **Không** dùng "Manage environment secrets" ở phía trên, vì workflow không đọc được secret để ở đó.
3. Tạo 3 secret. Mỗi lần điền Name và Secret, rồi bấm **Add secret**:

   | Name | Secret |
   |---|---|
   | `VERCEL_TOKEN` | token ở 6.1 |
   | `VERCEL_ORG_ID` | Team ID ở 6.2 |
   | `VERCEL_PROJECT_ID` | Project ID ở 6.3 |

   Muốn sửa một secret thì bấm biểu tượng bút chì cạnh tên, rồi **Update secret**.

`DATABASE_URL`, `DASHBOARD_PASSWORD` và `AUTH_SECRET` **không** cần đưa vào GitHub. Workflow tự lấy chúng từ Vercel.

### 6.5. Chạy thử

1. Vào tab **Actions**, chọn **Deploy web (Vercel)** ở menu trái, bấm **Run workflow** rồi bấm **Run workflow** lần nữa.
2. Đợi 2–3 phút, rồi bấm vào lần chạy và chọn job **deploy**:
   - Có dấu ✅: thành công. Tab **Deployments** trên Vercel sẽ có thêm một bản mới.
   - Có dấu ❌: bấm mở bước bị lỗi để đọc dòng `Error:`, rồi tra bảng [Gỡ lỗi](#gỡ-lỗi). Sửa secret xong thì bấm **Re-run jobs → Re-run all jobs**.

Từ đó về sau:
- Push lên `main` có sửa trong `web/` sẽ deploy bản **Production**, sau đó workflow gọi `/api/health` trên domain chính thức để kiểm tra.
- Mở Pull Request có sửa `web/` sẽ deploy bản **Preview**. Link nằm ở trang tóm tắt của job.

Workflow `ci.yml` luôn chạy trên mọi push và PR: test server (dùng Postgres trong GitHub Actions, không cần GPU), lint, typecheck và build web.

---

## Bước 7. Thử toàn bộ hệ thống

1. Chạy `run_server.bat`. Lần này nó báo dùng DB trên cloud và không bật Docker.
2. Dùng app Android gửi một ảnh có thiết bị đang bật, vào lúc phòng đó không có ca học.
3. Kết quả mong đợi: Telegram nhận tin cảnh báo, và trong khoảng 15 giây cảnh báo kèm ảnh hiện trên web (trang tự làm mới mỗi 15 giây).
4. Xóa các ghi chú tạm có chứa NEON_URL hoặc token.

---

## Phụ lục A. User chỉ đọc cho web

Web chỉ đọc DB (`SELECT`). Để an toàn hơn, chạy SQL sau trong **Neon → SQL Editor**, rồi dùng connection string của user `dashboard_ro` làm `DATABASE_URL` trên Vercel. Server trên laptop vẫn dùng user `neondb_owner`.

```sql
CREATE ROLE dashboard_ro WITH LOGIN PASSWORD 'doi-mat-khau-dai';
GRANT CONNECT ON DATABASE neondb TO dashboard_ro;
GRANT USAGE ON SCHEMA public TO dashboard_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO dashboard_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public GRANT SELECT ON TABLES TO dashboard_ro;
```

Đổi `DATABASE_URL` trên Vercel xong thì vào **Deployments → … → Redeploy** để áp dụng.

## Phụ lục B. App Android kết nối thế nào

App **vẫn gửi ảnh và video tới server trên laptop**, không gửi tới Vercel:

- **Cùng Wi-Fi:** nhập `http://<IP-laptop>:8000` ở màn Cài đặt. Cách mở cổng tường lửa xem trong `app/server/README.md`.
- **Qua Internet:** chạy `run_tunnel.bat`, rồi dán link `https://….trycloudflare.com` vào app. Link Quick Tunnel **đổi mỗi lần chạy**. Muốn link cố định thì dùng Cloudflare Named Tunnel (cần một domain đã thêm vào Cloudflare): `cloudflared tunnel create devicewatch`, trỏ `api.<domain>` tới `http://localhost:8000`, rồi nhập `https://api.<domain>` vào app một lần là xong.
- Nếu báo cáo gửi thành công mà tải ảnh kết quả bị lỗi, app vẫn hiện kết quả, chỉ thiếu ảnh. Cảnh báo Telegram vẫn được gửi.

## Phụ lục C. APK tự build (workflow `android.yml`)

Mỗi lần push có sửa trong `app/android/`, GitHub Actions chạy unit test rồi build APK:

- **Tải APK:** tab **Actions → Android APK →** chọn lần chạy → mục **Artifacts**. Cách này cần đăng nhập GitHub và file tải về ở dạng zip.
- **Tải thẳng trên điện thoại:** sau mỗi push lên `main`, APK được đăng ở **Releases → apk-latest** (`https://github.com/<owner>/<repo>/releases/tag/apk-latest`). Mở link trên điện thoại, tải file `.apk`, rồi cho phép "Cài ứng dụng không rõ nguồn gốc".
- **Bản có số phiên bản:** `git tag v1.0 && git push origin v1.0` sẽ tạo một Release riêng kèm APK.
- **Chạy tay:** **Actions → Android APK → Run workflow**.

**Cài bản mới đè lên bản cũ:** APK phải luôn được ký bằng cùng một khóa. Tạo khóa **một lần** trên máy có JDK:

```
keytool -genkeypair -v -keystore devicewatch.jks -alias devicewatch -keyalg RSA -keysize 2048 -validity 10000
```

Sau đó tạo các repository secret sau trên GitHub:

| Secret | Giá trị |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | nội dung file `.jks` ở dạng base64. PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("devicewatch.jks")) \| Set-Clipboard` |
| `ANDROID_KEYSTORE_PASSWORD` | mật khẩu keystore |
| `ANDROID_KEY_ALIAS` | `devicewatch` |
| `ANDROID_KEY_PASSWORD` | mật khẩu khóa (bỏ trống thì dùng mật khẩu keystore) |

**Không commit file `.jks` lên git**, và cất file này cẩn thận. Nếu không tạo các secret trên, mỗi lần build sẽ ký bằng một khóa khác, nên phải gỡ app cũ trước khi cài bản mới.

**Điền sẵn địa chỉ server:** vào **Settings → Secrets and variables → Actions →** tab **Variables**, tạo `DEFAULT_SERVER_URL`, ví dụ `https://api.<domain>` hoặc `http://192.168.1.10:8000`. App mới cài sẽ dùng sẵn địa chỉ này, người dùng vẫn sửa được trong Cài đặt. Nếu không tạo, giá trị mặc định là `http://192.168.1.10:8000`.

---

## Gỡ lỗi

| Triệu chứng | Nguyên nhân và cách sửa |
|---|---|
| `/api/health` trả 503 | `DATABASE_URL` trên Vercel sai, hoặc chưa làm Bước 3. Xem Vercel → project → **Logs**. |
| `/api/health` chuyển sang `/login`, trang đăng nhập có ô Email | Đó là trang của người khác trùng tên. Tìm đúng link theo 4.3. |
| Trang đăng nhập báo "chưa được cấu hình" | Thiếu `DASHBOARD_PASSWORD` hoặc `AUTH_SECRET` trên Vercel. Thêm vào rồi Redeploy. |
| Đăng nhập báo sai mật khẩu | Kiểm tra `DASHBOARD_PASSWORD` trên Vercel (dấu cách thừa, chữ hoa/thường). Sửa xong phải Redeploy. |
| Web vào được nhưng không có cảnh báo | Server laptop vẫn ghi vào Postgres Docker. Kiểm tra `DATABASE_URL` trong `.env` rồi chạy lại `run_server.bat`. |
| Web không có ảnh | Báo cáo được tạo trước khi nâng cấp, hoặc `STORE_IMAGES_IN_DB=false`. |
| Link Telegram vẫn mở laptop | Chưa điền `DASHBOARD_URL`, hoặc chưa khởi động lại server. |
| Request đầu tiên chậm vài giây | Neon tự ngủ khi rảnh và cần vài giây để khởi động lại. Đây là bình thường. |
| Workflow deploy: `Error: Project not found` | `VERCEL_ORG_ID` đang là User ID. Đổi sang Team ID `team_...` (6.2). Nếu vẫn lỗi, kiểm tra `VERCEL_PROJECT_ID`. |
| Workflow deploy lỗi ở "Lấy cấu hình từ Vercel" | `VERCEL_TOKEN` sai hoặc đã hết hạn, hoặc token không có quyền với team chứa project. Tạo token mới (6.1). |
| Workflow deploy ✅ nhưng có thông báo "Chưa có VERCEL_TOKEN…" | Thiếu secret hoặc sai tên secret (phải viết hoa, đúng dấu gạch dưới), hoặc secret bị đặt ở mục Environment secrets. |
| Workflow deploy ✅ nhưng có cảnh báo "/api/health chưa trả 200" | Mở `https://<link-của-bạn>/api/health` để kiểm tra tay. Nếu trả OK thì bỏ qua cảnh báo. |
