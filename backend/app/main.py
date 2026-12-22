from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api import (
    accounts,
    avatar,
    connections,
    daily,
    detective,
    dreamteam,
    endless,
    game,
    grid,
    meta,
    milestones,
    packs,
    photo,
    progress,
    quests,
    reference,
    ultimate,
    upgrades,
)
from app.config import settings
from app.db.session import get_session
from app.limits import RateLimit

app = FastAPI(title="Soccer Trivia Engine")
app.add_middleware(RateLimit)  # inside CORS, so the browser can read a refusal
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],  # no credentials: cookies only travel through the website
)
for module in (
    meta,
    game,
    detective,
    grid,
    connections,
    dreamteam,
    endless,
    daily,
    milestones,
    reference,
    photo,
    accounts,
    progress,
    avatar,
    quests,
    ultimate,
    packs,
    upgrades,
):
    app.include_router(module.router)
app.include_router(accounts.public)


@app.exception_handler(RequestValidationError)
def invalid_input(_: Request, exc: RequestValidationError) -> JSONResponse:
    """422 with a plain detail string; never echo the input (it may not be encodable)."""
    detail = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors())
    return JSONResponse({"detail": detail}, status_code=422)


@app.get("/health")
def health(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as e:
        raise HTTPException(status_code=503, detail="database unavailable") from e
    return {"status": "ok"}
