"""Endless mode steps: one-attempt rounds of the other modes, plus a single grid square."""

import random

from sqlalchemy.orm import Session

from app.db.models import GameSession, Question
from app.engine import rounds
from app.engine import tuning as t
from app.soccer import detective, grid, identify, milestones
from app.soccer.players import COVERAGE_RULE, NoValidCombination

KINDS = ("player_identification", "career_detective", "grid_cell", "milestone")
LEVELS = ("easy", "medium", "hard")


def tier(step: int, ceiling: str = "hard") -> str:
    """`step` counts from 0; the ramp starts easy and stops at the difficulty the player chose."""
    ramp = next(name for start, name in reversed(t.ENDLESS_RAMP) if step >= start)
    return LEVELS[min(LEVELS.index(ramp), LEVELS.index(ceiling))]


def square(counts: list[list[int]], difficulty: str) -> tuple[int, int]:
    """Harder steps take squares that fewer players fit."""
    order = sorted(((r, c) for r in range(3) for c in range(3)), key=lambda x: -counts[x[0]][x[1]])
    at = 3 * LEVELS.index(difficulty)
    return random.choice(order[at : at + 3])


def _cell(db: Session, session: GameSession, difficulty: str) -> Question:
    try:
        built = grid.build(db, random.Random(), difficulty)
    except grid.NoValidGrid:
        raise NoValidCombination from None
    row, col = square(built["counts"], difficulty)
    a, b = built["rows"][row]["label"], built["cols"][col]["label"]
    payload = {
        "public": {
            "mode": "grid_cell",
            "difficulty": difficulty,
            "round_type": "single",
            "prompt": f"Name a player who fits both: {a} / {b}.",
            "rules_text": COVERAGE_RULE,
        },
        "grid": built,
        "square": [row, col],
        "round": {},  # start() sets the limits for every kind
    }
    return rounds.new_question(db, session, "grid_cell", payload)


def _make(db: Session, session: GameSession, kind: str, difficulty: str) -> Question:
    if kind == "grid_cell":
        return _cell(db, session, difficulty)
    if kind == "milestone":
        return milestones.new_round(db, session, difficulty)
    if kind == "career_detective":
        return detective.start(db, session, difficulty)
    return identify.start(db, session, difficulty)


def start(db: Session, session: GameSession, ceiling: str, step: int, last: str | None) -> Question:
    """A random kind, never the same one twice running; the first is a photo, the quickest win."""
    kinds = [k for k in KINDS if k != last] or list(KINDS)
    random.shuffle(kinds)
    if step == 0:
        kinds.sort(key=lambda k: k != "player_identification")
    for kind in kinds:
        try:
            q = _make(db, session, kind, tier(step, ceiling))
            break
        except NoValidCombination:
            if kind == kinds[-1]:
                raise
    public = q.payload["public"]
    if q.mode == "player_identification":
        public = public | {"rules_text": "Name the player. One guess."}
    elif q.mode == "career_detective":
        public = public | {"rules_text": "Each extra clue costs points. One guess."}
    q.payload = q.payload | {
        "public": public,
        "round": {"max_attempts": 1, "ends_on_correct": True},
    }
    return q
