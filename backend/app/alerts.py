from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

SNAPSHOT_DIR = Path(__file__).parents[1] / "snapshots"
SNAPSHOT_DIR.mkdir(exist_ok=True)


class AlertManager:
    def __init__(self, alert_gap_secs: float = 30):
        self.alert_gap_secs = alert_gap_secs
        self.last_alert: dict[str, float] = {}

    def trigger(self, label: str, message: str, now: float) -> bool:
        if (
            label in self.last_alert
            and now - self.last_alert[label] < self.alert_gap_secs
        ):
            return False
        self.last_alert[label] = now
        print(f"ALERT: {message}")
        return True


def save_snapshot(frame: np.ndarray, label: str, taken_at: datetime):
    path = SNAPSHOT_DIR / f"{taken_at:%Y-%m-%d_%H-%M-%S}_{label}.jpg"
    cv2.imwrite(str(path), frame)
    return path
