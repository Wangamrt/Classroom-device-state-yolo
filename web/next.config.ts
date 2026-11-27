import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Driver PostgreSQL chạy phía server, không cần gói vào bundle.
  serverExternalPackages: ["pg"],
  poweredByHeader: false,
};

export default nextConfig;
