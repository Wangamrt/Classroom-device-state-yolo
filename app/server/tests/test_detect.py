import io
from pathlib import Path

import pytest
from PIL import Image

from app.server.config import Settings

EX = sorted(Path("app/examples").glob("A2_P1_01_*.jpg"))[0]
# Kết quả của models/best.pt hiện tại (E3 + dữ liệu làm giàu D3, seed 0) trên ảnh mẫu, dùng để phát hiện thay đổi
# ngoài ý muốn trong pipeline. Không phải nhãn thật: nhãn thật có aircon_on 2, fan_off 5, fan_on 1, light_off 3.
EXPECTED = {"aircon_off": 1, "fan_off": 5, "light_off": 3}

pytestmark = pytest.mark.gpu


@pytest.fixture(scope="module")
def detector():
    from app.server.services.detect import Detector
    s = Settings(_env_file=None)
    return Detector(s.weights, s.imgsz, s.conf)


def test_example_counts(detector):
    r = detector.detect_bytes(EX.read_bytes())
    assert r.counts == EXPECTED
    assert len(r.boxes) == sum(EXPECTED.values())
    assert r.annotated_jpeg[:2] == b"\xff\xd8" and r.ms > 0


def test_exif_rotation(detector):
    """Ảnh dọc từ điện thoại: pixel bị xoay, kèm cờ EXIF Orientation=6 (cần xoay 90° theo chiều kim đồng hồ)."""
    img = Image.open(EX)
    rotated = img.transpose(Image.Transpose.ROTATE_90)  # xoay ngược chiều kim đồng hồ 90°
    exif = Image.Exif()
    exif[0x0112] = 6
    buf = io.BytesIO()
    rotated.save(buf, "JPEG", quality=95, exif=exif.tobytes())
    r = detector.detect_bytes(buf.getvalue())
    assert r.width > r.height
    assert r.counts == EXPECTED


def test_bad_bytes(detector):
    with pytest.raises(ValueError):
        detector.detect_bytes(b"xx")
