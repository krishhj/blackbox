from app.main import app
from fastapi.testclient import TestClient
from app.room_manager import rooms
import time


def msg(a, r=None, **payload):
    return dict(
        type=a, round_id=r, request_id=str(time.monotonic_ns()), payload=payload
    )


def get(ws, event):
    while True:
        j = ws.receive_json()
        if j["type"] == event:
            return j
        assert j["type"] != "ERROR", j


def test_round():
    with TestClient(app) as c:
        info = c.post("/api/rooms", json={"nickname": "Host", "rounds": 1}).json()
        path = "/ws/" + info["code"]
        r = rooms[info["code"]]
        with (
            c.websocket_connect(path, headers={"origin": "http://testserver"}) as a,
            c.websocket_connect(path, headers={"origin": "http://testserver"}) as b,
        ):
            a.send_json(msg("RECONNECT", token=info["token"]))
            get(a, "STATE_SNAPSHOT")
            b.send_json(msg("JOIN_ROOM", nickname="Alex"))
            get(b, "STATE_SNAPSHOT")
            b.send_json(msg("START_GAME", confirm=True))
            assert get(b, "ERROR")["code"] == "HOST"
            a.send_json(msg("START_GAME", confirm=True))
            get(a, "GAME_STARTED")
            r.deadline = time.monotonic()
            x, y = [get(w, "ROUND_STARTED")["state"] for w in (a, b)]
            assert len(x["clues"]) == 2 and len(y["clues"]) == 1 and "answer" not in x
            rid = x["round_id"]
            test = msg("RUN_EXPERIMENT", rid, inputs=["circle", "circle"])
            a.send_json(test)
            a.send_json(test)
            for w in (a, a, b):
                assert get(w, "EXPERIMENT_RESULT")["state"]["credits"] == 4
            b.send_json(msg("RUN_EXPERIMENT", rid, **test["payload"]))
            assert get(b, "ERROR")["code"] == "REPEAT"
            for w in (a, b):
                w.send_json(msg("CAST_VOTE", rid, id=x["cards"][0]["id"]))
            for w in (a, b):
                assert (
                    get(w, "ROUND_ENDED")["state"]["answer"]
                    == r.teams["Cipher"].puzzle.truth
                )
            a.send_json(msg("NEXT_ROUND", rid))
            get(b, "GAME_ENDED")
