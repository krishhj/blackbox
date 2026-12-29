from .models import Player, Room
import secrets, time

rooms = {}


class Error(Exception):
    pass


def check(condition, code="ILLEGAL"):
    if not condition:
        raise Error(code)


def create(settings):
    check(len(rooms) < 200, "BUSY")
    while True:
        code = "".join(
            secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(6)
        )
        if code not in rooms:
            break
    p = Player(settings.nickname)
    rooms[code] = Room(code, p.id, settings, {p.id: p}, time.monotonic())
    return rooms[code], p


def join(r, name):
    check(r.status == "LOBBY", "STARTED")
    check(name)
    check(
        all(x.name.casefold() != name.casefold() for x in r.players.values()),
        "DUPLICATE",
    )
    check(len(r.players) < 6, "FULL")
    p = Player(name)
    r.players[p.id] = p
    return p
