import cv2
import numpy as np

from app.server.services.fan_motion import apply_fan_motion, motion_ratio

BOX = (100, 100, 200, 200)


def scene(angle: float, shift: int = 0) -> np.ndarray:
    rng = np.random.default_rng(0)
    bg = (rng.random((300, 300)) * 255).astype(np.uint8)  # nền có kết cấu, đứng yên
    bg = cv2.GaussianBlur(bg, (5, 5), 0)
    cv2.circle(bg, (150, 150), 45, 40, -1)
    for k in range(3):  # 3 cánh quạt
        a = np.deg2rad(angle + 120 * k)
        cv2.line(bg, (150, 150), (int(150 + 44 * np.cos(a)), int(150 + 44 * np.sin(a))), 230, 9)
    if shift:
        bg = np.roll(bg, shift, axis=1)
    return bg


def test_spinning_fan_has_high_ratio():
    assert motion_ratio(scene(0), scene(40), BOX) > 2


def test_camera_shake_has_low_ratio():
    assert motion_ratio(scene(0), scene(0, shift=3), BOX) < 1.5


def test_static_scene_is_not_motion():
    assert motion_ratio(scene(0), scene(0), BOX) < 1.5


def test_box_at_image_edge_does_not_crash():
    r = motion_ratio(scene(0), scene(40), (0, 0, 60, 60))
    assert np.isfinite(r)


def test_apply_fan_motion_overrides_spinning_tracks():
    obs = [(i, 1, "fan_off") for i in range(4)] + [(i, 2, "fan_off") for i in range(4)] + [(i, 3, "light_on") for i in range(4)]
    out = apply_fan_motion(obs, {1: [3.0, 2.5, 4.0], 2: [1.0, 1.2, 0.9], 3: [9.0, 9.0]}, threshold=2.0)
    assert {c for _, t, c in out if t == 1} == {"fan_on"}
    assert {c for _, t, c in out if t == 2} == {"fan_off"}
    assert {c for _, t, c in out if t == 3} == {"light_on"}  # chỉ áp dụng cho quạt
