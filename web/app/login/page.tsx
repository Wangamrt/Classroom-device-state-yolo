import { authConfigured } from "@/lib/auth";
import LoginForm from "./LoginForm";

type Search = Promise<{ [key: string]: string | string[] | undefined }>;

export default async function LoginPage({ searchParams }: { searchParams: Search }) {
  const next = (await searchParams).next;
  return (
    <main className="login">
      <h1>Đăng nhập</h1>
      <p className="muted">Trang giám sát cảnh báo thiết bị điện phòng học.</p>
      {authConfigured() ? (
        <LoginForm next={typeof next === "string" ? next : "/"} />
      ) : (
        <p className="error-text">
          Trang chưa được cấu hình: cần đặt biến môi trường DASHBOARD_PASSWORD và AUTH_SECRET (xem web/README.md).
        </p>
      )}
    </main>
  );
}
