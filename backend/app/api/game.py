import random
import uuid
from typing import Any, get_args

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.accounts import service as accounts
from app.api import schemas as s
from app.api.deps import Db, User
from app.db.models import Account, GameSession, Player, Question
from app.engine import clock, rounds
from app.engine import tuning as t
from app.engine.scoring import BASE, MULTIPLIER, endless_multiplier
from app.soccer import detective, grid, identify, milestones, names, players

router = APIRouter(prefix="/game")

MESSAGES = {
    "correct": "Correct.",
    "incorrect": "Not the answer.",
    "unknown_player": "No player goes by that name.",
    "expired": "Time is up.",
}
NO_PHOTOS = "No licensed player photos are loaded yet."
ANSWERABLE = {
    "player_identification", "career_detective", "connections", "grid_cell", "milestone",
}  # fmt: skip


def _resolve(base: dict[str, Any], over: s.SettingsIn) -> dict[str, Any]:
    """Defaults, then stored settings, then request overrides."""
    st: dict[str, Any] = (
        {"difficulty": "medium", "round_type": "single", "time_limit_seconds": 60}
        | base
        | over.model_dump(exclude_none=True, include=set(s.SettingsIn.model_fields))
    )
    if "mode" not in st:
        raise HTTPException(422, "mode is required")
    if st["mode"] == "player_identification" and st["round_type"] != "timed":
        st["round_type"] = "single"
    return st


def _challenge(db: Session, q: Question) -> s.Challenge:
    return s.Challenge.model_validate(
        q.payload["public"]
        | {
            "challenge_id": q.id,
            "session_id": q.session_id,
            "created_at": q.created_at,
            "starts_at": q.started_at,
            "ends_at": q.ends_at,
            "server_now": clock.now(),
            "attempts_left": rounds.attempts_left(db, q),
            "clue_total": len(q.payload["clues"]) if "clues" in q.payload else None,
        }
    )


def _stats(db: Session, session_id: uuid.UUID) -> s.StatsOut:
    st = rounds.stats_of(db, session_id)
    return s.StatsOut(
        score=st.score, streak=st.streak, best_streak=st.best_streak, correct=st.correct,
        attempts=st.attempts,
    )  # fmt: skip


def _session(db: Session, session_id: uuid.UUID, mode: str | None = None) -> GameSession:
    """404 makes the browser start a fresh session."""
    sess = db.get(GameSession, session_id)
    if sess is None:
        raise HTTPException(404, "unknown session")
    if mode and sess.mode != mode:
        raise HTTPException(422, "this session belongs to another mode")
    return sess


def _playable(
    db: Session, session_id: uuid.UUID, user: Account | None, mode: str | None = None
) -> GameSession:
    """A session this request may add rounds to; 404 makes the browser start a fresh one."""
    sess = _session(db, session_id, mode)
    if not accounts.may_play(db, sess.id, user):
        raise HTTPException(404, "unknown session")
    return sess


def _new_session(db: Session, st: dict[str, Any], user: Account | None) -> GameSession:
    sess = rounds.create_session(db, st["mode"], st)
    accounts.own(db, sess.id, user)
    return sess


def _generate(db: Session, sess: GameSession, over: s.SettingsIn) -> s.Challenge:
    st = _resolve(sess.settings, over)
    sess.settings = st
    want = st["difficulty"]
    levels = random.sample(list(MULTIPLIER), 3) if want == "random" else [want]
    for level in levels:  # random settles on the first level that works
        seconds = None
        if st["round_type"] == "timed":
            seconds = st["time_limit_seconds"]
            if level == "easy":
                seconds = max(seconds, t.EASY_MIN_SECONDS)
        try:
            q = identify.start(db, sess, level, seconds)
            break
        except players.NoValidCombination as e:
            if level == levels[-1]:
                db.rollback()
                if str(e) == "photo":
                    raise HTTPException(503, NO_PHOTOS) from None
                raise HTTPException(409, "no_valid_combination") from None
    # the chosen round type is echoed, also when it is not timed
    q.payload = q.payload | {"public": q.payload["public"] | {"round_type": st["round_type"]}}
    out = _challenge(db, q)
    db.commit()
    return out


@router.post("/session", response_model=s.SessionOut, status_code=201)
def create_session(body: s.SettingsIn, db: Db, user: User) -> s.SessionOut:
    sess = _new_session(db, _resolve({}, body), user)
    db.commit()
    return s.SessionOut(
        session_id=sess.id, settings=s.SettingsOut(**sess.settings), stats=_stats(db, sess.id)
    )


@router.get("/session/{session_id}", response_model=s.SessionDetail)
def get_session_detail(session_id: uuid.UUID, db: Db) -> s.SessionDetail:
    sess = _session(db, session_id)
    return s.SessionDetail.model_validate(
        {
            "session_id": sess.id,
            "settings": sess.settings,
            "stats": _stats(db, sess.id),
            "history": rounds.history(db, sess.id, lambda ids: players.names(db, ids)),
        }
    )


