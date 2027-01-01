from pathlib import Path

import cv2
import pytest

MODEL_PATH = Path(__file__).parents[1] / "models" / "yolov8n.pt"


@pytest.mark.slow
@pytest.mark.skipif(
    not MODEL_PATH.exists(), reason="models/yolov8n.pt is not on this computer"
)
def test_detect_finds_a_person_in_a_real_photo():
    # Imported here, not at the top, because these lines load YOLO.
    from ultralytics.utils import ASSETS

    from app.detection import detect

    detections = detect(cv2.imread(str(ASSETS / "bus.jpg")))

    assert "person" in [detection["label"] for detection in detections]
