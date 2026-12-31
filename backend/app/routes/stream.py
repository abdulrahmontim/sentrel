from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import cv2
import numpy as np
import time
from  datetime import datetime

from app.config import Settings
from app.detection import detect
from app.threats import ThreatDetector
from app.alerts import AlertManager

alerts = AlertManager()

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
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if frame is None:
                await websocket.send_json({"detections": []})
                continue
            
            detections = await asyncio.to_thread(detect, frame)
            
            now = time.monotonic()
            date_now = datetime.now()
            for label in threats.update(detections, now):
                alerts.trigger(label, f"{label.capitalize()} detected at {date_now.strftime('%Y-%m-%d %H:%M:%S')}", now)
            
            await websocket.send_json({"detections": detections})
    
    except WebSocketDisconnect:
        print("Camera client disconnected")