import secrets
import time

from .models import Player, Room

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
    p = Player(settings.nickname, disconnected_at=time.monotonic())
    rooms[code] = Room(code, p.id, settings, {p.id: p}, time.monotonic())
    rooms[code].created_at = rooms[code].last_activity
    return rooms[code], p


def participants(r):
    return [
        i
        for i in r.players
        if not (
            r.settings.mode == "tournament" and r.settings.host_only and i == r.host
        )
    ]


def capacity(r):
    return 60 if r.settings.mode == "tournament" else 6


def join(r, name):
    check(r.status == "LOBBY", "STARTED")
    check(name)
    check(
        all(x.name.casefold() != name.casefold() for x in r.players.values()),
        "DUPLICATE",
    )
    check(len(participants(r)) < capacity(r), "FULL")
    p = Player(name)
    r.players[p.id] = p
    return p
