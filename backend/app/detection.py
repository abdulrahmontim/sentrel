from typing import cast
from pathlib import Path

import numpy as np
from ultralytics import YOLO
from ultralytics.engine.results import Results

MODEL_PATH = Path(__file__).parents[1] / "models" / "yolov8n.pt"
model = YOLO(MODEL_PATH)


def detect(frame: np.ndarray):
    results = cast(
        list[Results],
        model.predict(frame, conf=0.5, imgsz=320, verbose=False)
        )
    return results[0].plot()


if __name__ == "__main__":
    import cv2
    from ultralytics.utils import ASSETS
    
    image = cv2.imread(str(ASSETS / "bus.jpg"))
    if image is None:
        raise FileNotFoundError("Could not open image")
    cv2.imwrite("/tmp/result.jpg", detect(image))
    print("Saved /tmp/result.jpg")