import Link from "next/link";

export default function NotFound() {
  return (
    <main className="wrap">
      <h1>Không tìm thấy</h1>
      <p><Link href="/">Về lịch sử cảnh báo</Link></p>
    </main>
  );
}
