from typing import Annotated, Any

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api import schemas as s
from app.api.deps import Db
from app.db.models import Player
from app.soccer import names

router = APIRouter()


@router.get("/players/search", response_model=list[s.PlayerHit])
def search(db: Db, q: Annotated[s.Clean, Query(min_length=2)]) -> list[dict[str, Any]]:
    ids = names.search(db, q)
    found = {p.player_id: p for p in db.scalars(select(Player).where(Player.player_id.in_(ids)))}
    return [
        {
            "player_id": str(i), "name": found[i].display_name, "position": found[i].position,
            "first_season": found[i].first_season, "last_season": found[i].last_season,
        }
        for i in ids
    ]  # fmt: skip
