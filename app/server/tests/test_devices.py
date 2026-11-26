from app.devices import devices_on, summary_rows, total_watt

COUNTS = {"aircon_on": 1, "aircon_off": 2, "fan_off": 6, "light_on": 0}


def test_devices_on():
    assert devices_on(COUNTS) == {"aircon": 1}
    assert devices_on({}) == {}


def test_total_watt():
    assert total_watt(COUNTS) == 1000
    assert total_watt({"light_on": 3, "fan_on": 2}) == 3 * 36 + 2 * 60


def test_summary_rows():
    rows = summary_rows(COUNTS)
    assert [r["type"] for r in rows] == ["aircon", "fan"]
    assert rows[0] == {"type": "aircon", "label": "Điều hòa", "on": 1, "off": 2, "watt": 1000}
