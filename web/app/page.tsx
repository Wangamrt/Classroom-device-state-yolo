import Link from "next/link";
import { connection } from "next/server";
import AutoRefresh from "./AutoRefresh";
import TopBar from "./TopBar";
import { devicesText } from "@/lib/devices";
import { TELEGRAM_TEXT, formatTime, formatWatt, telegramKind } from "@/lib/format";
import { STATUS_FILTERS, alertStats, alertsByBuilding, listAlerts, listBuildings, type Filters } from "@/lib/queries";

const DAY_OPTIONS = [
  { value: "", label: "Tất cả" },
  { value: "1", label: "24 giờ qua" },
  { value: "7", label: "7 ngày qua" },
  { value: "30", label: "30 ngày qua" },
];

type Search = Promise<{ [key: string]: string | string[] | undefined }>;

function one(v: string | string[] | undefined): string {
  return Array.isArray(v) ? v[0] ?? "" : v ?? "";
}

export default async function Home({ searchParams }: { searchParams: Search }) {
  await connection();
  const sp = await searchParams;
  const filters: Filters = {
    building: one(sp.building) || undefined,
    status: one(sp.status) in STATUS_FILTERS ? one(sp.status) : undefined,
    days: Number(one(sp.days)) || undefined,
  };

  const [buildings, alerts, stats, byBuilding] = await Promise.all([
    listBuildings(),
    listAlerts(filters),
    alertStats(filters),
    alertsByBuilding(filters),
  ]);
  const maxN = Math.max(1, ...byBuilding.map((b) => b.n));

  return (
    <>
      <TopBar live />
      <AutoRefresh seconds={15} />
      <main className="wrap">
        <h1>Lịch sử cảnh báo</h1>
        <p className="muted">
          Cảnh báo khi phòng không có ca học mà còn thiết bị đang bật. Dữ liệu do server nhận diện (YOLO) ghi vào,
          cùng lúc với tin nhắn Telegram.
        </p>
        <p className="notice">Lịch học trong hệ thống là dữ liệu giả lập, không phải lịch thật của trường.</p>

        <section className="stats">
          <div className="stat"><span className="muted">Số cảnh báo</span><b>{stats.total}</b></div>
          <div className="stat"><span className="muted">Đã gửi Telegram</span><b>{stats.sent}</b></div>
          <div className={`stat ${stats.failed ? "warn" : ""}`}><span className="muted">Gửi lỗi / chưa cấu hình</span><b>{stats.failed}</b></div>
          <div className="stat"><span className="muted">Số phòng bị cảnh báo</span><b>{stats.rooms}</b></div>
        </section>

        <form className="filters" method="get">
          <label>
            Tòa nhà
            <select name="building" defaultValue={filters.building ?? ""}>
              <option value="">Tất cả</option>
              {buildings.map((b) => (
                <option key={b.code} value={b.code}>{b.name}</option>
              ))}
            </select>
          </label>
          <label>
            Telegram
            <select name="status" defaultValue={filters.status ?? ""}>
              <option value="">Tất cả</option>
              {Object.entries(STATUS_FILTERS).map(([k, v]) => (
                <option key={k} value={k}>{v.label}</option>
              ))}
            </select>
          </label>
          <label>
            Thời gian
            <select name="days" defaultValue={filters.days ? String(filters.days) : ""}>
              {DAY_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </label>
          <button className="primary" type="submit">Lọc</button>
          <Link href="/" className="muted" style={{ alignSelf: "center" }}>Bỏ lọc</Link>
        </form>

        {byBuilding.length > 0 && (
          <>
            <h2>Cảnh báo theo tòa nhà</h2>
            <div className="bars">
              {byBuilding.map((b) => (
                <div className="bar" key={b.building_code}>
                  <span>{b.building_name}</span>
                  <span className="track"><span className="fill" style={{ display: "block", width: `${(100 * b.n) / maxN}%` }} /></span>
                  <span className="num">{b.n}</span>
                </div>
              ))}
            </div>
          </>
        )}

        <h2>Cảnh báo mới nhất {alerts.length >= 100 && <span className="muted">(100 dòng gần nhất)</span>}</h2>
        {alerts.length === 0 ? (
          <p className="muted">Chưa có cảnh báo nào khớp bộ lọc.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th className="hide-sm">Ảnh</th>
                <th>Thời điểm</th>
                <th>Phòng</th>
                <th>Thiết bị đang bật</th>
                <th className="num hide-sm">Công suất</th>
                <th>Telegram</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((a) => {
                const kind = telegramKind(a.telegram_status);
                return (
                  <tr key={a.id}>
                    <td className="hide-sm">
                      <Link href={`/reports/${a.report_id}`}>
                        {a.has_image ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img className="thumb" src={`/api/reports/${a.report_id}/image`} alt={`Ảnh phòng ${a.room_code}`} loading="lazy" />
                        ) : (
                          <span className="thumb" />
                        )}
                      </Link>
                    </td>
                    <td><Link href={`/reports/${a.report_id}`}>{formatTime(a.created_at)}</Link></td>
                    <td>{a.room_code}<div className="muted">{a.building_name}</div></td>
                    <td>
                      {devicesText(a.devices_on)}
                    </td>
                    <td className="num hide-sm">{formatWatt(a.total_watt)}</td>
                    <td><span className={`badge ${kind}`} title={a.telegram_status}>{TELEGRAM_TEXT[kind]}</span></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </main>
    </>
  );
}
