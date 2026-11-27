import { createHmac, timingSafeEqual } from "node:crypto";

export const SESSION_COOKIE = "dashboard_session";
export const SESSION_MAX_AGE = 7 * 24 * 60 * 60; // 7 ngày

export function authConfigured(): boolean {
  return Boolean(process.env.DASHBOARD_PASSWORD && process.env.AUTH_SECRET);
}

/** Giá trị cookie hợp lệ: HMAC của mật khẩu hiện tại. Đổi mật khẩu hoặc AUTH_SECRET là mọi phiên cũ hết hạn. */
export function sessionToken(): string {
  return createHmac("sha256", process.env.AUTH_SECRET ?? "")
    .update(`dashboard:${process.env.DASHBOARD_PASSWORD ?? ""}`)
    .digest("hex");
}

function safeEqual(a: string, b: string): boolean {
  const x = Buffer.from(a);
  const y = Buffer.from(b);
  return x.length === y.length && timingSafeEqual(x, y);
}

export function isValidSession(value: string | undefined): boolean {
  return authConfigured() && !!value && safeEqual(value, sessionToken());
}

export function checkPassword(password: string): boolean {
  return authConfigured() && safeEqual(password, process.env.DASHBOARD_PASSWORD ?? "");
}
