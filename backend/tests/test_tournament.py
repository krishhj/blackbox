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
