"""Dream Team spin draft: spin, pick a player for an open slot, repeat, then finish."""

import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api import schemas as s
from app.api.deps import Db, User
from app.api.game import _locked, _new_session, _playable
from app.db.models import Player, Question, UserAnswer
from app.engine import clock, rounds
from app.soccer import dreamteam as dt
from app.soccer import names, wheel

router = APIRouter(prefix="/dreamteam")

MODE = "dream_team"
SlotName = Literal["GK", "DEF1", "DEF2", "MID1", "MID2", "FWD1", "FWD2", "FLEX"]
RULES = (
    "Score: goalkeepers and defenders get 1 per league appearance and 1 per 90 minutes; others "
    "1 per appearance, 3 per goal and 2 per assist. All top five league games in the data count."
)


class SpinIn(BaseModel):
    pack: Literal[
        "club", "country", "league", "letter", "decade", "position", "theme", "number", "mixed"
    ] = "club"
    session_id: uuid.UUID | None = None
    difficulty: s.Level | None = None


class SlotOut(BaseModel):
    slot: SlotName
    positions: list[str]


class Wedge(BaseModel):
    tag: str
    group: str
    label: str
    full: str


class Wheel(BaseModel):
    wedges: list[Wedge]
    landed: int  # chosen by the server before the wheel moves


class Constraint(BaseModel):
    type: str
    value: str
    label: str


class SpinState(BaseModel):
    challenge_id: uuid.UUID
    session_id: uuid.UUID
    pack: str
    constraint: Constraint | None  # null once all eight are filled
    wheel: Wheel | None
    slots: list[SlotOut]
    picks: dict[str, s.PlayerRef]
    respins: int
    rules_text: str


class PickIn(BaseModel):
    challenge_id: uuid.UUID
    slot: SlotName
    answer: s.Clean | None = None
    player_id: s.PlayerId | None = None


class SpinPickOut(SpinState):
    ok: bool
    reason: str | None = None
    value: float | None = None
    share: int | None = None  # of the best player that slot could have had here


class Row(BaseModel):
    slot: SlotName
    name: str | None
    value: float


class Result(BaseModel):
    percent: float
    grade: str
    points: int
    lineup: list[Row]
    optimal: list[Row]


def _state(q: Question) -> dict[str, Any]:
    spin = q.payload["spin"]
    full = len(q.payload["picks"]) == len(dt.SLOTS)
    return {
        "challenge_id": q.id,
        "session_id": q.session_id,
        "pack": spin["pack"],
        "constraint": None if full else q.payload["constraint"],
        "wheel": None if full else q.payload["wheel"],
        "slots": [{"slot": k, "positions": list(v)} for k, v in dt.SLOTS.items()],
        "picks": q.payload["picks"],
        "respins": spin["respins"],
        "rules_text": RULES,
    }


def _advance(db: Session, q: Question) -> None:
    """Spins the next constraint."""
    spin = q.payload["spin"]
    picks = q.payload["picks"]
    try:
        c, face = dt.spin(
            db,
            spin["pack"],
            [k for k in dt.SLOTS if k not in picks],
            {int(v["player_id"]) for v in picks.values()},
            spin["spent"],
            q.payload["public"]["difficulty"],
        )
    except dt.NoValidConstraint:
        db.rollback()
        raise HTTPException(409, "no_valid_combination") from None
    q.payload = q.payload | {
        "constraint": c,
        "wheel": face,
        "spin": spin | {"spent": [*spin["spent"], f"{c['type']}:{c['value']}"]},
    }


def _round(db: Session, challenge_id: uuid.UUID) -> Question:
    q = _locked(db, challenge_id)
    if q.mode != MODE:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    return q


def _open(db: Session, challenge_id: uuid.UUID) -> Question:
    q = _round(db, challenge_id)
    if rounds.is_over(q):
        db.rollback()
        raise HTTPException(409, "round already over")
    return q


@router.post("/spin/start", response_model=SpinState, status_code=201)
def spin_start(body: SpinIn, db: Db, user: User) -> SpinState:
    if body.session_id:
        sess = _playable(db, body.session_id, user, MODE)
    else:
        sess = _new_session(
            db,
            {"mode": MODE, "difficulty": "medium", "round_type": "single",
             "time_limit_seconds": 60},
            user,
        )  # fmt: skip
    payload = {
        "public": {"prompt": "Dream Team spin draft", "difficulty": body.difficulty or "medium"},
        "picks": {},
        "spin": {"pack": body.pack, "spent": [], "history": [], "respins": dt.RESPINS},
        "round": {"max_attempts": None, "ends_on_correct": False},
    }
    q = rounds.new_question(db, sess, MODE, payload)
    _advance(db, q)
    out = SpinState.model_validate(_state(q))
    db.commit()
    return out


@router.post("/spin/respin", response_model=SpinState)
def respin(body: s.RevealIn, db: Db) -> SpinState:
    q = _open(db, body.challenge_id)
    spin = q.payload["spin"]
    if not spin["respins"] or len(q.payload["picks"]) == len(dt.SLOTS):
        db.rollback()
        raise HTTPException(409, "no re-spins left")
    q.payload = q.payload | {"spin": spin | {"respins": spin["respins"] - 1}}
    _advance(db, q)
    out = SpinState.model_validate(_state(q))
    db.commit()
    return out


