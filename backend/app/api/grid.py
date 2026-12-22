import random
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.game import _locked, _new_session, _playable, _stats
from app.db.models import Question, UserAnswer
from app.engine import clock, rounds
from app.soccer import grid as g
from app.soccer import names, players

router = APIRouter(prefix="/grid")

MODE = "grid"
Index = Annotated[int, Field(ge=0, le=2)]


class StartIn(BaseModel):
    session_id: uuid.UUID | None = None
    difficulty: s.Level | None = None


class Label(BaseModel):
    kind: str
    label: str


class Cell(BaseModel):
    row: int
    col: int
    player_id: str | None = None
    name: str | None = None
    points: int = 0
    eligible: int | None = None  # shown once the cell is filled or the round is over
    examples: list[str] | None = None  # after the round, for empty cells


class GridOut(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    rows: list[Label]
    cols: list[Label]
    cutoff: int
    cells: list[Cell]
    guesses_left: int
    over: bool
    stats: s.StatsOut
    rules_text: str


class GuessIn(BaseModel):
    challenge_id: uuid.UUID
    row: Index
    col: Index
    answer: s.Clean | None = None
    player_id: s.PlayerId | None = None


class GuessOut(GridOut):
    result: str  # correct | incorrect | rejected
    message: str


def _view(db: Session, q: Question) -> dict[str, Any]:
    grid, filled = q.payload["grid"], q.payload["cells"]
    over = rounds.is_over(q)
    cells = []
    for r in range(3):
        for c in range(3):
            got = filled.get(f"{r},{c}")
            cell: dict[str, Any] = {"row": r, "col": c} | (got or {})
            if got or over:
                cell["eligible"] = grid["counts"][r][c]
            if over and not got:
                cell["examples"] = q.payload.get("examples", {}).get(f"{r},{c}")
            cells.append(cell)
    return {
        "challenge_id": q.id, "session_id": q.session_id, "rows": grid["rows"],
        "cols": grid["cols"], "cutoff": grid["cutoff"], "cells": cells,
        "guesses_left": g.GUESSES - q.payload["used"], "over": over,
        "stats": _stats(db, q.session_id),
        "rules_text": players.COVERAGE_RULE,
    }  # fmt: skip


def _end(db: Session, q: Question) -> None:
    if "examples" not in q.payload:
        empty = [(r, c) for r in range(3) for c in range(3) if f"{r},{c}" not in q.payload["cells"]]
        q.payload = q.payload | {"examples": g.examples(db, q.payload["grid"], empty)}
    q.revealed_at = q.revealed_at or clock.now()


@router.post("/start", response_model=GridOut, status_code=201)
def start(body: StartIn, db: Db, user: User) -> GridOut:
    if body.session_id:
        sess = _playable(db, body.session_id, user, MODE)
    else:
        sess = _new_session(
            db,
            {"mode": MODE, "difficulty": "medium", "round_type": "unlimited",
             "time_limit_seconds": 60},
            user,
        )  # fmt: skip
    level = body.difficulty or "medium"
    try:
        grid = g.build(db, random.Random(), level)
    except g.NoValidGrid:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    payload = {
        "public": {"prompt": "Grid", "difficulty": level},
        "grid": grid,
        "cells": {},
        "used": 0,
        "round": {"max_attempts": None, "ends_on_correct": False},
    }
    q = rounds.new_question(db, sess, MODE, payload)
    out = GridOut.model_validate(_view(db, q))
    db.commit()
    return out


def _grid_round(db: Session, challenge_id: uuid.UUID) -> Question:
    q = _locked(db, challenge_id)
    if q.mode != MODE:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    return q


@router.post("/guess", response_model=GuessOut)
def guess(body: GuessIn, db: Db) -> GuessOut:
    if not (body.answer and body.answer.strip()) and not body.player_id:
        raise HTTPException(422, "answer or player_id is required")
    q = _grid_round(db, body.challenge_id)
    if rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    key, cells = f"{body.row},{body.col}", q.payload["cells"]
    ids = names.resolve(db, body.answer, body.player_id)
    used = {c["player_id"] for c in cells.values()}

    def reply(result: str, message: str) -> GuessOut:
        out = GuessOut.model_validate(_view(db, q) | {"result": result, "message": message})
        db.commit()
        return out

    if key in cells:
        return reply("rejected", "That square is already filled.")
    if not ids:
        return reply("rejected", "No player goes by that name. No guess used.")
    if all(i in used for i in ids):
        return reply("rejected", "That player is already on the grid. No guess used.")

    grid = q.payload["grid"]
    want = g.keys_of(grid, body.row, body.col)
    member = g.memberships(db, [int(i) for i in ids])
    fits = [i for i in ids if i not in used and want <= member.get(int(i), set())]
    tried = [f"{key},{i}" for i in ids]
    if not fits and set(tried) <= set(q.payload.get("wrong", [])):  # a resend costs nothing
        return reply("incorrect", "That player does not meet both.")
    st = rounds.stats_of(db, q.session_id, lock=True)
    st.attempts += 1
    pid, points = (fits[0] if fits else ids[0]), 0
    if fits:
        points = g.points(grid["counts"][body.row][body.col])
        st.score += points
        st.correct += 1
        name = players.names(db, {pid})[pid]
        cells = cells | {key: {"player_id": pid, "name": name, "points": points}}
    db.add(
        UserAnswer(
            question_id=q.id,
            submitted=body.answer or pid,
            player_id=pid,
            result="correct" if fits else "incorrect",
            points=points,
            created_at=clock.now(),
        )
    )
    wrong = q.payload.get("wrong", []) + ([] if fits else tried)
    q.payload = q.payload | {"cells": cells, "used": q.payload["used"] + 1, "wrong": wrong}
    if q.payload["used"] >= g.GUESSES or len(cells) == 9:
        _end(db, q)
    db.flush()
    if fits:
        return reply("correct", f"Correct. +{points}.")
    return reply("incorrect", "That player does not meet both.")


@router.post("/finish", response_model=GridOut)
def finish(body: s.RevealIn, db: Db) -> GridOut:
    q = _grid_round(db, body.challenge_id)
    _end(db, q)  # also a grid that a newer round closed: it has no examples yet
    out = GridOut.model_validate(_view(db, q))
    db.commit()
    return out
