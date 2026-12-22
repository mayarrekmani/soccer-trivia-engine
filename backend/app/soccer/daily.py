"""The daily puzzle: generated once per New York date, stored, and copied into each session."""

from datetime import date
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import DailyPuzzle, GameSession, Question, UserStats
from app.engine import clock, rounds
from app.engine import daily as calendar
from app.soccer import connections, detective, identify, milestones
from app.soccer.players import NoValidCombination

ROUNDS = 3  # Who's That Player (a milestone while there are no photos), Detective, Connections
MODE = "daily"
SETTINGS = {
    "mode": MODE, "difficulty": "medium", "round_type": "single", "time_limit_seconds": 60,
}  # fmt: skip


def today() -> date:
    return calendar.puzzle_date(clock.now())


def _make_rounds(db: Session) -> list[dict[str, Any]]:
    """Build the three rounds with the ordinary generators, in a session that is thrown away."""
    sess = rounds.create_session(db, MODE, SETTINGS)
    made = []
    try:
        first = identify.start(db, sess, "medium")
    except NoValidCombination:
        first = milestones.new_round(db, sess, "medium")
    made.append({"mode": first.mode, "payload": first.payload})
    for build in (detective.start, connections.new_round):
        q = build(db, sess, "medium")
        made.append({"mode": q.mode, "payload": q.payload})
    db.execute(delete(Question).where(Question.session_id == sess.id))
    db.execute(delete(UserStats).where(UserStats.session_id == sess.id))
    db.execute(delete(GameSession).where(GameSession.id == sess.id))
    return made


def _stored(db: Session, day: date) -> list[dict[str, Any]]:
    q = select(DailyPuzzle.payload).where(DailyPuzzle.day == day)
    found = db.scalar(q)
    if found is None:
        built = {"rounds": _make_rounds(db)}
        # two first visitors may both build one; the first to insert wins and both serve that
        db.execute(insert(DailyPuzzle).values(day=day, payload=built).on_conflict_do_nothing())
        found = db.scalar(q)
    assert found is not None
    stored: list[dict[str, Any]] = found["rounds"]
    return stored


def played(db: Session, sess: GameSession, day: date) -> dict[int, Question]:
    """This session's rounds of one day, by index."""
    out = {}
    for q in db.scalars(select(Question).where(Question.session_id == sess.id)):
        tag = q.payload.get("daily")
        if tag and tag["day"] == day.isoformat():
            out[int(tag["slot"])] = q
    return out


def open_round(db: Session, sess: GameSession, day: date, index: int) -> Question:
    """The session's copy of one daily round; asking again returns the same one."""
    if old := played(db, sess, day).get(index):
        return old
    made = _stored(db, day)[index]
    payload = made["payload"] | {"daily": {"day": day.isoformat(), "slot": index}}
    q = rounds.new_question(db, sess, made["mode"], payload)
    # photo paths carry the round's own ID
    path = f"/photo/{q.id}"
    if q.mode == "player_identification":
        q.payload = payload | {"public": payload["public"] | {"headshot_url": path}}
    elif q.mode == "career_detective":
        clues = [c | ({"image": path} if c["kind"] == "photo" else {}) for c in payload["clues"]]
        q.payload = payload | {"clues": clues}
    return q
