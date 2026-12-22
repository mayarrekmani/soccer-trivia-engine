"""Player details, fame pools and data coverage."""

import logging
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import Club, GameSession, Player, PlayerFame, PlayerPhoto, SeasonStats
from app.engine import tuning as t

log = logging.getLogger(__name__)

FIRST_SEASON = 2012  # appearances start here
COVERAGE_RULE = "Appearance data starts in 2012/13; earlier clubs come from transfers."
# only competitions in the data, by country, without their logos
LEAGUES = {"GB1": "England", "ES1": "Spain", "L1": "Germany", "IT1": "Italy", "FR1": "France"}


class NoValidCombination(Exception):
    pass


def season_label(season: int) -> str:
    return f"{season}/{(season + 1) % 100:02d}"


def last_season(db: Session) -> int:
    return db.scalar(select(func.max(SeasonStats.season))) or FIRST_SEASON


def pool(db: Session, difficulty: str) -> set[int] | None:
    """Players a round of this difficulty may show, or None for no limit."""
    tiers = t.POOL_TIERS.get(difficulty)
    if tiers is None:
        return None
    ids = set(db.scalars(select(PlayerFame.player_id).where(PlayerFame.tier.in_(tiers))))
    if not ids:
        log.warning("player_fame has no %s rows; difficulty %s is unrestricted", tiers, difficulty)
        return None
    return ids


def chain(difficulty: str) -> list[str]:
    """Difficulties to try in order: a thin easy pool may widen to medium, never to hard."""
    return ["easy", "medium"] if difficulty == "easy" else [difficulty]


def games(db: Session) -> dict[int, int]:
    """League games of everyone with enough of them to be asked about."""
    total = func.sum(SeasonStats.appearances)
    rows = db.execute(
        select(SeasonStats.player_id, total)
        .group_by(SeasonStats.player_id)
        .having(total >= t.TARGET_MIN_GAMES)
        .order_by(SeasonStats.player_id)
    )
    return {pid: n for pid, n in rows}


def recent_targets(db: Session, session: GameSession) -> set[int]:
    rows = db.scalars(
        text(
            "SELECT payload->>'target_player_id' FROM questions WHERE session_id = :s "
            "ORDER BY created_at DESC LIMIT 50"
        ),
        {"s": session.id},
    )
    return {int(r) for r in rows if r}


def names(db: Session, ids: set[str]) -> dict[str, str]:
    q = select(Player.player_id, Player.display_name)
    rows = db.execute(q.where(Player.player_id.in_([int(i) for i in ids])))
    return {str(pid): name for pid, name in rows}


def detail(db: Session, player_id: int) -> dict[str, Any]:
    p = db.get_one(Player, player_id)
    photo = db.get(PlayerPhoto, player_id)
    rows = db.execute(
        select(SeasonStats, Club.name)
        .join(Club, Club.club_id == SeasonStats.club_id)
        .where(SeasonStats.player_id == player_id)
        .order_by(SeasonStats.season, Club.name)
    ).all()
    return {
        "player_id": str(p.player_id),
        "name": p.display_name,
        "position": p.position,
        "birth_date": p.birth_date,
        "nationality": p.nationality,
        "caps": p.national_team_caps,
        "headshot_url": photo.url if photo else None,
        "photo": {"author": photo.author, "license": photo.license, "page_url": photo.page_url}
        if photo
        else None,
        "first_season": p.first_season,
        "last_season": p.last_season,
        "teams": [
            {
                "season": s.season,
                "team_id": str(s.club_id),
                "team": club,
                "games": s.appearances,
            }
            for s, club in rows
        ],
        "career": {
            k: sum(getattr(s, k) for s, _ in rows)
            for k in ("appearances", "goals", "assists", "minutes")
        },
    }
