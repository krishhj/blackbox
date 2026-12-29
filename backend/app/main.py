from contextlib import asynccontextmanager
from pathlib import Path
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .websocket import heartbeat, socket
from .protocol import Settings
from .room_manager import create, rooms, Error, participants, capacity


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(heartbeat())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)
app.websocket("/ws/{code}")(socket)


@app.get("/healthz")
def health():
    return {"ok": True}


@app.post("/api/rooms")
async def new(settings: Settings):
    try:
        if settings.mode == "tournament" and settings.rounds == 1:
            raise HTTPException(422, "Choose 3 or 5 rounds.")
        r, p = create(settings)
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
