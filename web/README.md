# Web giám sát cảnh báo (Next.js)

Trang cho người quản lý xem lịch sử cảnh báo: thống kê, lọc theo tòa nhà và trạng thái gửi Telegram, kèm ảnh kết quả của từng báo cáo. Web chỉ **đọc** DB PostgreSQL (Neon) mà server FastAPI trên laptop ghi vào; web không chạy YOLO.

Setup Neon, Vercel và GitHub Actions: xem [`../docs/DEPLOY_WEB.md`](../docs/DEPLOY_WEB.md).

## Chạy trên máy

```
cd web
copy .env.example .env.local     # rồi sửa DATABASE_URL, DASHBOARD_PASSWORD, AUTH_SECRET
npm ci
npm run dev                      # http://localhost:3000
```

Có thể trỏ `DATABASE_URL` vào Postgres Docker local: `postgresql://btl:btl@localhost:5433/classroom`.

## Cấu trúc

- `proxy.ts`: bắt đăng nhập cho mọi trang, trừ `/login` và `/api/health`.
- `app/page.tsx`: tổng quan, bộ lọc, danh sách cảnh báo (tự làm mới mỗi 15 giây).
- `app/reports/[id]`: chi tiết một báo cáo, gồm thiết bị đang bật và ảnh.
- `app/api/alerts`, `app/api/reports/[id]/image`: API JSON và ảnh (cần đăng nhập).
- `app/api/health`: kiểm tra kết nối DB sau deploy.
- `lib/queries.ts`: toàn bộ SQL, chỉ có câu `SELECT`.

Kiểm tra trước khi push: `npm run lint && npm run typecheck && npm run build`. CI cũng chạy các lệnh này.
