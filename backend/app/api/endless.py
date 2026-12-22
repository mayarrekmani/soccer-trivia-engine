"""Endless mode: three lives. Lives are counted from the stored rounds, never sent by the client."""

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.game import _challenge, _new_session, _playable, _stats
from app.db.models import GameSession, Question, UserAnswer
from app.engine import rounds, scoring
from app.engine import tuning as t
from app.soccer import endless, players

router = APIRouter(prefix="/endless")

MODE = "endless"


class RunIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: s.Level | None = None  # where the ramp stops; only read for a new run


class RunOut(BaseModel):
    session_id: uuid.UUID
    challenge: s.Challenge | None = None  # null: no lives left, or only the state was asked
    step: int
    lives: int
    score: int
    correct: int
    streak: int
    best_streak: int
    multiplier: float


def _steps(db: Session, session_id: uuid.UUID) -> list[Question]:
    q = select(Question).where(Question.session_id == session_id).order_by(Question.created_at)
    return list(db.scalars(q))


def _lives(db: Session, steps: list[Question]) -> int:
    """A finished step without a correct answer cost a life."""
    won = set(
        db.scalars(
            select(UserAnswer.question_id).where(
                UserAnswer.question_id.in_([q.id for q in steps]), UserAnswer.result == "correct"
            )
        )
    )
    return max(0, t.ENDLESS_LIVES - sum(rounds.is_over(q) and q.id not in won for q in steps))


def _run(db: Session, sess: GameSession, challenge: s.Challenge | None = None) -> RunOut:
    steps, st = _steps(db, sess.id), _stats(db, sess.id)
    return RunOut(
        session_id=sess.id,
        challenge=challenge,
        step=len(steps),
        lives=_lives(db, steps),
        score=st.score,
        correct=st.correct,
        streak=st.streak,
        best_streak=st.best_streak,
        multiplier=scoring.endless_multiplier(st.streak),
    )


@router.post("/next", response_model=RunOut)
def next_step(body: RunIn, db: Db, user: User) -> RunOut:
    if body.session_id:
        sess = _playable(db, body.session_id, user, MODE)
        # two requests at once must not both see the last life
        db.execute(select(GameSession.id).where(GameSession.id == sess.id).with_for_update())
    else:
        sess = _new_session(
            db,
            {"mode": MODE, "difficulty": body.difficulty or "hard", "round_type": "single",
             "time_limit_seconds": 60},
            user,
        )  # fmt: skip
    steps = _steps(db, sess.id)
    for q in steps:
        if q.revealed_at is None:  # walking away from a step loses it
            rounds.end_round(db, q)
    out = None
    if _lives(db, steps):
        try:
            q = endless.start(
                db,
                sess,
                sess.settings["difficulty"],
                len(steps),
                steps[-1].mode if steps else None,
            )
        except players.NoValidCombination:
            db.rollback()
            raise HTTPException(409, "no_valid_combination") from None
        out = _challenge(db, q)
    run = _run(db, sess, out)
    db.commit()
    return run


@router.post("/state", response_model=RunOut)
def state(body: RunIn, db: Db, user: User) -> RunOut:
    if not body.session_id:
        raise HTTPException(422, "session_id is required")
    return _run(db, _playable(db, body.session_id, user, MODE))
