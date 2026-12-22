"""The squad (R462): the eight Dream Team slots, filled from owned cards. The server decides what a
slot accepts, what is owned and what the overall is."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, PlayerProgress
from app.soccer import cardview
from app.soccer.dreamteam import SLOTS
from app.soccer.packs import PackError
from app.soccer.upgrades import shown


def _cards(db: Session, pid: uuid.UUID, ids: list[str]) -> dict[str, tuple[Card, int]]:
    rows = db.execute(
        select(Card, CardInventory.level)
        .join(CardInventory, CardInventory.card_id == Card.card_id)
        .where(CardInventory.progress_id == pid, Card.card_id.in_(ids))
    )
    return {c.card_id: (c, level) for c, level in rows}


def save(db: Session, row: PlayerProgress, slots: dict[str, str | None]) -> None:
    """Replace the lineup. Every filled slot needs an owned card of an accepted position, and no
    player may fill two slots."""
    if set(slots) - set(SLOTS):
        raise PackError(422, "unknown slot")
    filled = {s: c for s, c in slots.items() if c}
    owned = _cards(db, row.id, list(filled.values()))
    for slot, cid in filled.items():
        if cid not in owned:
            raise PackError(422, "you do not own that card")
        if owned[cid][0].position not in SLOTS[slot]:
            raise PackError(422, f"{slot} takes {', '.join(SLOTS[slot])}")
    if len({owned[c][0].player_id for c in filled.values()}) != len(filled):
        raise PackError(422, "a player can fill only one slot")
    row.state = row.state | {"squad": {s: filled.get(s) for s in SLOTS}}


def view(db: Session, row: PlayerProgress) -> dict[str, Any]:
    """The overall is the mean shown rating over all eight slots; an empty slot counts as 0."""
    saved = row.state.get("squad") or {}
    owned = _cards(db, row.id, [c for c in saved.values() if c])
    names = cardview.clubs(db)
    out, total = [], 0
    for slot, accepts in SLOTS.items():
        got = owned.get(saved.get(slot) or "")
        card = None
        if got:
            rating = shown(got[0].overall_rating, got[1])
            total += rating
            card = cardview.summary(got[0], names) | {"shown": rating}
        out.append({"slot": slot, "accepts": list(accepts), "card": card})
    return {"slots": out, "overall": round(total / len(SLOTS), 1)}
