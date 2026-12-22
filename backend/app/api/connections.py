"""Connections rounds. Guesses use the shared /game endpoints."""

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.game import _challenge, _new_session, _playable
from app.soccer import connections, players

router = APIRouter(prefix="/connections")

MODE = "connections"


class StartIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: s.Difficulty | None = None


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db, user: User) -> s.Challenge:
    if body.session_id:
        sess = _playable(db, body.session_id, user, MODE)
    else:
        sess = _new_session(
            db,
            {"mode": MODE, "difficulty": "medium", "round_type": "single",
             "time_limit_seconds": 60},
            user,
        )  # fmt: skip
    difficulty = body.difficulty or "medium"
    if difficulty == "random":
        difficulty = "medium"
    try:
        q = connections.new_round(db, sess, difficulty)
    except players.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    out = _challenge(db, q)
    db.commit()
    return out
