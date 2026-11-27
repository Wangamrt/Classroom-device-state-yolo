// Giữ trùng với app/devices.py ở server Python.
export const DEVICES: Record<string, { label: string; watt: number }> = {
  aircon: { label: "Điều hòa", watt: 1000 },
  board: { label: "Bảng chiếu / máy chiếu", watt: 250 },
  fan: { label: "Quạt trần", watt: 60 },
  light: { label: "Đèn", watt: 36 },
};

export function deviceLabel(type: string): string {
  return DEVICES[type]?.label ?? type;
}

/** "Điều hòa: 1, Đèn: 4" theo thứ tự cố định của DEVICES (loại lạ xếp cuối). */
export function devicesText(on: Record<string, number>): string {
  const rank = (k: string) => {
    const i = Object.keys(DEVICES).indexOf(k);
    return i < 0 ? Number.MAX_SAFE_INTEGER : i;
  };
  return Object.entries(on)
    .sort(([a], [b]) => rank(a) - rank(b))
    .map(([k, n]) => `${deviceLabel(k)}: ${n}`)
    .join(", ");
}
