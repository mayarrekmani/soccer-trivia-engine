"""The photo of a round, behind a path that says nothing about who is in it."""

import uuid

from fastapi import APIRouter, HTTPException, Response

from app.api.deps import Db
from app.config import settings
from app.db.models import PlayerPhoto, Question
from app.engine import rounds
from app.soccer import photo

router = APIRouter()


def _shows_photo(q: Question) -> bool:
    if q.mode == "player_identification":
        return True
    if q.mode != "career_detective":
        return False
    # a clue that costs points: not before it is released, or the round is over
    released = any(c["kind"] == "photo" for c in q.payload["public"]["clues"])
    return released or rounds.is_over(q)


@router.get("/photo/{question_id}", response_class=Response)
def get_photo(question_id: uuid.UUID, db: Db) -> Response:
    q = db.get(Question, question_id)
    row = db.get(PlayerPhoto, q.payload["target_player_id"]) if q and _shows_photo(q) else None
    url = row.url if row else None
    db.close()  # no database connection is held while Wikimedia answers
    got = photo.fetch(url, settings.wikimedia_contact) if url else None
    if got is None:
        raise HTTPException(404, "no photo")
    return Response(
        got[0],
        media_type=got[1],
        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"},
    )
