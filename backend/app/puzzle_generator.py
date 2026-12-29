import logging
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from random import Random

from .machines import Card, rules

# symbols, families, cards, credits, duration, survivors, one-test limit
levels = {
    "beginner": (3, 3, 4, 5, 120, 2, 0.75),
    "intermediate": (4, 5, 5, 4, 90, 3, 0.65),
    "advanced": (4, 8, 6, 4, 90, 3, 0.50),
}
spaces = {
    n: [x for size in (2, 3) for x in product(range(n), repeat=size)] for n in (3, 4)
}


@lru_cache(100000)
def signature(h):
    return tuple(h.run(x) for x in spaces[len(h.values)])


def partitions(rows):
    for col in zip(*rows):
        groups = {}
        for y, row in zip(col, rows):
            groups.setdefault(y, []).append(row)
        yield list(groups.values())


def solvable(rows, depth):
    if len(rows) == 1:
        return True
    if not depth:
        return False
    return any(
        len(g) > 1 and all(solvable(sub, depth - 1) for sub in g)
        for g in partitions(rows)
    )


def metrics(rows, budget):
    single = sum(len(g) == len(rows) for g in partitions(rows))
    return single / len(rows[0]), bool(single) or solvable(rows, budget - 2)


@dataclass
class Puzzle:
    cards: dict
    truth: str
    clues: list

    def survivors(self, extra=()):
        return [
            h
            for h in self.cards.values()
            if all(
                h.run(x) == self.cards[self.truth].run(x) for x in [*self.clues, *extra]
            )
        ]

    def best(self):
        rows = list(map(signature, self.survivors()))
        return min(
            zip(spaces[len(self.cards[self.truth].values)], partitions(rows)),
            key=lambda pair: sum(len(g) ** 2 for g in pair[1]),
        )[0]

    def shuffle(self, r):
        order = list(range(len(self.cards[self.truth].values)))
        r.shuffle(order)
        keys = list(self.cards)
        r.shuffle(keys)
        ids = {k: r.randbytes(8).hex() for k in keys}
        return Puzzle(
            {
                ids[k]: Card(h.family, tuple(h.values[i] for i in order), h.k)
                for k in keys
                for h in [self.cards[k]]
            },
            ids[self.truth],
            [tuple(order.index(i) for i in x) for x in self.clues],
        )


def generate(level, count, seed, attempts=2000):
    n, f, H, b, _, S, limit = levels[level]
    space = spaces[n]
    families = list(rules)[:f]
    r = Random(seed)

    def random_hypothesis(fn=None, v=()):
        fn = fn or r.choice(families)
        a, p, _ = rules[fn]
        if not v or not set(v) <= set(a):
            v = tuple(r.sample(a, n))
        return Card(fn, v, r.choice(p) if p else 0)

    def neighbour(h):
        a, p, _ = rules[h.family]
        op = r.randrange(3)
        if op == 1:
            return random_hypothesis(
                r.choice([fn for fn in families if fn != h.family]), h.values
            )
        if op == 2 and p:
            return Card(h.family, h.values, r.choice([k for k in p if k != h.k]))
        v = list(h.values)
        v[r.randrange(n)] = r.choice([i for i in a if i not in v])
        return Card(h.family, tuple(v), h.k)

    for _ in range(attempts):
        cards = [random_hypothesis()]
        rows = [signature(cards[0])]
        while len(cards) < H:
            h = neighbour(r.choice(cards))
            row = signature(h)
            if row not in rows:
                cards.append(h)
                rows.append(row)
        t = r.randrange(H)
        target = rows[t]
        close = sorted(
            [row for row in rows if row != target],
            key=lambda row: sum(a == b for a, b in zip(row, target)),
            reverse=True,
        )[: S - 1]
        pool = [i for i, y in enumerate(target) if all(row[i] == y for row in close)]
        r.shuffle(pool)
        seen = set()
        idx = []
        for i in pool:
            key = tuple(sorted(space[i]))
            if key not in seen:
                seen.add(key)
                idx.append(i)
            if len(idx) == count:
                break
        if len(idx) != count:
            continue
        live = [row for row in rows if all(row[i] == target[i] for i in idx)]
        if not S <= len(live) < H:
            continue
        share, ok = metrics(live, b)
        if ok and share <= limit:
            truth = cards[t]
            r.shuffle(cards)
            deck = {r.randbytes(8).hex(): h for h in cards}
            return Puzzle(
                deck,
                next(k for k, h in deck.items() if h == truth),
                [space[i] for i in idx],
            )
    logging.warning("Generator exhausted for %s / %s", level, count)
    from .fallback import reserve

    return reserve(level, count, seed)
