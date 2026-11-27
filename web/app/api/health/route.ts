import { query } from "@/lib/db";

/** Kiểm tra sau khi deploy: trang chạy và kết nối được DB. Không trả dữ liệu nào. */
export async function GET() {
  try {
    await query("SELECT 1 FROM alerts LIMIT 1");
    return Response.json({ ok: true, db: "ok" }, { headers: { "Cache-Control": "no-store" } });
  } catch (e) {
    console.error("health check:", e);
    return Response.json({ ok: false, db: "error" }, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}
