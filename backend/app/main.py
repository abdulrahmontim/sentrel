from fastapi import FastAPI
from app.routes import stream
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Sentrel Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stream.router)