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
        model.predict(frame, conf=0.4, imgsz=320, verbose=False)
        )
    # return results[0].plot()
    boxes = results[0].boxes
    if boxes is None:
        return []
    
    return [
        {
            "label": model.names[int(box.cls)],
            "confidence": round(float(box.conf), 2),
            "box": [ round(v) for v in box.xyxy[0].tolist() ]
        }
        for box in boxes
    ]


if __name__ == "__main__":
    import cv2
    from ultralytics.utils import ASSETS
    
    image = cv2.imread(str(ASSETS / "bus.jpg"))
    if image is None:
        raise FileNotFoundError("Could not open image")
    # cv2.imwrite("/tmp/result.jpg", detect(image))
    # print("Saved /tmp/result.jpg")
    print(detect(image))