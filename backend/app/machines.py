from dataclasses import dataclass
from math import prod

SYMBOLS = ("circle", "diamond", "triangle", "square")


def additive(v, r, k):
    return sum(v)


def multiplier(v, r, k):
    return prod(v)


def shift(v, r, k):
    return sum(v) + k


def repetition(v, r, k):
    return sum(v) + k * r


def sequence(v, r, k):
    return sum(v) + v[0]


def conditional(v, r, k):
    return prod(v) if r else sum(v)


def modulo(v, r, k):
    return sum(v) % k


def transformation(v, r, k):
    return 2 * sum(v)


wide = range(1, 10)
small = range(2, 7)
rules = {
    additive: (wide, (), "Add the values."),
    multiplier: (small, (), "Multiply the values."),
    shift: (wide, wide, "Add the values, then add {}."),
    repetition: (wide, small, "Add the values. Add {} extra if any symbol repeats."),
    sequence: (wide, (), "Double the first symbol, then add the others."),
    conditional: (small, (), "If a symbol repeats, multiply. Otherwise add."),
    modulo: (
        wide,
        range(7, 13),
        "Add the values, then keep the remainder after dividing by {}.",
    ),
    transformation: (wide, (), "Add the values, then double the result."),
}


@dataclass(frozen=True)
class Card:
    family: object
    values: tuple
    k: int = 0

    def run(self, x):
        return self.family([self.values[i] for i in x], len(set(x)) < len(x), self.k)

    def public(self):
        return dict(
            rule=rules[self.family][2].format(self.k),
            values=dict(zip(SYMBOLS, self.values)),
        )

    def explain(self, x):
        v = [str(self.values[i]) for i in x]
        f = self.family
        repeated = len(set(x)) < len(x)
        if f == sequence:
            v[0] = "2 × " + v[0]
        s = " + ".join(v)
        if f == multiplier or f == conditional and repeated:
            s = " × ".join(v)
        if f == shift or f == repetition and repeated:
            s += f" + {self.k}"
        if f == modulo:
            s = f"({s}) mod {self.k}"
        if f == transformation:
            s = f"2 × ({s})"
        return f"{s} = {self.run(x)}"
