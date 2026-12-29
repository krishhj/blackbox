from contextlib import ExitStack
from fastapi.testclient import TestClient
from app.main import app
from app.room_manager import rooms, create, join
from app.protocol import Settings, Message
from app.game_engine import act, tick
from random import Random
import pytest, time


def test_wire():
    with ExitStack() as stack:
        client = stack.enter_context(TestClient(app))
        info = client.post(
            "/api/rooms", json={"nickname": "Host", "mode": "tournament"}
        ).json()
        r = rooms[info["code"]]
        sockets = {}

        def send(ws, a, **kw):
            ws.send_json(
                dict(
                    request_id=str(time.monotonic_ns()),
                    type=a,
                    round_id=r.round.id if r.round else None,
                    payload=kw,
                )
            )

        def read(ws, event):
            while True:
                packet = ws.receive_json()
                assert packet["type"] != "ERROR", packet
                state = packet["state"]
                if state["status"] not in ("ROUND_RESULTS", "FINISHED"):
                    assert (
                        not {
                            "seed",
                            "puzzle",
                            "truth",
                            "answer",
                            "choice",
                            "ranking",
                            "points",
                            "correct",
                            "best",
                            "awards",
                        }
                        & state.keys()
                    )
                    if state["me"] == r.host:
                        assert (
                            not {"cards", "clues", "log", "votes", "suggestions"}
                            & state.keys()
                        )
                    elif state["status"] == "ACTIVE":
                        p = r.players[state["me"]]
                        t = r.teams[p.team]
                        assert all(
                            c["name"] == p.name or c["shared"] for c in state["clues"]
                        )
                        assert all(
                            e["name"] in [r.players[i].name for i in t.ids]
                            for e in state["log"]
                            + state["suggestions"]
                            + state["clues"]
                        )
                        assert set(state["votes"]) <= set(t.ids)
                        assert all(
                            set(c) == {"id", "rule", "values"}
                            and c["id"] in t.puzzle.cards
                            for c in state["cards"]
                        )
                if packet["type"] == event:
                    return state

        for i in range(5):
            ws = stack.enter_context(
                client.websocket_connect(
                    "/ws/" + r.code, headers={"origin": "http://testserver"}
                )
            )
            if i:
                send(ws, "JOIN_ROOM", nickname="Guest" + str(i))
            else:
                send(ws, "RECONNECT", token=info["token"])
            sockets[read(ws, "STATE_SNAPSHOT")["me"]] = ws
        h = sockets[r.host]
        send(h, "START_GAME", confirm=True)
        read(h, "GAME_STARTED")
        send(h, "NEXT_ROUND")
        read(h, "GAME_STARTED")
        r.deadline = time.monotonic()
        for ws in sockets.values():
            read(ws, "ROUND_STARTED")
        for j, t in enumerate(r.teams.values()):
            a, b = map(sockets.get, t.ids)
            key = next(iter(t.puzzle.cards))
            send(a, "SUGGEST_EXPERIMENT", inputs=["circle", "circle"])
            read(b, "EXPERIMENT_SUGGESTED")
            send(b, "SUGGEST_EXPERIMENT", id=t.ids[0])
            assert read(a, "EXPERIMENT_SUGGESTED")["suggestions"]
            send(a, "RUN_EXPERIMENT", inputs=["circle", "circle"])
            read(b, "EXPERIMENT_RESULT")
            send(a, "SHARE_CLUE", id="0")
            read(b, "CLUE_SHARED")
            send(a, "TOGGLE_MARK", id=key)
            read(b, "MARKS_UPDATED")
            send(a, "CAST_VOTE", id=key)
            read(b, "VOTE_UPDATED")
            send(b, "CAST_VOTE", id=key)
            if j == 0:
                assert read(a, "TEAM_LOCKED")["locked"]
        for ws in sockets.values():
            read(ws, "ROUND_ENDED")


@pytest.mark.parametrize("count", range(2, 7))
def test_casual_sizes(count):
    r, h = create(Settings(nickname="Host", rounds=1))
    for i in range(count - 1):
        join(r, "Guest" + str(i))
    for p in r.players.values():
        p.connected = True

    def apply(p, a, now, **kw):
        act(
            r,
            p,
            Message(
                type=a,
                payload=kw,
                request_id="test",
                round_id=r.round.id if r.round else None,
            ),
            now,
            Random(count),
        )

    apply(h, "START_GAME", 0, confirm=True)
    tick(r, 3)
    t = r.teams["Cipher"]
    for p in list(r.players.values())[: count // 2 + 1]:
        assert r.status == "ACTIVE"
        apply(p, "CAST_VOTE", 4, id=t.puzzle.truth)
    assert r.status == "ROUND_RESULTS" and t.score == 988
    apply(h, "NEXT_ROUND", 5)
    assert r.status == "FINISHED"
