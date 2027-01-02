import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.alerts import SNAPSHOT_DIR
from app.routes import stream


@asynccontextmanager
async def lifespan(app: FastAPI):
    worker = asyncio.create_task(stream.outbox.run())
    yield
    worker.cancel()


app = FastAPI(title="Sentrel Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stream.router)

app.mount("/snapshots", StaticFiles(directory=SNAPSHOT_DIR), name="snapshots")
