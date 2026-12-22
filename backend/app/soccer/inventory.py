"""A player's card inventory (H5).

`grant` is the only code that writes card ownership (R450); its caller is pack opening (packs.py).
"""

import random
import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory
from app.engine import tuning as t
from app.soccer import cardview


def grant(db: Session, pid: uuid.UUID, card_ids: list[str], source: str) -> None:
    """Add one copy of each card; a card already held gains a copy and keeps its first source."""
    for cid in card_ids:
        ins = insert(CardInventory).values(progress_id=pid, card_id=cid, source=source)
        db.execute(
            ins.on_conflict_do_update(
                index_elements=["progress_id", "card_id"],
                set_={"quantity": CardInventory.quantity + 1},
            )
        )


def starter_ids(pool: list[Card], seed: str) -> list[str]:
    """A guaranteed mix: the rarities in t.STARTER, different positions where the pool allows."""
    rng = random.Random(seed)
    order = [r for r in t.RARITIES]
    picked: list[Card] = []
    for rarity, n in t.STARTER:
        for _ in range(n):
            # the wanted rarity, else the next one down, then anything left
            want = [c for r in order[order.index(rarity) :: -1] for c in pool if c.rarity == r]
            left = [c for c in want if c not in picked] or [c for c in pool if c not in picked]
            fresh = [c for c in left if c.position not in {p.position for p in picked}]
            picked.append(rng.choice(sorted(fresh or left, key=lambda c: c.card_id)))
    return [c.card_id for c in picked]


def open_book(db: Session, row: Any) -> list[dict[str, Any]]:
    """The inventory, best cards first."""
    used = row.state.get("used", {})
    clubs = cardview.clubs(db)
    rows = db.execute(
        select(CardInventory, Card)
        .join(Card, Card.card_id == CardInventory.card_id)
        .where(CardInventory.progress_id == row.id)
        .order_by(Card.overall_rating.desc(), Card.card_id)
    )
    return [
        {
            **cardview.summary(c, clubs),
            "colors": None,  # shortcut: no club color table yet, S7 adds one
            "quantity": i.quantity, "level": i.level, "source": i.source,
            "used": used.get(c.card_id, 0),
            "shown": min(t.MAX_RATING, c.overall_rating + i.level),
            "acquired_at": i.acquired_at.isoformat(),
        }
        for i, c in rows
    ]  # fmt: skip


def move(db: Session, src: uuid.UUID, dst: uuid.UUID) -> None:
    """Sign-up import: the browser's cards join the account's; copies add up."""
    for i in db.scalars(select(CardInventory).where(CardInventory.progress_id == src)):
        ins = insert(CardInventory).values(
            progress_id=dst, card_id=i.card_id, quantity=i.quantity, level=i.level, source=i.source,
            acquired_at=i.acquired_at,
        )  # fmt: skip
        db.execute(
            ins.on_conflict_do_update(
                index_elements=["progress_id", "card_id"],
                set_={
                    "quantity": CardInventory.quantity + i.quantity,
                    "level": func.greatest(CardInventory.level, i.level),
                },
            )
        )
        db.delete(i)
