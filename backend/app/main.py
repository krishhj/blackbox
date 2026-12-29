import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .game_engine import solo
from .protocol import Settings
from .room_manager import Error, capacity, create, participants, rooms
from .websocket import heartbeat, socket


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(heartbeat())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=700)
app.websocket("/ws/{code}")(socket)


@app.get("/healthz")
def health():
    return {"ok": True}


@app.post("/api/rooms")
async def new(settings: Settings):
    try:
        if settings.mode == "tournament" and settings.rounds == 1:
            raise HTTPException(422, "Choose 3 or 5 rounds.")
        if settings.mode == "solo":
            settings = Settings(
                nickname="Investigator", mode="solo", rounds=1, difficulty="beginner"
            )
        r, p = create(settings)
        if settings.mode == "solo":
            solo(r)
    except Error:
        raise HTTPException(503, "Room limit reached.")
    return dict(code=r.code, token=p.token)


@app.get("/api/rooms/{code}")
async def exists(code: str):
    r = rooms.get(code)
    return dict(
        exists=bool(r),
        joinable=bool(r and r.status == "LOBBY" and len(participants(r)) < capacity(r)),
    )


dist = Path(__file__).resolve().parents[2] / "frontend/dist"
app.mount("/assets", StaticFiles(directory=dist / "assets", check_dir=False))


@app.get("/{path:path}")
async def spa(path: str):
    return FileResponse(
        dist / ("favicon.svg" if path == "favicon.svg" else "index.html")
    )
