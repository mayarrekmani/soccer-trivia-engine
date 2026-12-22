"""Season milestone rounds. Guesses use the shared /game endpoints."""

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api import schemas as s
from app.api.deps import Db
from app.api.game import _challenge, _session
from app.engine import rounds
from app.soccer import milestones, players

router = APIRouter(prefix="/milestones")

MODE = "milestone"


class StartIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: s.Level | None = None


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db) -> s.Challenge:
    if body.session_id:
        sess = _session(db, body.session_id, MODE)
    else:
        sess = rounds.create_session(
            db,
            MODE,
            {"mode": MODE, "difficulty": "medium", "round_type": "single",
             "time_limit_seconds": 60},
        )  # fmt: skip
    try:
        q = milestones.new_round(db, sess, body.difficulty or "medium")
    except players.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    out = _challenge(db, q)
    db.commit()
    return out
