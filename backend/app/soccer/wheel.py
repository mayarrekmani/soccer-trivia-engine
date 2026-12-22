"""Everything the wheel can land on, and the players a lineup can hold.

A player's score (all league games in the data): goalkeepers and defenders get one point per
appearance plus one per 90 minutes; everyone else one per appearance, 3 per goal, 2 per assist.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from string import ascii_uppercase
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import DataImport
from app.engine.tuning import ASSIST_VALUE, COMMON_LETTER, GOAL_VALUE
from app.soccer import connections, grid
from app.soccer.names import normalize
from app.soccer.players import LEAGUES
from app.soccer.positions import POSITIONS

THEMES: dict[str, list[str]] = json.loads(Path(__file__).with_name("themes.json").read_text())
DECADES = {"2010s": (2010, 2019), "2020s": (2020, 2029)}  # a season counts for both calendar years
SHIRTS = {"1-9": (1, 9), "10-19": (10, 19), "20-29": (20, 29), "30-39": (30, 39), "40-99": (40, 99)}
# pack -> the constraint types on its wheel
PACKS: dict[str, tuple[str, ...]] = {
    "club": ("club",),
    "country": ("nation",),
    "league": ("league",),
    "letter": ("letter",),
    "decade": ("decade",),
    "position": ("position",),
    "theme": ("theme",),
    "number": ("shirts",),
}
PACKS["mixed"] = tuple(k for kinds in PACKS.values() for k in kinds)
TAGS = {  # wedge tag and colour group per type
    "club": ("CLUB", "club"), "nation": ("COUNTRY", "country"), "league": ("LEAGUE", "league"),
    "letter": ("LAST", "letter"), "decade": ("DECADE", "era"), "position": ("PLAYS", "position"),
    "theme": ("WORD", "name"), "shirts": ("SHIRT", "jersey"),
}  # fmt: skip
_CLUB_WORDS = re.compile(
    r"\b(Football Club|1\. Fußballclub|Società Sportiva|Associazione (Sportiva|Calcio)|"
    r"Futbol Club|Club de Fútbol|Calcio|(?<!1\.)FC|CF|AFC|SC|AC)\b|S\.p\.A\."
)


@dataclass(frozen=True)
class Man:
    player_id: int
    name: str
    norm: str
    position: str
    value: float
    keys: frozenset[str]  # "type:value" constraints the player meets


@dataclass
class Roster:
    players: dict[int, Man]
    holders: dict[str, list[int]]


_cache: tuple[object, Roster] | None = None


def roster(db: Session) -> Roster:
    """Built once per data import."""
    global _cache
    key = (str(db.get_bind().engine.url), db.scalar(select(func.max(DataImport.id))))
    if _cache and _cache[0] == key:
        return _cache[1]
    member = grid.memberships(db)
    totals = db.execute(
        text(
            "SELECT p.player_id, p.display_name, p.last_name, p.position, SUM(s.appearances), "
            "SUM(s.goals), SUM(s.assists), SUM(s.minutes), array_agg(DISTINCT s.season) "
            "FROM players p JOIN season_stats s ON s.player_id = p.player_id "
            "GROUP BY p.player_id ORDER BY p.player_id"
        )
    )
    out = Roster({}, {})
    for pid, name, last, position, apps, goals, assists, minutes, seasons in totals:
        if position in ("GK", "CB", "FB"):
            value = apps + minutes / 90
        else:
            value = apps + GOAL_VALUE * goals + ASSIST_VALUE * assists
        norm = normalize(name)
        words = norm.split() or [""]
        keys = {k for k in member[pid] if not k.startswith("number:")}
        numbers = [int(k[7:]) for k in member[pid] if k.startswith("number:")]
        keys |= {f"shirts:{v}" for v, (a, b) in SHIRTS.items() if any(a <= n <= b for n in numbers)}
        keys |= {
            f"decade:{v}"
            for v, (a, b) in DECADES.items()
            if any(a <= s + 1 and s <= b for s in seasons)
        }
        keys |= {f"theme:{v}" for v, found in THEMES.items() if set(found) & set(words)}
        initial = (normalize(last or "") or words[-1])[:1].upper()  # "De Bruyne" is D
        if initial in set(ascii_uppercase):
            keys.add(f"letter:{initial}")
        out.players[pid] = Man(pid, name, norm, position, float(value), frozenset(keys))
        for k in keys:
            out.holders.setdefault(k, []).append(pid)
    _cache = (key, out)
    return out


def values(db: Session, kind: str, difficulty: str) -> list[str]:
    """Every value of one constraint type; some may match nobody (the spin checks)."""
    if kind == "club":
        return [str(c) for c in grid.clubs(db)]
    if kind == "league":
        return list(LEAGUES)
    if kind == "position":
        return list(POSITIONS)
    found = roster(db)
    if kind == "nation":
        return sorted(k[7:] for k in found.holders if k.startswith("nation:"))
    if kind == "letter":
        floor = COMMON_LETTER * len(found.players) if difficulty == "easy" else 0
        return [c for c in ascii_uppercase if len(found.holders.get(f"letter:{c}", ())) >= floor]
    fixed: dict[str, dict[str, Any]] = {"decade": DECADES, "theme": THEMES, "shirts": SHIRTS}
    return list(fixed[kind])


def label(db: Session, kind: str, value: str) -> str:
    """The full sentence shown with the pick."""
    if kind == "letter":
        return f"Last name starts with {value}"
    if kind == "decade":
        return f"Played in the {value} (a season such as 2019/20 counts for both)"
    if kind == "theme":
        return f"Name theme: {value.lower()}"
    if kind == "shirts":
        return f"Wore a shirt number from {value.replace('-', ' to ')}"
    return connections.label(f"{kind}:{value}", grid.clubs(db) if kind == "club" else {})


def short(db: Session, kind: str, value: str) -> str:
    """What fits on a wedge."""
    if kind == "club":
        name = grid.clubs(db)[int(value)][0]
        if len(name) > 14:  # one that fits is left alone: "Paris FC" is not "Paris"
            name = " ".join(_CLUB_WORDS.sub("", name).split())
    elif kind == "league":
        name = LEAGUES[value]
    else:
        return f"#{value}" if kind == "shirts" else value
    return name if len(name) <= 14 else name[:13].rstrip() + "."


def wedge(db: Session, kind: str, value: str) -> dict[str, str]:
    tag, group = TAGS[kind]
    return {
        "tag": tag,
        "group": group,
        "label": short(db, kind, value),
        "full": label(db, kind, value),
    }
