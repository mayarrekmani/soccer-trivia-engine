"""Explicit request and response models: a field that is not listed here cannot leave the API."""

import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, model_validator

Mode = Literal["player_identification"]  # what /game/generate makes
AnyMode = Literal[
    "player_identification", "career_detective", "grid", "connections",
    "grid_cell", "milestone", "dream_team", "endless", "daily",
]  # fmt: skip
Level = Literal["easy", "medium", "hard"]
Difficulty = Literal["easy", "medium", "hard", "random"]
RoundType = Literal["single", "unlimited", "timed"]


class SettingsIn(BaseModel):
    mode: Mode | None = None
    difficulty: Difficulty | None = None
    round_type: RoundType | None = None
    time_limit_seconds: Annotated[int | None, Field(ge=15, le=300)] = None


class SettingsOut(BaseModel):
    mode: AnyMode
    difficulty: Difficulty
    round_type: RoundType
    time_limit_seconds: int


def _clean(v: str) -> str:
    """No NUL or lone surrogates: the database cannot store them."""
    if "\x00" in v or any("\ud800" <= c <= "\udfff" for c in v):
        raise ValueError("invalid character")
    return v


Clean = Annotated[str, AfterValidator(_clean), Field(max_length=100)]
PlayerId = Annotated[Clean, Field(max_length=40)]


class GenerateIn(SettingsIn):
    session_id: uuid.UUID | None = None


class NextIn(BaseModel):
    session_id: uuid.UUID


class StatsOut(BaseModel):
    score: int
    streak: int
    best_streak: int
    correct: int
    attempts: int


class SessionOut(BaseModel):
    session_id: uuid.UUID
    settings: SettingsOut
    stats: StatsOut


class HistoryAnswer(BaseModel):
    submitted: str
    result: str
    points: int


class HistoryRound(BaseModel):
    challenge_id: uuid.UUID
    mode: str
    prompt: str
    difficulty: str
    created_at: datetime
    status: Literal["open", "finished"]
    points: int
    answers: list[HistoryAnswer]


class SessionDetail(SessionOut):
    history: list[HistoryRound]


class Credit(BaseModel):
    author: str
    license: str


class FullCredit(Credit):
    page_url: str  # names the player: only once the player is known


class Clue(BaseModel):
    kind: str
    title: str
    lines: list[str]
    image: str | None = None
    credit: Credit | None = None


class Face(BaseModel):
    name: str
    headshot_url: str | None
    author: str | None = None
    license: str | None = None
    page_url: str | None = None


class Challenge(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    mode: AnyMode
    prompt: str
    rules_text: str
    difficulty: Level
    round_type: RoundType
    created_at: datetime
    starts_at: datetime
    ends_at: datetime | None
    server_now: datetime
    attempts_left: int | None
    # who's that player
    headshot_url: str | None = None  # an API path, /photo/{challenge_id}
    photo_credit: Credit | None = None
    choices: list[str] | None = None  # easy: four names, one right
    # career detective: only the clues released so far
    clues: list[Clue] | None = None
    clue_total: int | None = None
    # connections: who they are and what might link them
    players: list[Face] | None = None
    options: list[str] | None = None


class ValidateIn(BaseModel):
    challenge_id: uuid.UUID
    answer: Clean | None = None
    player_id: PlayerId | None = None

    @model_validator(mode="after")
    def _one(self) -> ValidateIn:
        if not (self.answer and self.answer.strip()) and not self.player_id:
            raise ValueError("answer or player_id is required")
        return self


class RevealIn(BaseModel):
    challenge_id: uuid.UUID


class PlayerRef(BaseModel):
    player_id: str
    name: str
    position: str | None


class TeamSeason(BaseModel):
    season: int
    team_id: str
    team: str
    games: int


class PlayerDetail(BaseModel):
    player_id: str
    name: str
    position: str
    birth_date: date | None
    nationality: str | None
    caps: int | None
    headshot_url: str | None
    photo: FullCredit | None
    first_season: int
    last_season: int
    teams: list[TeamSeason]
    career: dict[str, int]


class PlayerHit(BaseModel):
    player_id: str
    name: str
    position: str
    first_season: int
    last_season: int


class Reveal(BaseModel):
    player: PlayerDetail | None = None
    connection: str | None = None
    examples: list[str] | None = None  # milestone and grid square


class ValidateOut(BaseModel):
    result: Literal["correct", "incorrect", "duplicate", "unknown_player", "expired"]
    message: str
    points: int
    stats: StatsOut
    attempts_left: int | None
    round_over: bool
    player: PlayerRef | None = None
    reveal: Reveal | None = None
