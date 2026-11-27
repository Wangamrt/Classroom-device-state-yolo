"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

/** Tải lại dữ liệu trang định kỳ để thấy cảnh báo mới mà không cần bấm F5. */
export default function AutoRefresh({ seconds = 15 }: { seconds?: number }) {
  const router = useRouter();
  useEffect(() => {
    const id = setInterval(() => {
      if (document.visibilityState === "visible") router.refresh();
    }, seconds * 1000);
    return () => clearInterval(id);
  }, [router, seconds]);
  return null;
}
