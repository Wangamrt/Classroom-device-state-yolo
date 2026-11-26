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
