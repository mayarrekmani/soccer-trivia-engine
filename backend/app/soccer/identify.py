"""Who's That Player: a freely licensed photo of one player."""

import random
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import GameSession, Player, PlayerPhoto, Question
from app.engine import rounds
from app.engine import tuning as t
from app.soccer import players
from app.soccer.names import names_player


def _photos(db: Session, difficulty: str) -> list[tuple[int, str, str]]:
    """(player, author, license) of the photos a round of this difficulty may show."""
    famous = players.pool(db, difficulty)
    enough = players.games(db)
    rows = db.execute(
        select(
            PlayerPhoto.player_id,
            PlayerPhoto.author,
            PlayerPhoto.license,
            Player.last_name,
            Player.display_name,
        )
        .join(Player, Player.player_id == PlayerPhoto.player_id)
        .order_by(PlayerPhoto.player_id)
    )
    return [
        (pid, author, license_)
        for pid, author, license_, last, display in rows
        if pid in enough
        and (famous is None or pid in famous)
        # the credit is shown during the round, so it must not name the player
        and not names_player(author, last, display)
    ]


def pick(db: Session, session: GameSession, difficulty: str) -> tuple[dict[str, Any], int]:
    """Public fields and the hidden player."""
    photos = _photos(db, difficulty)
    recent = players.recent_targets(db, session)
    fresh = [p for p in photos if p[0] not in recent] or photos
    if not fresh:
        raise players.NoValidCombination("photo")
    pid, author, license_ = random.choice(fresh)
    pub: dict[str, Any] = {"photo_credit": {"author": author, "license": license_}}
    famous = players.pool(db, difficulty)
    if difficulty == "easy" and famous is not None:
        pub["choices"] = _choices(db, pid, famous)
    return pub, pid


def start(
    db: Session, session: GameSession, difficulty: str, seconds: int | None = None
) -> Question:
    pub, pid = pick(db, session, difficulty)
    pub |= {
        "mode": "player_identification",
        "difficulty": difficulty,
        "round_type": "timed" if seconds else "single",
        "prompt": "Who is this player?",
        "rules_text": "Name the player. You have three attempts.",
    }
    payload = {
        "public": pub,
        "target_player_id": pid,
        "round": {"max_attempts": 3, "ends_on_correct": True},
    }
    q = rounds.new_question(db, session, "player_identification", payload, seconds)
    q.payload = payload | {"public": pub | {"headshot_url": f"/photo/{q.id}"}}
    return q


def _choices(db: Session, pid: int, famous: set[int]) -> list[str]:
    """The answer and three famous players of the same position, shuffled."""
    me = db.get_one(Player, pid)
    others = db.scalars(
        select(Player.display_name)
        .where(
            Player.player_id.in_(famous),
            Player.position == me.position,
            Player.display_name != me.display_name,
        )
        .distinct()
    ).all()
    if len(others) < t.EASY_CHOICES - 1:
        raise players.NoValidCombination("choices")
    options = [me.display_name, *random.sample(others, t.EASY_CHOICES - 1)]
    random.shuffle(options)
    return options
