from app.server.config import Settings


def test_defaults():
    s = Settings(_env_file=None)
    assert s.imgsz == 960
    assert s.conf == 0.25
    assert s.grace_minutes == 15
    assert s.cooldown_minutes == 30
    assert s.demo_mode is False
    assert s.weights.name == "best.pt" and s.weights.exists()
    assert s.max_image_mb == 15 and s.max_video_mb == 60
