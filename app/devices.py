"""Bảng thiết bị dùng chung cho app Gradio và server cảnh báo."""

DEVICES = {  # loại: (tên hiển thị, công suất ước tính W) – chỉnh lại theo thực tế nếu cần
    "aircon": ("Điều hòa", 1000),
    "board": ("Bảng chiếu / máy chiếu", 250),
    "fan": ("Quạt trần", 60),
    "light": ("Đèn", 36),
}


def devices_on(counts: dict[str, int]) -> dict[str, int]:
    """Số thiết bị đang bật theo loại, bỏ loại bằng 0. counts đếm theo lớp, ví dụ {"fan_on": 2}."""
    return {k: counts.get(f"{k}_on", 0) for k in DEVICES if counts.get(f"{k}_on", 0) > 0}


def total_watt(counts: dict[str, int]) -> int:
    return sum(counts.get(f"{k}_on", 0) * w for k, (_, w) in DEVICES.items())


def summary_rows(counts: dict[str, int]) -> list[dict]:
    rows = []
    for k, (label, w) in DEVICES.items():
        on, off = counts.get(f"{k}_on", 0), counts.get(f"{k}_off", 0)
        if on + off:
            rows.append({"type": k, "label": label, "on": on, "off": off, "watt": on * w})
    return rows
