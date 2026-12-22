"""Career Detective rounds. Guesses use the shared /game endpoints."""

import random
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.game import _challenge, _locked, _new_session, _playable
from app.engine import rounds
from app.engine.scoring import MULTIPLIER
from app.soccer import detective, players

router = APIRouter(prefix="/detective")

MODE = "career_detective"


class StartIn(BaseModel):
    difficulty: s.Difficulty | None = None
    session_id: uuid.UUID | None = None


class ClueOut(BaseModel):
    clues: list[s.Clue]
    total: int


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
    want = body.difficulty or sess.settings["difficulty"]
    sess.settings = sess.settings | {"difficulty": want}  # the next round keeps it
    level = random.choice(list(MULTIPLIER)) if want == "random" else want
    try:
        q = detective.start(db, sess, level)
    except players.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    out = _challenge(db, q)
    db.commit()
    return out


@router.post("/clue", response_model=ClueOut)
def clue(body: s.RevealIn, db: Db) -> ClueOut:
    q = _locked(db, body.challenge_id)
    if q.mode != MODE or rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    clues = detective.next_clue(q)
    if clues is None:
        db.rollback()
        raise HTTPException(409, "no more clues")
    total = len(q.payload["clues"])
    db.commit()
    return ClueOut.model_validate({"clues": clues, "total": total})
