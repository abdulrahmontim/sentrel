import asyncio
import time
from datetime import datetime

import cv2
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.alerts import AlertManager, save_snapshot
from app.config import Settings
from app.detection import detect
from app.telegram import send_telegram
from app.threats import ThreatDetector

alerts = AlertManager()
background_tasks: set[asyncio.Task] = set()

router = APIRouter(prefix="/stream", tags=["Stream"])


@router.get("/health")
async def stream_health():
    return {"status": "ready"}


@router.get("/config")
async def stream_config():
    return {"smoothness": Settings().smooth_playback}


@router.websocket("/ws")
async def camera_ws(websocket: WebSocket):
    await websocket.accept()
    try:
        threats = ThreatDetector()
        while True:
            jpeg_bytes = await websocket.receive_bytes()

            np_arr = np.frombuffer(jpeg_bytes, np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR) if jpeg_bytes else None

            if frame is None:
                await websocket.send_json({"detections": [], "alerts": []})
                continue

            detections = await asyncio.to_thread(detect, frame)

            now = time.monotonic()
            date_now = datetime.now()

            new_alerts = []
            for label in threats.update(detections, now):
                message = f"{label.capitalize()} detected at {date_now.strftime('%Y-%m-%d %H:%M:%S')}"

                if alerts.trigger(label, message, now):
                    path = save_snapshot(frame, label, date_now)

                    task = asyncio.create_task(
                        asyncio.to_thread(send_telegram, message, path)
                    )
                    background_tasks.add(task)
                    task.add_done_callback(background_tasks.discard)

                    new_alerts.append(
                        {"message": message, "image": f"/snapshots/{path.name}"}
                    )

            await websocket.send_json({"detections": detections, "alerts": new_alerts})

    except WebSocketDisconnect:
        print("Camera client disconnected")
