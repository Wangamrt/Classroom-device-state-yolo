import "server-only";
import { query } from "./db";

export type AlertRow = {
  id: number;
  report_id: number;
  room_id: number;
  room_code: string;
  building_code: string;
  building_name: string;
  devices_on: Record<string, number>;
  reason: string;
  telegram_status: string;
  created_at: Date;
  total_watt: number;
  media_type: string;
  reporter_note: string | null;
  has_image: boolean;
};

export type Filters = { building?: string; status?: string; days?: number };

export const STATUS_FILTERS: Record<string, { label: string; sql: string }> = {
  sent: { label: "Đã gửi Telegram", sql: "a.telegram_status = 'sent'" },
  failed: { label: "Gửi lỗi / chưa cấu hình", sql: "(a.telegram_status LIKE 'error%' OR a.telegram_status = 'not_configured')" },
  skipped: { label: "Không gửi lại", sql: "a.telegram_status = 'skipped_cooldown'" },
};

function where(f: Filters): { sql: string; params: unknown[] } {
  const parts: string[] = [];
  const params: unknown[] = [];
  if (f.building) {
    params.push(f.building);
    parts.push(`r.building_code = $${params.length}`);
  }
  if (f.days && f.days > 0) {
    params.push(f.days);
    parts.push(`a.created_at >= now() - make_interval(days => $${params.length}::int)`);
  }
  const st = f.status ? STATUS_FILTERS[f.status] : undefined;
  if (st) parts.push(st.sql); // chỉ lấy từ danh sách cố định ở trên, không ghép chuỗi người dùng nhập
  return { sql: parts.length ? `WHERE ${parts.join(" AND ")}` : "", params };
}

const FROM = `FROM alerts a
  JOIN rooms r ON r.id = a.room_id
  JOIN buildings b ON b.code = r.building_code
  JOIN reports p ON p.id = a.report_id`;

export async function listAlerts(f: Filters, limit = 100): Promise<AlertRow[]> {
  const w = where(f);
  return query<AlertRow>(
    `SELECT a.id, a.report_id, a.room_id, r.code AS room_code, r.building_code, b.name AS building_name,
            a.devices_on_json AS devices_on, a.reason, a.telegram_status, a.created_at,
            COALESCE((p.result_json->>'total_watt')::int, 0) AS total_watt, p.media_type, p.reporter_note,
            EXISTS (SELECT 1 FROM report_images i WHERE i.report_id = a.report_id) AS has_image
     ${FROM} ${w.sql}
     ORDER BY a.created_at DESC, a.id DESC LIMIT ${Math.min(Math.max(limit, 1), 500)}`,
    w.params,
  );
}

export type Stats = { total: number; sent: number; failed: number; rooms: number; watt: number };

export async function alertStats(f: Filters): Promise<Stats> {
  const w = where(f);
  const [s] = await query<Stats>(
    `SELECT count(*)::int AS total,
            count(*) FILTER (WHERE a.telegram_status = 'sent')::int AS sent,
            count(*) FILTER (WHERE a.telegram_status LIKE 'error%' OR a.telegram_status = 'not_configured')::int AS failed,
            count(DISTINCT a.room_id)::int AS rooms,
            COALESCE(sum((p.result_json->>'total_watt')::int), 0)::int AS watt
     ${FROM} ${w.sql}`,
    w.params,
  );
  return s;
}

export async function alertsByBuilding(f: Filters): Promise<{ building_code: string; building_name: string; n: number }[]> {
  const w = where({ ...f, building: undefined });
  return query(
    `SELECT r.building_code, b.name AS building_name, count(*)::int AS n
     ${FROM} ${w.sql}
     GROUP BY r.building_code, b.name ORDER BY n DESC, r.building_code`,
    w.params,
  );
}

export async function listBuildings(): Promise<{ code: string; name: string }[]> {
  return query(`SELECT code, name FROM buildings ORDER BY kind DESC, code`);
}

export type ReportDetail = {
  id: number;
  room_id: number;
  room_code: string;
  floor: number;
  building_code: string;
  building_name: string;
  captured_at: Date;
  media_type: string;
  reporter_note: string | null;
  result_json: {
    rows?: { type: string; label: string; on: number; off: number; watt: number }[];
    total_watt?: number;
    frames_used?: number;
    ms?: number;
    decision?: { alert: boolean; send_telegram: boolean; reason: string };
    room_status?: { occupied: boolean; reason: string; current?: { label: string } | null; next?: { label: string } | null };
  };
  has_image: boolean;
  telegram_status: string | null;
};

export async function getReport(id: number): Promise<ReportDetail | null> {
  const rows = await query<ReportDetail>(
    `SELECT p.id, p.room_id, r.code AS room_code, r.floor, r.building_code, b.name AS building_name,
            p.captured_at, p.media_type, p.reporter_note, p.result_json,
            EXISTS (SELECT 1 FROM report_images i WHERE i.report_id = p.id) AS has_image,
            (SELECT a.telegram_status FROM alerts a WHERE a.report_id = p.id LIMIT 1) AS telegram_status
     FROM reports p JOIN rooms r ON r.id = p.room_id JOIN buildings b ON b.code = r.building_code
     WHERE p.id = $1`,
    [id],
  );
  return rows[0] ?? null;
}

export async function getReportImage(id: number): Promise<Buffer | null> {
  const rows = await query<{ b64: string }>(
    `SELECT encode(jpeg, 'base64') AS b64 FROM report_images WHERE report_id = $1`,
    [id],
  );
  return rows[0] ? Buffer.from(rows[0].b64, "base64") : null;
}
