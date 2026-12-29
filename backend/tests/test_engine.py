from app.puzzle_generator import *
from app.scoring import score
from app.game_engine import majority
from app.tournament import assign, ranking
from types import SimpleNamespace
import pytest


def test_rules():
    assert [fn([2, 3, 2], True, 5) for fn in rules] == [7, 12, 12, 12, 9, 12, 2, 14]
    assert list(rules)[5]([2, 3], False, 0) == 5
    assert score(True, 3, 25.99) == 700 and score(False, 5, 120) == 0
    for n in range(1, 7):
        for i in range(n + 1):
            assert majority(dict.fromkeys(range(i), "a"), range(n))[1] == (
                "a" if i > n / 2 else None
            )
    for n in range(4, 61):
        teams = assign(range(n), Random(n))
        sizes = list(map(len, teams.values()))
        assert (
            sorted(sum(teams.values(), [])) == list(range(n))
            and max(sizes) - min(sizes) <= 1
            and len(teams) == max(2, (n + 3) // 4)
        )
    ts = [
        SimpleNamespace(name=str(i), score=s, correct=c, used=u, elapsed=e)
        for i, (s, c, u, e) in enumerate(
            [
                (1, 2, 1, 1),
                (2, 1, 1, 1),
                (2, 2, 2, 1),
                (2, 2, 1, 2),
                (2, 2, 1, 1),
                (2, 2, 1, 1),
            ]
        )
    ]
    assert [(x["name"], x["rank"]) for x in ranking(ts)] == list(
        zip("453210", [1, 1, 3, 4, 5, 6])
    )


@pytest.mark.parametrize("level", levels)
@pytest.mark.parametrize("count", range(3, 7))
def test_seeds(level, count):
    n, f, H, b, d, S, limit = levels[level]
    base = high = low = 0
    for seed in range(1000):
        p = generate(level, count, seed)
        allcards = list(p.cards.values())
        truth = p.cards[p.truth]
        live = p.survivors()
        assert (
            len(set(map(signature, allcards))) == H
            and truth in live
            and S <= len(live) < H
        )
        assert len({tuple(sorted(x)) for x in p.clues}) == count
        share, ok = metrics(list(map(signature, live)), b)
        assert ok and share <= limit
        q = p.shuffle(Random(seed))
        assert [truth.run(x) for x in p.clues] == [
            q.cards[q.truth].run(x) for x in q.clues
        ]
        assert len(q.survivors()) == len(live)

        def sim(h):
            return sum(
                (h.family == a.family)
                + (h.k == a.k)
                + sum(i == j for i, j in zip(h.values, a.values))
                for a in allcards
            )

        base += 1 / len(live)
        high += max(live, key=sim) == truth
        low += min(live, key=sim) == truth
    print(level, count, base / 1000, high / 1000, low / 1000)
    assert max(high, low) <= base + 150


def test_reserves():
    from app.fallback import reserve

    for l in levels:
        for c in range(3, 7):
            for s in range(12):
                assert reserve(l, c, s) in [generate(l, c, i) for i in range(3)]