@router.post("/generate", response_model=s.Challenge, status_code=201)
def generate(body: s.GenerateIn, db: Db, user: User) -> s.Challenge:
    if body.session_id:
        sess = _playable(db, body.session_id, user, body.mode or get_args(s.Mode)[0])
        return _generate(db, sess, body)
    return _generate(db, _new_session(db, _resolve({}, body), user), s.SettingsIn())


@router.post("/next", response_model=s.Challenge, status_code=201)
def next_challenge(body: s.NextIn, db: Db, user: User) -> s.Challenge:
    sess = _playable(db, body.session_id, user, get_args(s.Mode)[0])
    return _generate(db, sess, s.SettingsIn())


def _locked(db: Session, challenge_id: uuid.UUID) -> Question:
    q = rounds.lock_question(db, challenge_id)
    if q is None:
        db.rollback()
        raise HTTPException(404, "unknown challenge")
    return q


def _answerable(db: Session, challenge_id: uuid.UUID) -> Question:
    """A locked round that takes single answers; grid and Dream Team have their own endpoints."""
    q = _locked(db, challenge_id)
    if q.mode not in ANSWERABLE:
        db.rollback()
        raise HTTPException(422, "this round belongs to another mode")
    return q


def _reveal(db: Session, q: Question) -> s.Reveal:
    """Computed once when the round ends and stored, so a data refresh never changes it."""
    if "reveal" not in q.payload:
        if q.mode == "connections":
            built = s.Reveal(connection=q.payload["connection"])
        elif q.mode == "milestone":
            built = s.Reveal(examples=milestones.examples(db, q.payload["rule"]))
        elif q.mode == "grid_cell":
            r, c = q.payload["square"]
            found = grid.examples(db, q.payload["grid"], [(r, c)], 5)
            built = s.Reveal(examples=found[f"{r},{c}"])
        else:
            found = players.detail(db, q.payload["target_player_id"])
            built = s.Reveal.model_validate({"player": found})
        q.payload = q.payload | {"reveal": built.model_dump(mode="json")}
    return s.Reveal.model_validate(q.payload["reveal"])


def _evaluate(db: Session, q: Question, body: s.ValidateIn) -> rounds.Outcome:
    if q.mode == "connections":  # the answer is one of the offered links, not a player
        return rounds.Outcome("correct" if body.answer == q.payload["connection"] else "incorrect")
    ids = names.resolve(db, body.answer, body.player_id)
    if not ids:
        return rounds.Outcome("unknown_player")
    if q.mode == "milestone":
        reached = milestones.eligible(db, q.payload["rule"])
        fits = [i for i in ids if int(i) in reached]
    elif q.mode == "grid_cell":
        want = grid.keys_of(q.payload["grid"], *q.payload["square"])
        member = grid.memberships(db, [int(i) for i in ids])
        fits = [i for i in ids if want <= member.get(int(i), set())]
    else:
        fits = [i for i in ids if i == str(q.payload["target_player_id"])]
    if fits:
        return rounds.Outcome("correct", fits[0])
    return rounds.Outcome("incorrect", ids[0])


@router.post("/validate", response_model=s.ValidateOut)
def validate(body: s.ValidateIn, db: Db) -> s.ValidateOut:
    q = _answerable(db, body.challenge_id)
    if q.revealed_at is not None:
        db.rollback()
        raise HTTPException(409, "round already over")
    if rounds.expired(q):
        rounds.end_round(db, q)
        result, points, out = "expired", 0, rounds.Outcome("expired")
    else:
        worth = None
        if q.mode == "career_detective":
            worth = detective.points(
                MULTIPLIER[q.payload["public"]["difficulty"]],
                len(q.payload["public"]["clues"]),
                rounds.incorrect_count(db, q),
            )
        if db.get_one(GameSession, q.session_id).mode == "endless":
            base = worth or BASE * MULTIPLIER[q.payload["public"]["difficulty"]]
            streak = rounds.stats_of(db, q.session_id).streak
            worth = round(base * endless_multiplier(streak))
        result, points, out = rounds.submit(
            db, q, body.answer or body.player_id or "", lambda: _evaluate(db, q, body), worth
        )
    over = rounds.is_over(q)
    named = db.get(Player, int(out.player_id)) if out.player_id else None
    resp = s.ValidateOut(
        result=result,  # type: ignore[arg-type]
        message=MESSAGES[result],
        points=points,
        stats=_stats(db, q.session_id),
        attempts_left=rounds.attempts_left(db, q),
        round_over=over,
        player=s.PlayerRef(
            player_id=str(named.player_id), name=named.display_name, position=named.position
        )
        if named
        else None,
        reveal=_reveal(db, q) if over else None,
    )
    db.commit()
    return resp


@router.post("/reveal", response_model=s.Reveal)
def reveal(body: s.RevealIn, db: Db) -> s.Reveal:
    q = _answerable(db, body.challenge_id)
    rounds.end_round(db, q)
    out = _reveal(db, q)
    db.commit()
    return out
