"use client";

import { useActionState } from "react";
import { login } from "../actions";

export default function LoginForm({ next }: { next: string }) {
  const [error, action, pending] = useActionState(login, null);
  return (
    <form action={action}>
      <input type="hidden" name="next" value={next} />
      <label>
        Mật khẩu
        <input name="password" type="password" autoComplete="current-password" required autoFocus style={{ width: "100%" }} />
      </label>
      {error && <p className="error-text">{error}</p>}
      <button className="primary" type="submit" disabled={pending}>{pending ? "Đang kiểm tra…" : "Đăng nhập"}</button>
    </form>
  );
}
