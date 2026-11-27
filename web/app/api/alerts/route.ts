import { STATUS_FILTERS, listAlerts } from "@/lib/queries";

/** JSON danh sách cảnh báo (cần đăng nhập), ví dụ /api/alerts?building=A5&days=7&limit=50 */
export async function GET(req: Request) {
  const q = new URL(req.url).searchParams;
  const status = q.get("status") ?? "";
  const rows = await listAlerts(
    {
      building: q.get("building") || undefined,
      status: status in STATUS_FILTERS ? status : undefined,
      days: Number(q.get("days")) || undefined,
    },
    Number(q.get("limit")) || 100,
  );
  return Response.json(rows, { headers: { "Cache-Control": "no-store" } });
}
