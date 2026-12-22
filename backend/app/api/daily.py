"""The Daily Challenge: three rounds, the same for everyone on a New York date."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api import schemas as s
from app.api.deps import Db
from app.api.game import _challenge, _session, _stats
from app.db.models import GameSession, UserAnswer
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.soccer import daily, players

router = APIRouter(prefix="/daily")


class RoundState(BaseModel):
    done: bool
    solved: bool


class StateOut(BaseModel):
    date: date
    seconds_to_next: int
    rounds: list[RoundState]
    stats: s.StatsOut | None = None


class StateIn(BaseModel):
    session_id: uuid.UUID | None = None


class StartIn(StateIn):
    index: Annotated[int, Field(ge=0, lt=daily.ROUNDS)]


@router.post("/state", response_model=StateOut)
def state(body: StateIn, db: Db) -> StateOut:
    day = daily.today()
    mine, stats = {}, None
    if body.session_id:
        sess = _session(db, body.session_id, daily.MODE)
        mine, stats = daily.played(db, sess, day), _stats(db, sess.id)
    out = []
    for i in range(daily.ROUNDS):
        q = mine.get(i)
        done = q is not None and rounds.is_over(q)
        solved = select(func.count()).where(
            UserAnswer.question_id == (q.id if q else None), UserAnswer.result == "correct"
        )
        out.append(RoundState(done=done, solved=done and bool(db.scalar(solved))))
    return StateOut(
        date=day,
        seconds_to_next=calendar.seconds_to_next(clock.now()),
        rounds=out,
        stats=stats,
    )


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db) -> s.Challenge:
    if body.session_id:
        sess = _session(db, body.session_id, daily.MODE)
    else:
        sess = rounds.create_session(db, daily.MODE, daily.SETTINGS)
    # one at a time per session, so a double click cannot make two copies
    db.execute(select(GameSession.id).where(GameSession.id == sess.id).with_for_update())
    try:
        q = daily.open_round(db, sess, daily.today(), body.index)
    except players.NoValidCombination:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    if rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    out = _challenge(db, q)
    db.commit()
    return out
