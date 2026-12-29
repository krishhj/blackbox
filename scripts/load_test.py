"""Run against a local single-worker server. No server internals or test endpoints."""

import asyncio, json, sys, time, statistics
from uuid import uuid4
from contextlib import AsyncExitStack
import httpx, websockets

base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
samples = []


async def send(w, a, rid=None, **payload):
    key = uuid4().hex
    await w.send(
        json.dumps(dict(type=a, round_id=rid, request_id=key, payload=payload))
    )
    return key


async def wait(w, event, key=None):
    async with asyncio.timeout(25):
        while True:
            m = json.loads(await w.recv())
            if m["type"] == "ERROR":
                raise ValueError(m["message"])
            if m["type"] == event and (key is None or m["request_id"] == key):
                return m["state"]


async def main():
    r = httpx.post(
        base + "/api/rooms", json=dict(nickname="Moderator", mode="tournament")
    ).json()
    async with AsyncExitStack() as stack:

        async def connect(i):
            w = await stack.enter_async_context(
                websockets.connect(
                    base.replace("http", "ws") + "/ws/" + r["code"],
                    origin=base,
                    max_queue=128,
                )
            )
            if i:
                await send(w, "JOIN_ROOM", nickname="User" + str(i))
            else:
                await send(w, "RECONNECT", token=r["token"])
            await wait(w, "STATE_SNAPSHOT")
            return w

        host = await connect(0)
        players = await asyncio.gather(*(connect(i) for i in range(1, 61)))
        await send(host, "START_GAME", confirm=True)
        reveal = await wait(host, "GAME_STARTED")
        assert len(reveal["dashboard"]) == 15
        await send(host, "NEXT_ROUND")
        for round_number in range(3):
            states = await asyncio.gather(*(wait(w, "ROUND_STARTED") for w in players))

            async def experiment(w, s):
                idx = [p["id"] for p in s["players"] if p["team"] == s["team"]].index(
                    s["me"]
                )
                x = ["circle", "diamond", "triangle"]
                start = time.perf_counter()
                key = await send(
                    w, "RUN_EXPERIMENT", s["round_id"], inputs=[x[idx // 3], x[idx % 3]]
                )
                await wait(w, "EXPERIMENT_RESULT", key)
                samples.append((time.perf_counter() - start) * 1000)

            await asyncio.gather(*(experiment(w, s) for w, s in zip(players, states)))
            for w, s in zip(players, states):
                ids = [p["id"] for p in s["players"] if p["team"] == s["team"]]
                if s["me"] in ids[:3]:
                    await send(w, "CAST_VOTE", s["round_id"], id=s["cards"][0]["id"])
            await wait(host, "ROUND_ENDED")
            await send(host, "NEXT_ROUND", states[0]["round_id"])
        result = await wait(host, "GAME_ENDED")
        assert len(result["ranking"]) == 15 and all(
            t["used"] == 12 for t in result["ranking"]
        )
        print(
            f"60 players + host, 15 teams, 3 rounds, {len(samples)} experiment acknowledgements, median {statistics.median(samples):.1f} ms, p95 {statistics.quantiles(samples, n=100)[94]:.1f} ms, max {max(samples):.1f} ms, 0 errors"
        )


if __name__ == "__main__":
    asyncio.run(main())
