"""Ultimate Team cards: the catalogue and one card's front and back."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.progress import Anon, _row
from app.db.models import Card, CardInventory, PlayerProgress
from app.engine import clock
from app.engine import daily as calendar
from app.engine import tuning as t
from app.soccer import album, cardview, inventory, packs, squad, upgrades

router = APIRouter(prefix="/ultimate")


@router.get("/cards")
def catalogue(db: Db) -> list[dict[str, Any]]:
    return cardview.catalogue(db)


@router.get("/cards/{card_id}")
def card(card_id: s.Clean, db: Db) -> dict[str, Any]:
    c = db.get(Card, card_id)
    if c is None:
        raise HTTPException(404, "no such card")
    return cardview.detail(db, c)


@router.get("/owned")
def owned(db: Db, user: User, x_player: Anon = None) -> list[str]:
    """Players the caller holds a card of, for the badge in suggestions. Reading creates nothing."""
    where = (
        PlayerProgress.account_id == user.id
        if user
        else (PlayerProgress.id == x_player) & PlayerProgress.account_id.is_(None)
    )
    if not (user or x_player):
        return []
    held = (
        select(Card.player_id)
        .join(CardInventory, CardInventory.card_id == Card.card_id)
        .join(PlayerProgress, PlayerProgress.id == CardInventory.progress_id)
        .where(where)
    )
    return sorted(str(i) for i in set(db.scalars(held)))


@router.post("/collection")
def collection(db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    """The player's cards, after paying any goal reached. No card is granted here."""
    row = _row(db, user, x_player)
    cards = inventory.open_book(db, row)
    rewards = upgrades.settle(db, row, calendar.puzzle_date(clock.now()))
    out = {
        "cards": cards, "pages": album.pages(db), "unique": len(cards),
        "copies": sum(c["quantity"] for c in cards),
        "training": row.state.get("training", 0), "coins": packs.balance(db, row.id),
        "cap": t.COIN_DAILY_CAP,
        "left": packs.left_today(db, row.id, calendar.puzzle_date(clock.now())),
        "rewards": rewards,
        "costs": {
            "points": t.UPGRADE_POINTS, "coins": t.UPGRADE_COINS,
            "per_duplicate": dict(zip(t.RARITIES, t.TRAINING_POINTS, strict=True)),
        },
    }  # fmt: skip
    db.commit()
    return out


class SquadIn(BaseModel):
    slots: dict[s.Clean, s.Clean | None] | None = None  # absent: only look


@router.post("/squad")
def my_squad(body: SquadIn, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    if body.slots is not None:
        try:
            squad.save(db, row, body.slots)
        except packs.PackError as e:
            db.rollback()
            raise HTTPException(e.status, e.message) from None
    out = squad.view(db, row)
    db.commit()
    return out
