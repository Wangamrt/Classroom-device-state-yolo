import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Giám sát thiết bị điện phòng học",
  description: "Lịch sử cảnh báo thiết bị quên tắt, đọc từ server nhận diện YOLO",
  robots: { index: false, follow: false },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
