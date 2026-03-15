# backend/app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401 — register all models with metadata
from app.config import settings
from app.database import init_db
from app.routers import projects


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.artifact_base_path.mkdir(parents=True, exist_ok=True)
    await init_db()
    yield


app = FastAPI(title="Taska", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
