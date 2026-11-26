from pathlib import Path

import cv2
import pytest

from app.server.config import Settings
from app.server.services.video import aggregate_tracks

EX = sorted(Path("app/examples").glob("A2_P1_01_*.jpg"))[0]


def obs(track, labels):
    return [(i, track, c) for i, c in enumerate(labels)]


def test_single_track():
    assert aggregate_tracks(obs(1, ["fan_off"] * 5)) == {"fan_off": 1}


def test_state_majority():
    assert aggregate_tracks(obs(2, ["fan_on"] * 3 + ["fan_off"] * 2)) == {"fan_on": 1}


def test_short_track_dropped():
    assert aggregate_tracks(obs(3, ["light_on"] * 2)) == {}


def test_tie_prefers_on():
    assert aggregate_tracks(obs(4, ["light_on", "light_off"] * 2)) == {"light_on": 1}


def test_type_majority():
    assert aggregate_tracks(obs(5, ["aircon_off"] * 4 + ["fan_off"])) == {"aircon_off": 1}


def test_many_tracks_total():
    o = (obs(1, ["fan_off"] * 5) + obs(2, ["fan_off"] * 4) + obs(3, ["light_on"] * 3)
         + obs(4, ["light_on"] * 2))
    assert aggregate_tracks(o) == {"fan_off": 2, "light_on": 1}


@pytest.fixture(scope="module")
def detector():
    from app.server.services.detect import Detector
    s = Settings(_env_file=None)
    return Detector(s.weights, s.imgsz, s.conf)


@pytest.mark.gpu
def test_static_video(detector, tmp_path):
    img = cv2.imread(str(EX))
    img = cv2.resize(img, (1280, 720))
    p = tmp_path / "v.mp4"
    w = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 10, (1280, 720))
    for _ in range(30):
        w.write(img)
    w.release()
    expected = detector.detect_bgr(img).counts
    r = detector.detect_video_path(p)
    # mp4 nén mất mát: box sát ngưỡng có thể nhấp nháy giữa các khung, nên cho phép lệch 1 mỗi lớp.
    # Điều không được xảy ra là đếm lặp: 30 khung giống nhau không được nhân số thiết bị lên.
    for cls in set(expected) | set(r.counts):
        assert abs(r.counts.get(cls, 0) - expected.get(cls, 0)) <= 1, cls
    assert sum(r.counts.values()) <= sum(expected.values()) + 2
    assert 8 <= r.frames_used <= 10
    assert r.annotated_jpeg[:2] == b"\xff\xd8"


@pytest.mark.gpu
def test_unreadable_video(detector, tmp_path):
    p = tmp_path / "bad.mp4"
    p.write_bytes(b"not a video")
    with pytest.raises(ValueError):
        detector.detect_video_path(p)


@pytest.mark.gpu
def test_pan_video_counts_each_device_once(detector, tmp_path):
    """Lia máy ngang qua phần trên của ảnh (nơi có quạt, đèn): mỗi thiết bị chỉ được đếm một lần.
    Tổng sau gộp phải gần số box nhiều nhất thấy trong một khung, không phải tổng box của mọi khung."""
    im = cv2.imread(str(EX))
    H, W = im.shape[:2]
    w, h = int(W * 0.7), int(H * 0.7)
    p = tmp_path / "pan.mp4"
    vw = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 30, (1280, 720))
    frames = []
    for i in range(240):
        x0 = int((W - w) * i / 239)
        f = cv2.resize(im[0:h, x0:x0 + w], (1280, 720))
        vw.write(f)
        if i % 10 == 0:
            frames.append(f)
    vw.release()
    max_frame = max(len(detector.detect_bgr(f).boxes) for f in frames)
    total_boxes = sum(len(detector.detect_bgr(f).boxes) for f in frames)
    total = sum(detector.detect_video_path(p).counts.values())
    assert max_frame - 2 <= total <= max_frame + 2
    assert total < total_boxes / 5


@pytest.mark.gpu
def test_fan_motion_enabled_static_video_no_false_spin(detector, tmp_path):
    """Bật thử nghiệm quạt quay: video tĩnh không được biến quạt tắt thành quạt quay."""
    img = cv2.resize(cv2.imread(str(EX)), (1280, 720))
    p = tmp_path / "v.mp4"
    w = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 10, (1280, 720))
    for _ in range(30):
        w.write(img)
    w.release()
    detector.fan_motion_threshold = 2.0
    try:
        r = detector.detect_video_path(p)
    finally:
        detector.fan_motion_threshold = None
    assert r.counts.get("fan_on", 0) == 0 and r.counts.get("fan_off", 0) >= 5
    assert r.fan_ratios and max(r.fan_ratios.values()) < 2.0  # tỉ số đã thật sự được tính


def test_settings_fan_motion_off_by_default():
    s = Settings(_env_file=None)
    assert s.fan_motion is False and s.fan_motion_threshold == 2.0
