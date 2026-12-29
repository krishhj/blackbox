import asyncio
import os
import time
from contextlib import AsyncExitStack

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from .game_engine import dispatch, tick
from .protocol import Message
from .room_manager import Error, check, join, rooms
from .views import view

connections = {}
messages = {
    "INVALID": "No room with that code. Check the letters and try again.",
    "DUPLICATE": "Someone here already uses that name. Pick another.",
    "STARTED": "This game has already started. Ask the host for the next one.",
    "FULL": "This room is full.",
    "EMPTY": "No experiments left. You can still discuss and vote.",
    "REPEAT": "Your team already tested that. No credit used.",
    "GONE": "This room no longer exists. Create a new one.",
    "REMOVED": "You were removed by the host.",
    "HOST": "Only the host can do that.",
    "STALE": "This round has ended.",
    "CARD": "Unknown card.",
    "RATE": "Slow down and try again.",
    "BAD": "Check your input. Names need 2–16 visible characters.",
}


def error(code):
    return dict(
        type="ERROR",
        code=code,
        message=messages.get(code, "That action is unavailable now."),
    )


def send(p, event, **kwargs):
    if p.id in connections:
        q = connections[p.id][1]
        if not q.full():
            q.put_nowait(dict(type=event, **kwargs))
        else:
            asyncio.create_task(connections[p.id][0].close(code=1013))


def broadcast(r, event, actor=None, request_id=None, only=False):
    now = time.monotonic()
    for p in r.players.values():
        if not p.connected or only and actor != p:
            continue
        if (
            actor
            and event
            in (
                "CLUE_SHARED",
                "EXPERIMENT_RESULT",
                "MARKS_UPDATED",
                "VOTE_UPDATED",
                "TEAM_LOCKED",
                "EXPERIMENT_SUGGESTED",
            )
            and actor.team != p.team
        ):
            if p.id == r.host and event in ("VOTE_UPDATED", "TEAM_LOCKED"):
                send(p, "ROOM_UPDATED", state=view(r, p, now))
            continue
        send(
            p,
            event,
            state=view(r, p, now),
            request_id=request_id if actor == p else None,
        )


async def writer(ws, q):
    while True:
        await ws.send_json(await q.get())


async def heartbeat():
    while True:
        await asyncio.sleep(0.1)
        for r in list(rooms.values()):
            now = time.monotonic()
            if now - r.last_activity > 1800:
                del rooms[r.code]
                for p in r.players.values():
                    if p.connected:
                        asyncio.create_task(connections[p.id][0].close(code=1001))
                continue
            async with AsyncExitStack() as stack:
                for team in r.teams.values():
                    await stack.enter_async_context(team.lock)
                event = tick(r, now)
            if event:
                broadcast(r, event)


async def socket(ws: WebSocket, code: str):
    origin = ws.headers.get("origin")
    if not origin or origin not in (
        os.getenv("PUBLIC_ORIGIN") or "https://" + ws.headers["host"],
        "http://" + ws.headers["host"]
        if ws.url.scheme == "ws" and not os.getenv("PUBLIC_ORIGIN")
        else "",
    ):
        return await ws.close()
    await ws.accept()
    r = rooms.get(code)
    p = None
    task = None
    start = time.monotonic()
    count = 0
    try:
        while True:
            raw = await asyncio.wait_for(ws.receive_text(), 55 if p else 10)
            try:
                if time.monotonic() - start >= 1:
                    start = time.monotonic()
                    count = 0
                count += 1
                check(count <= 15, "RATE")
                check(len(raw.encode()) <= 4096, "BAD")
                m = Message.model_validate_json(raw)
                a = m.type
                b = m.payload
                if not p:
                    check(r, "GONE" if a == "RECONNECT" else "INVALID")
                    if a == "JOIN_ROOM":
                        p = join(r, b.nickname)
                    elif a == "RECONNECT":
                        p = next(
                            (v for v in r.players.values() if v.token == b.token), None
                        )
                        check(p, "REMOVED")
                    else:
                        raise Error("BAD")
                    if p.connected:
                        asyncio.create_task(connections[p.id][0].close(code=4001))
                    q = asyncio.Queue(80)
                    connections[p.id] = (ws, q)
                    task = asyncio.create_task(writer(ws, q))
                    p.connected = True
                    p.disconnected_at = 0
                    p.connected_at = time.monotonic()
                    send(
                        p,
                        "STATE_SNAPSHOT",
                        state=view(r, p, time.monotonic()),
                        token=p.token,
                    )
                    broadcast(r, "ROOM_UPDATED")
                    r.last_activity = time.monotonic()
                    continue
                if connections.get(p.id, (None,))[0] != ws:
                    return
                if a == "PING":
                    send(p, "PONG", server_now=time.monotonic())
                    continue
                if p.id not in r.players:
                    return
                event, err, repeat = await dispatch(r, p, m)
                if (
                    not err
                    and not repeat
                    and a == "KICK_PLAYER"
                    and b.id in connections
                ):
                    victim = connections[b.id][0]
                    asyncio.create_task(victim.close(code=4003))
                if err:
                    send(
                        p,
                        **{
                            "event": "ERROR",
                            "code": err,
                            "message": error(err)["message"],
                            "request_id": m.request_id,
                        },
                    )
                else:
                    r.last_activity = time.monotonic()
                    broadcast(r, event, p, m.request_id, repeat)
            except (ValidationError, Error) as e:
                await ws.send_json(error(str(e) if isinstance(e, Error) else "BAD"))
                if not p:
                    return await ws.close()
    except (WebSocketDisconnect, TimeoutError, RuntimeError, KeyError):
        pass
    finally:
        if task:
            task.cancel()
        if p and connections.get(p.id, (None,))[0] == ws:
            del connections[p.id]
            p.connected = False
            p.disconnected_at = time.monotonic()
            broadcast(r, "ROOM_UPDATED")
