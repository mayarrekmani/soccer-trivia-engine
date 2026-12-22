"""The Daily Challenge: three rounds, the same for everyone on a New York date."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts import boards
from app.api import schemas as s
from app.api.deps import Db, User
from app.api.game import _challenge, _new_session, _playable, _session, _stats
from app.db.models import Account, GameSession, UserAnswer
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.soccer import completion, daily, players

router = APIRouter(prefix="/daily")

# the anonymous browser's own secret
Anon = Annotated[uuid.UUID | None, Header(alias="x-player")]


class RoundState(BaseModel):
    done: bool
    solved: bool
    gave_up: bool = False  # a given-up day does not count toward a streak


class StateOut(BaseModel):
    date: date
    seconds_to_next: int
    rounds: list[RoundState]
    stats: s.StatsOut | None = None
    streak: int | None = None  # signed in only


class StateIn(BaseModel):
    session_id: uuid.UUID | None = None


class StartIn(StateIn):
    index: Annotated[int, Field(ge=0, lt=daily.ROUNDS)]


def _own(db: Session, user: Account | None, player: uuid.UUID | None) -> GameSession | None:
    """The one daily session of this account, or of this anonymous browser."""
    if user:
        return boards.daily_session(db, user.id)
    if player is None:
        return None
    q = (
        select(GameSession)
        .where(GameSession.mode == daily.MODE, GameSession.settings["player"].astext == str(player))
        .order_by(GameSession.created_at)
    )
    return db.scalars(q.limit(1)).first()


@router.post("/state", response_model=StateOut)
def state(body: StateIn, db: Db, user: User, x_player: Anon = None) -> StateOut:
    if own := _own(db, user, x_player):  # whatever this browser remembers
        body.session_id = own.id
    elif user:
        body.session_id = None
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
        gave_up = done and q is not None and not completion.completed(db, q)
        solved_it = done and bool(db.scalar(solved))
        out.append(RoundState(done=done, solved=solved_it, gave_up=gave_up))
    return StateOut(
        date=day,
        seconds_to_next=calendar.seconds_to_next(clock.now()),
        rounds=out,
        stats=stats,
        streak=boards.streak(db, user.id) if user else None,
    )


@router.post("/start", response_model=s.Challenge, status_code=201)
def start(body: StartIn, db: Db, user: User, x_player: Anon = None) -> s.Challenge:
    if user:  # one daily session per account, so each round is played once
        boards.lock(db, user.id)
    elif x_player:
        db.execute(select(func.pg_advisory_xact_lock(func.hashtext(str(x_player)))))
    if own := _own(db, user, x_player):
        body.session_id = own.id
    elif user:
        body.session_id = None
    if body.session_id:
        sess = _playable(db, body.session_id, user, daily.MODE)
    else:
        player = {"player": str(x_player)} if x_player and not user else {}
        sess = _new_session(db, daily.SETTINGS | player, user)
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
