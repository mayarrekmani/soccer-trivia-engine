"""Dream Team spin draft: a constraint is spun before every pick.

The best possible score is the best way to take one different player from each spun constraint
and put each in a different slot.
"""

import heapq
import itertools
import random
from typing import Any

from sqlalchemy.orm import Session

from app.soccer import players, wheel
from app.soccer.positions import POSITIONS
from app.soccer.wheel import Man

_DEF, _MID, _FWD = ("CB", "FB"), ("DM", "CM", "AM"), ("W", "ST")
SLOTS: dict[str, tuple[str, ...]] = {
    "GK": ("GK",), "DEF1": _DEF, "DEF2": _DEF, "MID1": _MID, "MID2": _MID,
    "FWD1": _FWD, "FWD2": _FWD, "FLEX": tuple(p for p in POSITIONS if p != "GK"),
}  # fmt: skip
MIN_WEDGES, MAX_WEDGES, MIXED_EACH = 8, 12, 3
RESPINS = 2
FAMOUS_SLOT = 3  # easy: well-known players each empty slot should have
GRADES = ((97, "A+"), (90, "A"), (80, "B"), (65, "C"), (50, "D"), (0, "F"))


class NoValidConstraint(Exception):
    pass


def grade(percent: float) -> str:
    return next(g for floor, g in GRADES if percent >= floor)


def pool(db: Session, c: dict[str, str]) -> dict[int, Man]:
    """Every player who may be picked under constraint `c`."""
    r = wheel.roster(db)
    return {i: r.players[i] for i in r.holders.get(f"{c['type']}:{c['value']}", ())}


def _face(db: Session, target: tuple[str, str], others: list[tuple[str, str]]) -> dict[str, Any]:
    """The wheel as it will be drawn: the outcome among other playable wedges, never fewer than
    MIN_WEDGES (a short list is repeated)."""
    shown = [target, *random.sample(others, min(MAX_WEDGES - 1, len(others)))]
    if len(shown) < MIN_WEDGES:
        shown = (shown * MIN_WEDGES)[:MIN_WEDGES]
    random.shuffle(shown)
    return {"wedges": [wheel.wedge(db, *c) for c in shown], "landed": shown.index(target)}


def spin(
    db: Session,
    pack: str,
    open_slots: list[str],
    used: set[int],
    spent: list[str],
    difficulty: str = "medium",
) -> tuple[dict[str, str], dict[str, Any]]:
    """(constraint, wheel). The server picks the outcome first, among constraints under which
    some open slot has an unused eligible player; `spent` holds "type:value" keys.

    A value repeats only when the pack has run out.
    """
    r = wheel.roster(db)
    groups = {g for s in open_slots for g in SLOTS[s]}
    free: set[str] = set()
    for p in r.players.values():
        if p.position in groups and p.player_id not in used:
            free |= p.keys
    cands: list[tuple[str, str]] = []
    for kind in wheel.PACKS[pack]:
        values = wheel.values(db, kind, difficulty)
        if pack == "mixed":  # a few of each, so one large pack does not crowd the wheel
            values = random.sample(values, len(values))
        found = [(kind, v) for v in values if f"{kind}:{v}" in free]
        cands += found[:MIXED_EACH] if pack == "mixed" else found
    if not cands:
        raise NoValidConstraint
    fresh = [c for c in cands if ":".join(c) not in spent]
    # the value just played comes last: better the same again than a draft that cannot finish
    pick = fresh or [c for c in cands if not spent or ":".join(c) != spent[-1]] or cands
    target = random.choice(pick)
    famous = players.pool(db, difficulty) if difficulty == "easy" else None
    if famous is not None:  # a thin pool of famous players still beats no spin
        known = famous - used
        for kind, value in random.sample(pick, len(pick)):
            here = [r.players[i].position for i in r.holders[f"{kind}:{value}"] if i in known]
            if all(sum(p in SLOTS[s] for p in here) >= FAMOUS_SLOT for s in open_slots):
                target = (kind, value)
                break
    constraint = {"type": target[0], "value": target[1], "label": wheel.label(db, *target)}
    return constraint, _face(db, target, [c for c in cands if c != target])


Lineup = list[tuple[str, Man]]


ORDER = sorted(SLOTS, key=lambda s: s == "FLEX")  # FLEX is filled from what is left


def _fill(ranked: dict[str, list[Man]], slots: list[str], banned: set[int]) -> Lineup | None:
    """Different players for these slots from one constraint; greedy is exact here."""
    used, out = set(banned), []
    for slot in slots:
        c = next((c for c in ranked[slot] if c.player_id not in used), None)
        if c is None:
            return None
        used.add(c.player_id)
        out.append((slot, c))
    return out


def best(pools: list[dict[int, Man]]) -> Lineup:
    """(slot, player) with the largest total: one player per spin, no slot or player twice.

    Spins of the same constraint are one group that may fill that many slots. Exact: solve each
    set of groups ignoring that a player may be in two of them, and where one was used twice, try
    again with them left in only one group, best bound first.
    """
    groups: dict[frozenset[int], tuple[dict[int, Man], int]] = {}
    for p in pools:
        key = frozenset(p)
        groups[key] = (p, groups.get(key, (p, 0))[1] + 1)
    ranked = [
        {
            s: sorted(
                (c for c in p.values() if c.position in g), key=lambda c: (-c.value, c.player_id)
            )
            for s, g in SLOTS.items()
        }
        for p, _ in groups.values()
    ]
    counts = [n for _, n in groups.values()]
    masks = {m: [s for s in ORDER if m >> list(SLOTS).index(s) & 1] for m in range(1 << len(SLOTS))}

    def relaxed(banned: frozenset[tuple[int, int]]) -> tuple[float, Lineup]:
        states: dict[int, tuple[float, Lineup]] = {0: (0.0, [])}
        for i, (slots_of, n) in enumerate(zip(ranked, counts, strict=True)):
            out = {pid for g, pid in banned if g == i}
            options = []
            for m, slots in masks.items():
                if 0 < len(slots) <= n and (got := _fill(slots_of, slots, out)) is not None:
                    options.append((m, sum(c.value for _, c in got), got))
            after = dict(states)  # a group may also stay unused
            for mask, (total, chosen) in states.items():
                for m, value, got in options:
                    if mask & m:
                        continue
                    if mask | m not in after or total + value > after[mask | m][0]:
                        after[mask | m] = (total + value, chosen + got)
            states = after
        return max(states.values(), key=lambda x: x[0])

    order = itertools.count()
    seen: set[frozenset[tuple[int, int]]] = set()
    queue: list[tuple[float, int, frozenset[tuple[int, int]], Lineup]] = []

    def push(banned: frozenset[tuple[int, int]]) -> None:
        if banned not in seen:
            seen.add(banned)
            value, chosen = relaxed(banned)
            heapq.heappush(queue, (-value, next(order), banned, chosen))

    push(frozenset())
    keys = list(groups)
    while True:
        _, _, banned, chosen = heapq.heappop(queue)
        ids = [c.player_id for _, c in chosen]
        twice = next((p for p in ids if ids.count(p) > 1), None)
        if twice is None:
            return chosen
        holders = [i for i, k in enumerate(keys) if twice in k and (i, twice) not in banned]
        for keep in holders:  # only one of these groups may still offer them
            push(banned | {(i, twice) for i in holders if i != keep})
