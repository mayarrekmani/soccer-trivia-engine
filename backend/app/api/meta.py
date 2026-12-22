from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import FEATURES, settings
from app.db.models import DataImport, Player
from app.db.session import get_session

router = APIRouter()


class Meta(BaseModel):
    imported_at: str
    players: int
    features: list[str]


@router.get("/meta")
def meta(session: Annotated[Session, Depends(get_session)]) -> Meta:
    latest = session.scalar(select(func.max(DataImport.imported_at)))
    if latest is None:
        raise HTTPException(503, "no data loaded")
    return Meta(
        imported_at=latest.isoformat(),
        players=session.scalar(select(func.count()).select_from(Player)) or 0,
        features=[f for f in FEATURES if settings.enabled(f)],
    )
