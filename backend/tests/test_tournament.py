from app.protocol import Settings, Message
from app.room_manager import create, join
from app.game_engine import act, tick
from app.views import view
from random import Random


def test_delayed_reveal():
    r, h = create(Settings(nickname="Watcher", mode="tournament"))
    for i in range(8):
        join(r, "user" + str(i))
    for p in r.players.values():
        p.connected = True

    def do(p, a, **kw):
        act(
            r,
            p,
            Message(
                type=a,
                payload=kw,
                round_id=r.round.id if r.round else None,
                request_id="t",
            ),
            104 if r.status == "ACTIVE" else 100,
            Random(5),
        )

    do(h, "START_GAME", confirm=True)
    assert r.status == "TEAM_REVEAL"
    do(h, "NEXT_ROUND")
    tick(r, 103)
    a, b = r.teams.values()
    assert set(a.puzzle.cards).isdisjoint(b.puzzle.cards)
    assert "cards" not in view(r, h, 104)
    do(r.players[a.ids[0]], "RUN_EXPERIMENT", inputs=["circle", "circle"])
    for i in a.ids[:3]:
        do(r.players[i], "CAST_VOTE", id=a.puzzle.truth)
    for p in r.players.values():
        state = view(r, p, 104)
        assert (
            not {"seed", "truth", "answer", "points", "ranking", "choice", "best"}
            & state.keys()
        )
        if p.team == b.name:
            assert not state["log"] and not state["votes"] and len(state["clues"]) == 1
    for i in b.ids[:3]:
        do(r.players[i], "CAST_VOTE", id=b.puzzle.truth)
    assert view(r, h, 104)["ranking"][0]["name"] == b.name
    assert view(r, r.players[a.ids[0]], 104)["answer"] == a.puzzle.truth


def test_all_tournament_sizes():
    for n in range(4, 61):
        r, host = create(
            Settings(nickname="Manager", mode="tournament", host_only=False)
        )
        for i in range(1, n):
            join(r, "Player" + str(i))
        for p in r.players.values():
            p.connected = True

        def move(p, a, **kw):
            act(
                r,
                p,
                Message(
                    type=a,
                    request_id="t",
                    round_id=r.round.id if r.round else None,
                    payload=kw,
                ),
                now,
                Random(n),
            )

        now = 0
        move(host, "START_GAME", confirm=True)
        for number in (1, 2, 3):
            move(host, "NEXT_ROUND")
            now += 3
            tick(r, now)
            assert r.round.number == number
            for t in r.teams.values():
                assert all(view(r, r.players[i], now)["clues"] for i in t.ids)
                for i in t.ids[: len(t.ids) // 2 + 1]:
                    move(r.players[i], "CAST_VOTE", id=t.puzzle.truth)
            assert r.status == "ROUND_RESULTS"
            now += 1
        move(host, "NEXT_ROUND")
        assert r.status == "FINISHED" and all(
            row["correct"] == 3 and row["rank"] == 1
            for row in view(r, host, now)["ranking"]
        )


def test_missing_host():
    r, h = create(Settings(nickname="Host", mode="tournament"))
    for i in range(4):
        join(r, "Seat" + str(i)).connected = True
    act(
        r,
        h,
        Message(type="START_GAME", request_id="s", payload={"confirm": True}),
        0,
        Random(1),
    )
    h.disconnected_at = 0
    tick(r, 29)
    assert not r.deadline
    tick(r, 30)
    assert r.deadline == 50
    h.connected = True
    tick(r, 31)
    assert not r.deadline
    h.connected = False
    h.disconnected_at = 32
    tick(r, 62)
    tick(r, 82)
    assert r.status == "COUNTDOWN"
