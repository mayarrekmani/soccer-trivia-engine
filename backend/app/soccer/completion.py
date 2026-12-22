"""Whether the player saw a round through, read from what is stored."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Question, UserAnswer
from app.engine import clock, rounds
from app.soccer import dreamteam, grid


def completed(db: Session, q: Question) -> bool:
    """Answered, out of guesses or out of time. Giving up, or walking away, is not completing."""
    if "picks" in q.payload:  # a Dream Team
        return len(q.payload["picks"]) == len(dreamteam.SLOTS)
    if "used" in q.payload:  # a Grid
        return bool(q.payload["used"] >= grid.GUESSES or len(q.payload["cells"]) == 9)
    right = select(func.count()).where(
        UserAnswer.question_id == q.id, UserAnswer.result == "correct"
    )
    if db.scalar(right) or rounds.attempts_left(db, q) == 0:
        return True
    return q.ends_at is not None and (q.revealed_at or clock.now()) >= q.ends_at - rounds.GRACE
