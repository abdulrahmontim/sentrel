from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.alerts import SNAPSHOT_DIR
from app.routes import stream

app = FastAPI(title="Sentrel Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stream.router)

app.mount("/snapshots", StaticFiles(directory=SNAPSHOT_DIR), name="snapshots")
