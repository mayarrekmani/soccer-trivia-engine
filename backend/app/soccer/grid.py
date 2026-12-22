"""The 3x3 grid: a player in a cell must meet its row and its column.

Rows are clubs; columns are clubs, nationalities or leagues. Membership is decided here, in one
place, both when a grid is built and when a guess is checked. A club counts for league games since
2012/13 and for recorded moves before then, and so does the league of that club.
"""

import math
import random
from dataclasses import asdict, dataclass
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Player
from app.engine.tuning import GRID_GUESSES, MIN_CELL
from app.soccer import players
from app.soccer.players import FIRST_SEASON, LEAGUES

GUESSES = GRID_GUESSES
TRIES = 3000


class NoValidGrid(Exception):
    pass


@dataclass(frozen=True)
class Criterion:
    kind: str  # club | nation | league
    value: str
    label: str


def memberships(db: Session, ids: list[int] | None = None) -> dict[int, set[str]]:
    """Player ID to the keys ("kind:value") that player meets."""
    where = "player_id = ANY(:ids)" if ids is not None else "TRUE"
    params = {"ids": ids, "from": f"{FIRST_SEASON}-07-01"}
    out: dict[int, set[str]] = {}
    for pid, nation, position in db.execute(
        text(f"SELECT player_id, nationality, position FROM players WHERE {where}"), params
    ):
        out[pid] = {f"position:{position}"} | ({f"nation:{nation}"} if nation else set())
    for pid, club, league, number in db.execute(
        text(f"SELECT player_id, club_id, league, shirt_number FROM season_stats WHERE {where}"),
        params,
    ):
        out[pid] |= {f"club:{club}", f"league:{league}"}
        if number:
            out[pid].add(f"number:{number}")
    # spells before the appearance data, at clubs the data knows
    covered = clubs(db)
    for pid, a, b in db.execute(
        text(
            "SELECT player_id, from_club_id, to_club_id FROM transfers "
            f"WHERE transfer_date < CAST(:from AS date) AND {where}"
        ),
        params,
    ):
        for c in (a, b):
            if c in covered:
                out[pid] |= {f"club:{c}"} | {f"league:{v}" for v in covered[c][1]}
    return out


def clubs(db: Session) -> dict[int, tuple[str, set[str]]]:
    """Every club with league games: its name and the leagues it played in."""
    if "clubs" not in db.info:  # once per request
        out: dict[int, tuple[str, set[str]]] = {}
        for club, name, league in db.execute(
            text(
                "SELECT DISTINCT s.club_id, c.name, s.league FROM season_stats s "
                "JOIN clubs c ON c.club_id = s.club_id ORDER BY s.club_id"
            )
        ):
            out.setdefault(club, (name, set()))[1].add(league)
        db.info["clubs"] = out
    cached: dict[int, tuple[str, set[str]]] = db.info["clubs"]
    return cached


def points(eligible: int) -> int:
    """Rarer cells are worth more: 100 at the minimum, halving when four times as many fit."""
    return max(10, round(100 * math.sqrt(MIN_CELL / eligible)))


def build(db: Session, rng: random.Random, difficulty: str = "hard") -> dict[str, Any]:
    """Six criteria whose nine crossings each have at least MIN_CELL eligible players."""
    member = memberships(db)
    for d in players.chain(difficulty):
        try:
            return _build(db, rng, member, players.pool(db, d))
        except NoValidGrid:
            continue
    raise NoValidGrid


def _build(
    db: Session, rng: random.Random, member: dict[int, set[str]], famous: set[int] | None
) -> dict[str, Any]:
    holders: dict[str, set[int]] = {}  # everyone, so counts and points stay honest
    for pid, keys in member.items():
        for k in keys:
            holders.setdefault(k, set()).add(pid)
    # a tier with a pool also needs enough well-known players in every cell
    seen = holders if famous is None else {k: v & famous for k, v in holders.items()}
    known = clubs(db)
    nations = sorted(k.split(":", 1)[1] for k in holders if k.startswith("nation:"))
    every = [
        *(Criterion("club", str(c), name) for c, (name, _) in known.items()),
        *(Criterion("nation", n, f"From {n}") for n in nations),
        *(Criterion("league", k, f"League: {v}") for k, v in LEAGUES.items()),
    ]
    by_kind: dict[str, list[Criterion]] = {}
    for c in every:
        if len(seen.get(f"{c.kind}:{c.value}", ())) >= 9:
            by_kind.setdefault(c.kind, []).append(c)
    rows_from = by_kind.get("club", [])
    if len(rows_from) < 3:
        raise NoValidGrid

    def cross(table: dict[str, set[int]], r: Criterion, c: Criterion) -> int:
        return len(table[f"{r.kind}:{r.value}"] & table[f"{c.kind}:{c.value}"])

    for _ in range(TRIES):
        rows = rng.sample(rows_from, 3)
        # a club crossed with its own league would accept anyone who played for it
        own = set().union(*(known[int(r.value)][1] for r in rows))
        options = {
            kind: [
                c
                for c in found
                if c not in rows
                and not (kind == "league" and c.value in own)
                and all(cross(seen, r, c) >= MIN_CELL for r in rows)
            ]
            for kind, found in by_kind.items()
        }
        options = {k: v for k, v in options.items() if v}
        cols: list[Criterion] = []
        while options and len(cols) < 3:
            # a kind first, so hundreds of clubs do not crowd out the rest
            kind = rng.choice(sorted(options))
            cols.append(options[kind].pop(rng.randrange(len(options[kind]))))
            if not options[kind]:
                del options[kind]
        if len(cols) == 3:
            return {
                "rows": [asdict(c) for c in rows],
                "cols": [asdict(c) for c in cols],
                "counts": [[cross(holders, r, c) for c in cols] for r in rows],
                "cutoff": players.last_season(db),
            }
    raise NoValidGrid


def keys_of(grid: dict[str, Any], row: int, col: int) -> set[str]:
    return {f"{c['kind']}:{c['value']}" for c in (grid["rows"][row], grid["cols"][col])}


def examples(
    db: Session, grid: dict[str, Any], squares: list[tuple[int, int]], n: int = 3
) -> dict[str, list[str]]:
    """A few players who fit each square, best known first. One scan serves every square."""
    member = memberships(db)
    fits = {
        f"{r},{c}": [p for p, keys in member.items() if keys_of(grid, r, c) <= keys]
        for r, c in squares
    }
    q = text(
        "SELECT p.display_name FROM players p "
        "LEFT JOIN player_fame f ON f.player_id = p.player_id WHERE p.player_id = ANY(:ids) "
        "ORDER BY f.fame_score DESC NULLS LAST, p.display_name LIMIT :n"
    )
    return {k: list(db.scalars(q, {"ids": ids, "n": n})) for k, ids in fits.items()}


def name_of(db: Session, player_id: int) -> str:
    return db.scalars(select(Player.display_name).where(Player.player_id == player_id)).one()