@router.get("/search", response_model=list[s.PlayerHit])
def search(
    db: Db,
    challenge_id: uuid.UUID,
    slot: SlotName,
    q: Annotated[s.Clean, Query(min_length=3)],
) -> list[dict[str, Any]]:
    """Eligible players only, in name order, so the list says nothing about their value."""
    row = db.get(Question, challenge_id)
    if row is None or row.mode != MODE:
        raise HTTPException(404, "unknown challenge")
    n = names.normalize(q)
    if not n:
        return []
    hits = sorted(
        (
            p
            for p in dt.pool(db, row.payload["constraint"]).values()
            if p.position in dt.SLOTS[slot] and f" {n}" in f" {p.norm}"
        ),
        key=lambda p: (p.name, p.player_id),
    )[:8]
    found = players_by_id(db, [p.player_id for p in hits])
    return [
        {"player_id": str(p.player_id), "name": p.name, "position": p.position,
         "first_season": found[p.player_id].first_season,
         "last_season": found[p.player_id].last_season}
        for p in hits
    ]  # fmt: skip


def players_by_id(db: Session, ids: list[int]) -> dict[int, Player]:
    return {p.player_id: p for p in db.scalars(select(Player).where(Player.player_id.in_(ids)))}


def _judge(db: Session, q: Question, body: PickIn) -> tuple[wheel.Man | None, str | None]:
    ids = names.resolve(db, body.answer, body.player_id)
    if not ids:
        return None, "No player goes by that name."
    c = q.payload["constraint"]
    eligible = dt.pool(db, c)
    fits = [eligible[int(i)] for i in ids if int(i) in eligible]
    if not fits:
        return None, f"That player does not fit. {c['label']}."
    fits = [p for p in fits if p.position in dt.SLOTS[body.slot]]
    if not fits:
        return None, f"{body.slot} needs one of: {', '.join(dt.SLOTS[body.slot])}."
    used = {int(v["player_id"]) for v in q.payload["picks"].values()}
    free = [p for p in fits if p.player_id not in used]
    if not free:
        return None, "That player is already in your lineup."
    return max(free, key=lambda p: (p.value, p.player_id)), None


@router.post("/spin/pick", response_model=SpinPickOut)
def spin_pick(body: PickIn, db: Db) -> SpinPickOut:
    if not (body.answer and body.answer.strip()) and not body.player_id:
        raise HTTPException(422, "answer or player_id is required")
    q = _open(db, body.challenge_id)
    if body.slot in q.payload["picks"]:
        db.rollback()
        raise HTTPException(409, "that slot is already filled")
    c = q.payload["constraint"]
    p, reason = _judge(db, q, body)
    value = share = None
    if p:
        groups = dt.SLOTS[body.slot]
        top = max(x.value for x in dt.pool(db, c).values() if x.position in groups)
        value, share = round(p.value, 1), round(100 * p.value / top)
        spin = q.payload["spin"]
        ref = {"player_id": str(p.player_id), "name": p.name, "position": p.position}
        picks = q.payload["picks"] | {body.slot: ref}
        history = [*spin["history"], {"slot": body.slot, "constraint": c}]
        q.payload = q.payload | {"picks": picks, "spin": spin | {"history": history}}
        if len(picks) < len(dt.SLOTS):
            _advance(db, q)
    out = SpinPickOut.model_validate(
        _state(q) | {"ok": p is not None, "reason": reason, "value": value, "share": share}
    )
    db.commit()
    return out


def _score(db: Session, q: Question) -> dict[str, Any]:
    """Against the best lineup from the constraints actually played; unfilled picks score 0."""
    history = q.payload["spin"]["history"]
    played = [h["constraint"] for h in history]
    if len(played) < len(dt.SLOTS):
        played.append(q.payload["constraint"])
    pools = [dt.pool(db, c) for c in played]
    ideal = dict(dt.best(pools))
    by_slot = {h["slot"]: pools[i] for i, h in enumerate(history)}
    lineup, mine = [], 0.0
    for slot in dt.SLOTS:
        pick = q.payload["picks"].get(slot)
        p = by_slot[slot][int(pick["player_id"])] if pick else None
        mine += p.value if p else 0
        lineup.append(
            {"slot": slot, "name": p.name if p else None, "value": round(p.value, 1) if p else 0}
        )
    total = sum(c.value for c in ideal.values())
    percent = min(100.0, round(100 * mine / total, 1)) if total else 0.0
    return {
        "percent": percent,
        "grade": dt.grade(percent),
        "points": round(percent),
        "lineup": lineup,
        "optimal": [
            {"slot": slot, "name": ideal[slot].name, "value": round(ideal[slot].value, 1)}
            for slot in dt.SLOTS
            if slot in ideal
        ],
    }


@router.post("/finish", response_model=Result)
def finish(body: s.RevealIn, db: Db) -> Result:
    """Ends the round, once; later calls return the same result.

    No session score: the best lineup is shown here and the same pack can be played again.
    """
    q = _round(db, body.challenge_id)
    if "result" not in q.payload:
        result = _score(db, q)
        # one answer row per pick, so history lists the lineup
        db.execute(delete(UserAnswer).where(UserAnswer.question_id == q.id))
        for slot, ref in q.payload["picks"].items():
            db.add(
                UserAnswer(
                    question_id=q.id,
                    submitted=f"{slot}: {ref['name']}",
                    player_id=ref["player_id"],
                    result="correct",
                    points=0,
                    created_at=clock.now(),
                )
            )
        q.revealed_at = q.revealed_at or clock.now()
        q.payload = q.payload | {"result": result}
    out = Result.model_validate(q.payload["result"])
    db.commit()
    return out
