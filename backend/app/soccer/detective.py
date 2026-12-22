"""Career Detective: one hidden player, described by clues that are released one at a time."""

import random
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import GameSession, Player, PlayerPhoto, Question, SeasonStats
from app.engine import rounds
from app.engine import tuning as t
from app.soccer import players
from app.soccer.names import names_player
from app.soccer.players import FIRST_SEASON, season_label

BASE, FLOOR = t.CLUE_BASE, t.CLUE_FLOOR
CLUE_COST, WRONG_COST, MAX_WRONG = t.CLUE_COST, t.WRONG_COST, t.MAX_WRONG
POSITION_NAMES = {
    "GK": "Goalkeeper", "CB": "Centre-back", "FB": "Full-back", "DM": "Defensive midfielder",
    "CM": "Central midfielder", "AM": "Attacking midfielder", "W": "Winger", "ST": "Striker",
}  # fmt: skip


def points(multiplier: float, clues: int, wrong: int) -> int:
    return round(max(FLOOR, BASE - CLUE_COST * (clues - 1) - WRONG_COST * wrong) * multiplier)


def _pick(db: Session, session: GameSession, difficulty: str) -> int:
    famous = players.pool(db, difficulty)
    ids = [p for p in players.games(db) if famous is None or p in famous]
    recent = players.recent_targets(db, session)
    fresh = [p for p in ids if p not in recent] or ids
    if not fresh:
        raise players.NoValidCombination
    return random.choice(fresh)


def _clues(db: Session, pid: int, last: int) -> list[dict[str, Any]]:
    p = players.detail(db, pid)
    career = p["career"]
    profile = [f"Position: {POSITION_NAMES[p['position']]}"]
    if p["birth_date"]:
        profile.append(f"Born in {p['birth_date'].year}")
    nation = []
    if p["nationality"]:
        nation.append(f"Nationality: {p['nationality']}")
        if p["caps"]:
            nation.append(f"Senior caps: {p['caps']}")
    numbers = db.scalars(
        select(SeasonStats.shirt_number)
        .where(SeasonStats.player_id == pid, SeasonStats.shirt_number.is_not(None))
        .distinct()
        .order_by(SeasonStats.shirt_number)
    ).all()
    content = [
        ("stats", "League career", [
            f"Top five leagues, {season_label(FIRST_SEASON)} to {season_label(last)}",
            *(f"{k.title()}: {v:,}" for k, v in career.items()),
        ]),
        ("teams", "Clubs, in no particular order", sorted({t["team"] for t in p["teams"]})),
        ("nationality", "Country", nation),
        ("profile", "Profile", profile),
        ("numbers", "Shirt numbers", [", ".join(map(str, numbers))] if numbers else []),
    ]  # fmt: skip
    return [{"kind": k, "title": title, "lines": lines} for k, title, lines in content if lines]


def start(db: Session, session: GameSession, difficulty: str) -> Question:
    pid = _pick(db, session, difficulty)
    last = players.last_season(db)
    clues = _clues(db, pid, last)
    photo = db.get(PlayerPhoto, pid)
    who = db.get_one(Player, pid)
    if photo and names_player(photo.author, who.last_name, who.display_name):
        photo = None
    if photo:  # the image path is filled in once the round has an ID
        credit = {"author": photo.author, "license": photo.license}
        clues.append({"kind": "photo", "title": "Photo", "lines": [], "credit": credit})
    payload = {
        "public": {
            "mode": "career_detective",
            "difficulty": difficulty,
            "round_type": "single",
            "prompt": "Who is this player?",
            "rules_text": (
                f"Each extra clue costs {CLUE_COST} points and each wrong guess {WRONG_COST}, "
                f"before the difficulty multiplier. Data runs to mid {last + 1}."
            ),
            "clues": clues[:1],
        },
        "clues": clues,
        "target_player_id": pid,
        "round": {"max_attempts": MAX_WRONG, "ends_on_correct": True},
    }
    q = rounds.new_question(db, session, "career_detective", payload)
    if photo:
        # a new dict: an edit in place would not be saved
        q.payload = payload | {"clues": [*clues[:-1], clues[-1] | {"image": f"/photo/{q.id}"}]}
    return q


def next_clue(q: Question) -> list[dict[str, Any]] | None:
    """Release one more clue on a locked, open question. None when all are out."""
    shown = len(q.payload["public"]["clues"])
    if shown == len(q.payload["clues"]):
        return None
    clues: list[dict[str, Any]] = q.payload["clues"][: shown + 1]
    q.payload = q.payload | {"public": q.payload["public"] | {"clues": clues}}
    return clues
