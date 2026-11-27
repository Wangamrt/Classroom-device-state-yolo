import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import TopBar from "../../TopBar";
import { TELEGRAM_TEXT, formatTime, formatWatt, telegramKind } from "@/lib/format";
import { getReport } from "@/lib/queries";

export default async function ReportPage({ params }: { params: Promise<{ id: string }> }) {
  await connection();
  const id = Number((await params).id);
  if (!Number.isInteger(id) || id <= 0) notFound();
  const rep = await getReport(id);
  if (!rep) notFound();

  const r = rep.result_json ?? {};
  const decision = r.decision;
  const kind = rep.telegram_status ? telegramKind(rep.telegram_status) : null;

  return (
    <>
      <TopBar />
      <main className="wrap">
        <p><Link href="/">← Lịch sử cảnh báo</Link></p>
        <h1>Báo cáo #{rep.id}: phòng {rep.room_code}</h1>
        <p className="muted">
          {rep.building_name}, tầng {rep.floor} · {formatTime(rep.captured_at)} ·{" "}
          {rep.media_type === "image" ? "Ảnh" : `Video (${r.frames_used ?? "?"} khung)`}
          {r.ms ? ` · xử lý ${r.ms} ms` : ""}
          {rep.reporter_note ? ` · người báo: ${rep.reporter_note}` : ""}
        </p>

        <div className={`card ${decision?.alert ? "alert" : "ok"}`}>
          <b>{decision?.alert ? "Cảnh báo: phòng không sử dụng nhưng còn thiết bị bật" : "Không cảnh báo"}</b>
          <div>{decision?.reason}</div>
          {kind && (
            <div style={{ marginTop: 6 }}>
              Telegram: <span className={`badge ${kind}`} title={rep.telegram_status ?? ""}>{TELEGRAM_TEXT[kind]}</span>
            </div>
          )}
        </div>

        {rep.has_image ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img className="full" src={`/api/reports/${rep.id}/image`} alt={`Ảnh đã nhận diện phòng ${rep.room_code}`} />
        ) : (
          <p className="muted">Báo cáo này không có ảnh lưu trong DB (tạo trước khi bật lưu ảnh, hoặc STORE_IMAGES_IN_DB=false).</p>
        )}

        <h2>Thiết bị phát hiện được</h2>
        {!r.rows?.length ? (
          <p className="muted">Không phát hiện thiết bị nào.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Thiết bị</th><th className="num">Đang bật</th><th className="num">Đang tắt</th><th className="num">Công suất bật</th></tr>
            </thead>
            <tbody>
              {r.rows.map((row) => (
                <tr key={row.type}>
                  <td>{row.label}</td>
                  <td className="num">{row.on}</td>
                  <td className="num">{row.off}</td>
                  <td className="num">{formatWatt(row.watt)}</td>
                </tr>
              ))}
              <tr>
                <td><b>Tổng</b></td><td /><td />
                <td className="num"><b>{formatWatt(r.total_watt)}</b></td>
              </tr>
            </tbody>
          </table>
        )}

        {r.room_status && (
          <div className="card">
            <b>Lịch phòng lúc chụp:</b> {r.room_status.reason}
          </div>
        )}
      </main>
    </>
  );
}
