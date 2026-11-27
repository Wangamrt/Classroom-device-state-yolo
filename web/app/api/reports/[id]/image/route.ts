import { getReportImage } from "@/lib/queries";

export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const id = Number((await params).id);
  if (!Number.isInteger(id) || id <= 0) {
    return new Response("Không hợp lệ", { status: 400 });
  }
  const jpeg = await getReportImage(id);
  if (!jpeg) {
    return new Response("Không có ảnh", { status: 404 });
  }
  return new Response(new Uint8Array(jpeg), {
    headers: {
      "Content-Type": "image/jpeg",
      // Ảnh một báo cáo không đổi; "private" vì trang cần đăng nhập.
      "Cache-Control": "private, max-age=86400, immutable",
    },
  });
}
