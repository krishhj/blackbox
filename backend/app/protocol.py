from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field


def clean(s):
    s = s.strip()
    if not 2 <= len(s) <= 16 or not s.isprintable():
        raise ValueError("Use 2–16 visible characters.")
    return s


Nick = Annotated[str, AfterValidator(clean)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Settings(Strict):
    nickname: Nick
    mode: Literal["casual", "tournament", "solo"] = "casual"
    host_only: bool = True
    scramble: bool = True
    rounds: Literal[1, 3, 5] = 3
    difficulty: Literal["ramp", "beginner", "intermediate", "advanced"] = "ramp"
    duration: Literal[0, 60, 90, 120] = 0


class Payload(Strict):
    nickname: Nick | None = None
    token: str | None = None
    inputs: list[Literal["circle", "diamond", "triangle", "square"]] | None = Field(
        None, min_length=2, max_length=3
    )
    id: str = ""
    confirm: bool = False


class Message(Strict):
    type: Literal[
        "JOIN_ROOM",
        "RECONNECT",
        "PLAYER_READY",
        "START_GAME",
        "SHARE_CLUE",
        "RUN_EXPERIMENT",
        "SUGGEST_EXPERIMENT",
        "TOGGLE_MARK",
        "CAST_VOTE",
        "NEXT_ROUND",
        "PLAY_AGAIN",
        "KICK_PLAYER",
        "END_GAME",
        "PING",
    ]
    request_id: str = Field(min_length=1, max_length=80)
    round_id: str | None = None
    payload: Payload
