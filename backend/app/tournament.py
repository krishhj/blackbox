from math import ceil

names = "Cipher Flux Nova Echo Quantum Orbit Prism Vector Helix Pulse Vertex Zenith Lumen Axiom Cobalt".split()


def assign(players, r):
    ids = list(players)
    r.shuffle(ids)
    n = max(2, ceil(len(ids) / 4))
    return {names[i]: ids[i::n] for i in range(n)}


def ranking(teams):
    def key(t):
        return -t.score, -t.correct, t.used, t.elapsed

    rows = []
    prev = None
    for i, t in enumerate(sorted(teams, key=key), 1):
        if key(t) != prev:
            rank = i
        prev = key(t)
        rows.append(
            dict(
                rank=rank,
                name=t.name,
                score=t.score,
                correct=t.correct,
                used=t.used,
                seconds=round(t.elapsed, 2),
            )
        )
    return rows
