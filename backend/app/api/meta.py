from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import FEATURES, settings
from app.db.models import DataImport, Player, SeasonStats
from app.db.session import get_session
from app.soccer.players import FIRST_SEASON, LEAGUES, season_label

router = APIRouter()
# what the web app may show; finished work, so never switched off
BUILT = (
    "accounts", "arcade", "avatar", "quests", "difficulty",
    "connections", "daily", "detective", "dreamteam", "endless", "grid",
)  # fmt: skip


class Meta(BaseModel):
    imported_at: str
    players: int
    features: list[str]
    leagues: list[dict[str, str]]  # {code, name}
    difficulties: list[str]
    first_season: int  # a season is its starting year
    last_season: int
    coverage: str


@router.get("/meta")
def meta(session: Annotated[Session, Depends(get_session)]) -> Meta:
    latest = session.scalar(select(func.max(DataImport.imported_at)))
    if latest is None:
        raise HTTPException(503, "no data loaded")
    present = set(session.scalars(select(SeasonStats.league).distinct()))
    last = session.scalar(select(func.max(SeasonStats.season))) or FIRST_SEASON
    return Meta(
        leagues=[{"code": k, "name": v} for k, v in LEAGUES.items() if k in present],
        difficulties=["easy", "medium", "hard", "random"],
        first_season=FIRST_SEASON,
        last_season=last,
        coverage=(
            f"League games in these top divisions, {season_label(FIRST_SEASON)} to "
            f"{season_label(last)} (data to mid {last + 1})."
        ),
        imported_at=latest.isoformat(),
        players=session.scalar(select(func.count()).select_from(Player)) or 0,
        features=[*BUILT, *(f for f in FEATURES if settings.enabled(f))],
    )
