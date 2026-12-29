from dataclasses import dataclass, field
from secrets import token_hex, token_urlsafe
from asyncio import Lock


def uid():
    return token_hex(8)


@dataclass
class Player:
    name: str
    id: str = field(default_factory=uid)
    token: str = field(default_factory=token_urlsafe)
    ready: bool = False
    connected: bool = False
    disconnected_at: float = 0
    connected_at: float = 0
    team: str = ""
    seen: dict = field(default_factory=dict)


@dataclass
class Experiment:
    inputs: list
    output: int
    name: str
    timestamp: float
    id: str = field(default_factory=uid)


@dataclass
class Team:
    name: str
    ids: list
    score: int = 0
    correct: int = 0
    used: int = 0
    elapsed: float = 0
    lock: Lock = field(default_factory=Lock)
    puzzle: object = None
    credits: int = 0
    votes: dict = field(default_factory=dict)
    marks: set = field(default_factory=set)
    shared: set = field(default_factory=set)
    log: list = field(default_factory=list)
    voter_count: int = -1
    choice: str = ""
    taken: float = 0
    points: int = 0


@dataclass
class Round:
    number: int
    difficulty: str
    starts_at: float
    ends_at: float
    id: str = field(default_factory=uid)


@dataclass
class Room:
    code: str
    host: str
    settings: object
    players: dict
    last_activity: float
    status: str = "LOBBY"
    teams: dict = field(default_factory=dict)
    round: Round | None = None
    deadline: float = 0
    lock: Lock = field(default_factory=Lock)
