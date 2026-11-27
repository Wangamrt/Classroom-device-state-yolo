const TZ = "Asia/Ho_Chi_Minh";

export function formatTime(d: Date | string | null | undefined): string {
  if (!d) return "";
  return new Intl.DateTimeFormat("vi-VN", {
    timeZone: TZ, hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit", year: "numeric",
  }).format(new Date(d));
}

export function formatWatt(w: number | string | null | undefined): string {
  return `${Number(w ?? 0).toLocaleString("vi-VN")} W`;
}

export type TelegramKind = "sent" | "skipped" | "not_configured" | "error";

export function telegramKind(status: string | null | undefined): TelegramKind {
  if (status === "sent") return "sent";
  if (status === "skipped_cooldown") return "skipped";
  if (status === "not_configured") return "not_configured";
  return "error";
}

export const TELEGRAM_TEXT: Record<TelegramKind, string> = {
  sent: "Đã gửi",
  skipped: "Không gửi lại (vừa cảnh báo)",
  not_configured: "Chưa cấu hình bot",
  error: "Gửi lỗi",
};
