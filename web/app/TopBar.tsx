import Link from "next/link";
import { logout } from "./actions";

export default function TopBar({ live }: { live?: boolean }) {
  return (
    <header className="topbar">
      <Link href="/">Giám sát thiết bị điện phòng học</Link>
      <span style={{ display: "flex", gap: 12, alignItems: "center" }}>
        {live && <span className="live">Tự làm mới mỗi 15 giây</span>}
        <form action={logout}>
          <button type="submit">Đăng xuất</button>
        </form>
      </span>
    </header>
  );
}
