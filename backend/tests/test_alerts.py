from datetime import datetime

import cv2
import numpy as np

from app import alerts
from app.alerts import AlertManager, save_snapshot


def test_first_alert_fires():
    manager = AlertManager(alert_gap_secs=30)

    assert manager.trigger("person", "Person detected", now=100) is True


def test_repeat_inside_the_gap_does_not_fire():
    manager = AlertManager(alert_gap_secs=30)
    manager.trigger("person", "Person detected", now=100)

    assert manager.trigger("person", "Person detected", now=129) is False


def test_fires_again_once_the_gap_has_passed():
    manager = AlertManager(alert_gap_secs=30)
    manager.trigger("person", "Person detected", now=100)

    assert manager.trigger("person", "Person detected", now=130) is True


def test_a_blocked_repeat_does_not_make_the_gap_longer():
    manager = AlertManager(alert_gap_secs=30)
    manager.trigger("person", "Person detected", now=100)
    manager.trigger("person", "Person detected", now=120)

    assert manager.trigger("person", "Person detected", now=130) is True


def test_one_label_does_not_block_another():
    manager = AlertManager(alert_gap_secs=30)
    manager.trigger("person", "Person detected", now=100)

    assert manager.trigger("vehicle", "Vehicle detected", now=101) is True


def test_save_snapshot_writes_a_readable_jpeg(tmp_path, monkeypatch):
    monkeypatch.setattr(alerts, "SNAPSHOT_DIR", tmp_path)
    frame = np.zeros((48, 64, 3), dtype=np.uint8)

    path = save_snapshot(frame, "person", datetime(2026, 1, 2, 3, 4, 5))

    assert path == tmp_path / "2026-01-02_03-04-05_person.jpg"
    assert path.read_bytes().startswith(
        b"\xff\xd8"
    )  # every JPEG starts with these bytes
    assert cv2.imread(str(path)).shape == (48, 64, 3)
