import pytest, asyncio
from app.game_engine import dispatch, tick, eligible
from app.room_manager import create, join
from app.protocol import Settings, Message


def request(r, a, req, **kw):
    return Message(
        type=a, request_id=req, round_id=r.round.id if r.round else None, payload=kw
    )


async def setup():
    r, p = create(Settings(nickname="Host"))
    q = join(r, "Guest")
    p.connected = q.connected = True
    await dispatch(r, p, request(r, "START_GAME", "start", confirm=True), lambda: 0)
    tick(r, 3)
    return r, p, q, r.teams["Cipher"]


@pytest.mark.asyncio
async def test_last_credit():
    r, p, q, t = await setup()
    t.credits = 1

    async def run(u, x):
        return await dispatch(
            r, u, request(r, "RUN_EXPERIMENT", "1", inputs=[x, x]), lambda: 4
        )

    results = await asyncio.gather(run(p, "diamond"), run(q, "circle"))
    assert (
        {x[1] for x in results} == {None, "EMPTY"} and not t.credits and len(t.log) == 1
    )
    assert (await run(p, "diamond"))[2]
    assert (
        await dispatch(
            r, q, request(r, "CAST_VOTE", "2", id=t.puzzle.truth), lambda: 123
        )
    )[1]
    assert tick(r, 123) == "ROUND_ENDED" and t.points == 0 and t.taken == 120


@pytest.mark.asyncio
async def test_offline():
    r, p, q, t = await setup()
    for i, k in enumerate(list(t.puzzle.cards)[:2]):
        await dispatch(r, q, request(r, "CAST_VOTE", str(i), id=k), lambda: 4)
    assert t.votes[q.id] == k
    p.connected = False
    p.disconnected_at = 5
    tick(r, 14)
    assert not t.shared
    tick(r, 15)
    assert t.shared == {"0", "2"} and len(eligible(r, t, 19)) == 2
    tick(r, 20)
    assert t.choice == k
    tick(r, 35)
    assert r.host == q.id
    p.connected = True
    assert len(eligible(r, t, 36)) == 2
