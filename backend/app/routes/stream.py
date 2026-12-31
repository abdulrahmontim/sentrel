import asyncio
from app.config import Settings
from app.detection import detect
import cv2
import numpy as np
from fastapi import APIRouter, WebSocket, WebSocketDisconnect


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
        while True:
            jpeg_bytes = await websocket.receive_bytes()
            
            np_arr = np.frombuffer(jpeg_bytes, np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
            
            if frame is None:
                await websocket.send_json({"detections": []})
                continue
            
            detections = await asyncio.to_thread(detect, frame)
            await websocket.send_json({"detections": detections})
            
            # ok, encoded = cv2.imencode(".jpg", frame)
            # if ok:
            #     await websocket.send_bytes(encoded.tobytes())
    
    except WebSocketDisconnect:
        print("Camera client disconnected")