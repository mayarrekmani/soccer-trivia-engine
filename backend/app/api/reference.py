from typing import Annotated, Any

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.api import schemas as s
from app.api.deps import Db
from app.db.models import Club, Player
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


class TeamOut(BaseModel):
    team_id: str
    name: str
    nickname: str | None = None
    logo_url: str | None = None  # no badges, kits or club colours
    color: str | None = None
    color2: str | None = None


@router.get("/teams", response_model=list[TeamOut])
def teams(db: Db) -> list[TeamOut]:
    """The clubs a favorite club is picked from: every club of the five leagues."""
    found = db.scalars(select(Club).where(Club.league.is_not(None)).order_by(Club.name))
    return [TeamOut(team_id=str(c.club_id), name=c.name) for c in found]
