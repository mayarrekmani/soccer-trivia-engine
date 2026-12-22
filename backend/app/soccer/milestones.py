"""Season milestones: name a player who reached a number of league goals in one season."""

import random
from collections import Counter

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import DataImport, GameSession, Question
from app.engine import rounds
from app.soccer import grid, players
from app.soccer.players import FIRST_SEASON, LEAGUES, NoValidCombination, season_label

STEPS = (5, 10, 15, 20, 25, 30, 35, 40)
# easy and medium: well-known players who must fit. medium and hard: most players who may fit
FAMOUS_MIN = {"easy": 3, "medium": 2}
MOST = {"medium": 100, "hard": 30}

_cache: tuple[object, dict[tuple[str, int], frozenset[int]]] | None = None


def table(db: Session) -> dict[tuple[str, int], frozenset[int]]:
    """(scope, threshold) to every player who reached it in some season. A scope is "any",
    "league:GB1" or "club:12". Only lines somebody reached are listed."""
    global _cache
    key = (str(db.get_bind().engine.url), db.scalar(select(func.max(DataImport.id))), STEPS)
    if _cache and _cache[0] == key:
        return _cache[1]
    totals: Counter[tuple[str, int, int]] = Counter()
    for pid, season, club, league, goals in db.execute(
        text("SELECT player_id, season, club_id, league, goals FROM season_stats WHERE goals > 0")
    ):
        for scope in ("any", f"league:{league}", f"club:{club}"):
            totals[scope, pid, season] += goals
    found: dict[tuple[str, int], set[int]] = {}
    for (scope, pid, _), goals in totals.items():
        for t in STEPS:
            if goals >= t:
                found.setdefault((scope, t), set()).add(pid)
    out = {k: frozenset(v) for k, v in sorted(found.items())}
    _cache = (key, out)
    return out


def eligible(db: Session, rule: dict[str, object]) -> frozenset[int]:
    return table(db).get((str(rule["scope"]), int(str(rule["threshold"]))), frozenset())


def _pick(db: Session, session: GameSession, difficulty: str) -> tuple[str, int]:
    used = set(
        db.scalars(
            text("SELECT payload->>'milestone' FROM questions WHERE session_id = :s"),
            {"s": session.id},
        )
    )
    every = table(db)
    fresh = [k for k in every if f"{k[0]}:{k[1]}" not in used]
    famous = players.pool(db, difficulty)

    def fits(k: tuple[str, int]) -> bool:
        if difficulty == "easy" and k[0].startswith("club:"):
            return False
        if difficulty in MOST and len(every[k]) > MOST[difficulty]:
            return False
        return famous is None or len(every[k] & famous) >= FAMOUS_MIN[difficulty]

    # a repeat only when every line has been asked
    found = [k for k in fresh if fits(k)] or fresh or list(every)
    if not found:
        raise NoValidCombination
    # a kind of scope first, so hundreds of clubs do not crowd out the rest
    kinds: dict[str, list[tuple[str, int]]] = {}
    for k in found:
        kinds.setdefault(k[0].split(":")[0], []).append(k)
    return random.choice(kinds[random.choice(sorted(kinds))])


def new_round(db: Session, session: GameSession, difficulty: str) -> Question:
    scope, threshold = _pick(db, session, difficulty)
    kind, _, value = scope.partition(":")
    where = ""
    if kind == "league":
        where = f" in the league of {LEAGUES[value]}"
    elif kind == "club":
        where = f" for {grid.clubs(db)[int(value)][0]}"
    last = players.last_season(db)
    payload = {
        "public": {
            "mode": "milestone",
            "difficulty": difficulty,
            "round_type": "single",
            "prompt": f"Name a player with {threshold} or more league goals in one season{where}.",
            "rules_text": (
                f"Any one season, {season_label(FIRST_SEASON)} to {season_label(last)}, "
                "league matches in the top five leagues."
            ),
        },
        "rule": {"scope": scope, "threshold": threshold},
        "milestone": f"{scope}:{threshold}",
        "round": {"max_attempts": 3, "ends_on_correct": True},
    }
    return rounds.new_question(db, session, "milestone", payload)


def examples(db: Session, rule: dict[str, object], n: int = 5) -> list[str]:
    """A few players who reached the line, best known first."""
    q = text(
        "SELECT p.display_name FROM players p "
        "LEFT JOIN player_fame f ON f.player_id = p.player_id WHERE p.player_id = ANY(:ids) "
        "ORDER BY f.fame_score DESC NULLS LAST, p.display_name LIMIT :n"
    )
    return list(db.scalars(q, {"ids": list(eligible(db, rule)), "n": n}))
