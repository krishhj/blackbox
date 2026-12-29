import json
from pathlib import Path
from random import Random

from .machines import Card, rules
from .puzzle_generator import Puzzle


def reserve(level, count, seed):
    data = json.loads(Path(__file__).with_name("fallback.json").read_text())
    deck, t, c = Random(seed).choice(data[level + str(count)])
    return Puzzle(
        {key: Card(list(rules)[f], tuple(v), k) for key, (f, v, k) in deck.items()},
        t,
        list(map(tuple, c)),
    )
