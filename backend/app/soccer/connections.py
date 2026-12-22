"""Connections: four players, four possible links, exactly one of them true of all four.

A wrong option holds for at most one of the four on easy, two on medium, and as many as
possible (never all four) on hard.
"""

import random
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import GameSession, Player, PlayerPhoto, Question
from app.engine import rounds
from app.soccer import grid, players
from app.soccer.detective import POSITION_NAMES
from app.soccer.players import COVERAGE_RULE, LEAGUES, NoValidCombination

NEAR = {"easy": 1, "medium": 2, "hard": 3}  # players a wrong option may hold for


def label(key: str, clubs: dict[int, tuple[str, set[str]]]) -> str:
    kind, value = key.split(":", 1)
    if kind == "club":
        return f"Played for {clubs[int(value)][0]}"
    if kind == "league":
        return f"Played in the league of {LEAGUES[value]}"
    if kind == "nation":
        return f"Nationality: {value}"
    if kind == "position":
        return f"Position: {POSITION_NAMES[value]}"
    return f"Wore shirt number {value}"


def _wrong_options(
    wrong: list[str],
    held: dict[str, int],
    names: dict[str, str],
    key: str,
    difficulty: str,
    rng: random.Random,
) -> list[str]:
    """Three labels. One shares the answer's kind, so the kind alone gives nothing away."""
    by_kind: dict[str, list[str]] = {}
    for k in rng.sample(wrong, len(wrong)):
        by_kind.setdefault(k.split(":")[0], []).append(k)
    if difficulty == "hard":  # near misses first; ties stay shuffled
        for keys in by_kind.values():
            keys.sort(key=lambda k: -held[k])
    chosen: list[str] = []
    kind = key.split(":")[0]
    while by_kind and len(chosen) < 3:
        if kind not in by_kind:
            kind = rng.choice(sorted(by_kind))
        found = names[by_kind[kind].pop(0)]
        if not by_kind[kind]:
            del by_kind[kind]
        if found not in chosen:
            chosen.append(found)
            kind = ""  # the next one from any kind
    return chosen


def _faces(db: Session, four: list[int]) -> list[dict[str, Any]]:
    """These four are named in the question, so their photo links give nothing away."""
    people = {
        p.player_id: p.display_name
        for p in db.scalars(select(Player).where(Player.player_id.in_(four)))
    }
    photos = {
        p.player_id: p
        for p in db.scalars(select(PlayerPhoto).where(PlayerPhoto.player_id.in_(four)))
    }
    return [
        {"name": people[i], "headshot_url": None}
        | (
            {"headshot_url": ph.url, "author": ph.author, "license": ph.license,
             "page_url": ph.page_url}
            if (ph := photos.get(i))
            else {}
        )
        for i in four
    ]  # fmt: skip


def build(db: Session, difficulty: str, rng: random.Random) -> dict[str, Any]:
    for d in players.chain(difficulty):
        try:
            return _build(db, difficulty, rng, players.pool(db, d))
        except NoValidCombination:
            continue
    raise NoValidCombination


def _build(
    db: Session, difficulty: str, rng: random.Random, famous: set[int] | None
) -> dict[str, Any]:
    games = players.games(db)
    ids = [p for p in games if famous is None or p in famous]
    member = grid.memberships(db, ids)
    holders: dict[str, list[int]] = {}
    for pid in sorted(member):
        for key in member[pid]:
            holders.setdefault(key, []).append(pid)
    by_kind: dict[str, list[str]] = {}
    for key in sorted(holders):
        if len(holders[key]) >= 4:
            by_kind.setdefault(key.split(":")[0], []).append(key)
    if not by_kind:
        raise NoValidCombination
    clubs = grid.clubs(db)
    names = {k: label(k, clubs) for k in sorted(holders)}
    for _ in range(20):
        key = rng.choice(by_kind[rng.choice(sorted(by_kind))])  # a kind first, then a value
        pool = holders[key]
        if difficulty == "easy":  # the best-known half
            ranked = sorted(pool, key=lambda i: games[i], reverse=True)
            pool = ranked[: max(4, len(ranked) // 2)]
        four = rng.sample(pool, 4)
        held = {k: sum(k in member[i] for i in four) for k in names}
        wrong = [k for k, n in held.items() if n <= NEAR[difficulty] and names[k] != names[key]]
        chosen = _wrong_options(wrong, held, names, key, difficulty, rng)
        if len(chosen) == 3:
            options = [*chosen, names[key]]
            rng.shuffle(options)
            return {"players": _faces(db, four), "options": options, "connection": names[key]}
    raise NoValidCombination


def new_round(db: Session, session: GameSession, difficulty: str) -> Question:
    built = build(db, difficulty, random.Random())
    last = players.last_season(db)
    payload = {
        "public": {
            "mode": "connections",
            "difficulty": difficulty,
            "round_type": "single",
            "prompt": "What connects these four players?",
            "rules_text": f"One guess. Top five leagues, to mid {last + 1}. {COVERAGE_RULE}",
            "players": built["players"],
            "options": built["options"],
        },
        "connection": built["connection"],
        "round": {"max_attempts": 1, "ends_on_correct": True},
    }
    return rounds.new_question(db, session, "connections", payload)
