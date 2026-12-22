"""Duplicates, upgrades and goals (R455). The client names a card and a level only."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.progress import Anon, _row
from app.engine import clock
from app.engine import daily as calendar
from app.soccer import packs, upgrades

router = APIRouter(prefix="/ultimate/cards")


class UpgradeIn(BaseModel):
    to_level: int


def _day() -> Any:
    return calendar.puzzle_date(clock.now())


@router.post("/{card_id}/convert")
def convert(card_id: s.Clean, db: Db, user: User, x_player: Anon = None) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        gained = upgrades.convert(db, row, card_id)
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    out = {"gained": gained, "training": row.state.get("training", 0)}
    db.commit()
    return out


@router.post("/{card_id}/upgrade")
def upgrade(
    card_id: s.Clean, body: UpgradeIn, db: Db, user: User, x_player: Anon = None
) -> dict[str, Any]:
    row = _row(db, user, x_player)
    try:
        upgrades.upgrade(db, row, card_id, body.to_level, _day())
    except packs.PackError as e:
        db.rollback()
        raise HTTPException(e.status, e.message) from None
    rewards = upgrades.settle(db, row, _day())
    out = {
        "level": body.to_level,
        "training": row.state.get("training", 0),
        "coins": packs.balance(db, row.id),
        "rewards": rewards,
    }
    db.commit()
    return out
