import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.api import game as game_api
from app.config import settings
from app.db.models import Player, PlayerFame, PlayerPhoto, Question
from app.engine import clock, rounds
from app.limits import NEW_ROUND_PATHS
from app.soccer import detective, grid, identify, names, photo

LEVELS = ("easy", "medium", "hard")
PNG = b"\x89PNG\r\n\x1a\n"


def post(client: TestClient, path: str, **body: Any) -> Any:
    r = client.post(path, json=body)
    assert r.status_code in (200, 201), r.text
    return r.json()


def payload(db: Engine, challenge_id: str) -> dict[str, Any]:
    with Session(db) as s:
        return s.get_one(Question, uuid.UUID(challenge_id)).payload


def player(db: Engine, pid: int) -> Player:
    with Session(db) as s:
        return s.get_one(Player, pid)


def famous(db: Engine, *tiers: str) -> set[int]:
    with Session(db) as s:
        q = select(PlayerFame.player_id).where(PlayerFame.tier.in_(tiers))
        return set(s.scalars(q))


def identify_round(client: TestClient, **body: Any) -> dict[str, Any]:
    return post(client, "/game/generate", mode="player_identification", **body)


def assert_hidden(body: Any, who: Player, options: list[str] | None = None) -> None:
    """Nothing before the reveal names the player, its ID or a photo URL."""
    text = json.dumps(body)
    for name in options or []:
        text = text.replace(json.dumps(name), "")
    for secret in (who.display_name, str(who.player_id), "wikimedia", "File:", '"reveal": {'):
        assert secret not in text, secret


@pytest.mark.parametrize("level", LEVELS)
def test_R420_R425_photo_round_hides_the_player(
    client: TestClient, db_engine: Engine, level: str
) -> None:
    ch = identify_round(client, difficulty=level)
    pid = payload(db_engine, ch["challenge_id"])["target_player_id"]
    who = player(db_engine, pid)
    assert ch["headshot_url"] == f"/photo/{ch['challenge_id']}"
    assert ch["photo_credit"] == {"author": "Fixture Author", "license": "CC0"}
    text = json.dumps(ch)
    for name in ch["choices"] or []:
        text = text.replace(json.dumps(name), "")
    assert who.display_name not in text and "wikimedia" not in text
    assert "page_url" not in text and f'"{pid}"' not in text
    if level == "easy":
        assert len(ch["choices"]) == 4 and who.display_name in ch["choices"]
    else:
        assert ch["choices"] is None
    history = client.get(f"/game/session/{ch['session_id']}").json()
    assert_hidden(history, who)


def test_R424_levels_limit_who_is_shown(client: TestClient, db_engine: Engine) -> None:
    for level, tiers in (("easy", ["easy"]), ("medium", ["easy", "medium"])):
        pool = famous(db_engine, *tiers)
        for _ in range(8):
            ch = identify_round(client, difficulty=level)
            assert payload(db_engine, ch["challenge_id"])["target_player_id"] in pool
            d = post(client, "/detective/start", difficulty=level)
            assert payload(db_engine, d["challenge_id"])["target_player_id"] in pool


def test_R420_R424_answers_accept_any_player_and_fold_accents(
    client: TestClient, db_engine: Engine
) -> None:
    ch = identify_round(client, difficulty="easy")
    who = player(db_engine, payload(db_engine, ch["challenge_id"])["target_player_id"])
    # a player outside the easy pool is still a real guess, not "unknown"
    wrong = post(client, "/game/validate", challenge_id=ch["challenge_id"], answer="TAVI falconet")
    assert wrong["result"] in ("incorrect", "correct")
    if wrong["result"] == "incorrect":
        assert wrong["reveal"] is None and wrong["player"]["name"] == "Tavi Falconet"
        assert wrong["attempts_left"] == 2
        assert_hidden(wrong, who)
    unknown = post(client, "/game/validate", challenge_id=ch["challenge_id"], answer="Nobody Here")
    assert unknown["result"] == "unknown_player" and unknown["reveal"] is None
    assert_hidden(unknown, who)
    shouted = who.display_name.upper().replace("O", "Ö")
    done = post(client, "/game/validate", challenge_id=ch["challenge_id"], answer=shouted)
    assert done["result"] == "correct" and done["points"] > 0 and done["stats"]["streak"] == 1
    assert done["reveal"]["player"]["name"] == who.display_name
    assert done["reveal"]["player"]["photo"]["page_url"].startswith("https://commons")
    again = client.post(
        "/game/validate", json={"challenge_id": ch["challenge_id"], "answer": shouted}
    )
    assert again.status_code == 409


def test_R420_name_folding() -> None:
    assert names.normalize("Martin Ødegaard") == "martin odegaard"
    assert names.normalize("Łukasz Đorđević Groß") == "lukasz dordevic gross"
    assert names.normalize("N'Golo Kanté") == "ngolo kante"
    assert names.normalize("İlkay Gündoğan") == "ilkay gundogan"


def test_R420_search(client: TestClient, db_engine: Engine) -> None:
    hits = client.get("/players/search", params={"q": "alo fenn"}).json()
    assert hits[0]["name"] == "Alo Fennimore" and hits[0]["player_id"] == "1000"
    assert len(client.get("/players/search", params={"q": "fennimore"}).json()) == 8
    assert client.get("/players/search", params={"q": "zzzz"}).json() == []
    assert client.get("/players/search", params={"q": "a"}).status_code == 422


def test_R425_give_up_reveals_and_pays_no_streak(client: TestClient, db_engine: Engine) -> None:
    ch = identify_round(client)
    target = payload(db_engine, ch["challenge_id"])["target_player_id"]
    won = post(client, "/game/validate", challenge_id=ch["challenge_id"], player_id=str(target))
    assert won["stats"]["streak"] == 1
    ch = post(client, "/game/next", session_id=ch["session_id"])
    out = post(client, "/game/reveal", challenge_id=ch["challenge_id"])
    assert out["player"]["name"]
    stats = client.get(f"/game/session/{ch['session_id']}").json()["stats"]
    assert stats["streak"] == 0 and stats["score"] == won["points"]


def test_R420_timed_round_expires(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    ch = identify_round(client, round_type="timed", time_limit_seconds=15)
    assert ch["ends_at"]
    later = clock.now() + timedelta(minutes=5)
    monkeypatch.setattr(clock, "now", lambda: later)
    out = post(client, "/game/validate", challenge_id=ch["challenge_id"], answer="x y")
    assert out["result"] == "expired" and out["points"] == 0 and out["reveal"]["player"]


def test_R420_without_photos_is_a_clear_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(identify, "_photos", lambda db, difficulty: [])
    r = client.post("/game/generate", json={"mode": "player_identification"})
    assert r.status_code == 503 and r.json()["detail"] == game_api.NO_PHOTOS


def test_R420_a_credit_that_names_the_player_is_not_shown(db_engine: Engine) -> None:
    with Session(db_engine) as s:
        before = {p[0] for p in identify._photos(s, "hard")}
        s.get_one(PlayerPhoto, 1000).author = "Fennimore family archive"
        s.flush()
        assert before - {p[0] for p in identify._photos(s, "hard")} == {1000}
        s.rollback()


class FakeResponse:
    def __init__(self, status: int, kind: str, body: bytes) -> None:
        self.status_code, self.headers, self.body = status, {"content-type": kind}, body

    def iter_bytes(self) -> Iterator[bytes]:
        yield self.body


def fake_wikimedia(monkeypatch: pytest.MonkeyPatch, response: FakeResponse) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []

    @contextmanager
    def stream(method: str, url: str, **kw: Any) -> Iterator[FakeResponse]:
        calls.append({"url": url} | kw)
        yield response

    monkeypatch.setattr(httpx, "stream", stream)
    monkeypatch.setattr(settings, "wikimedia_contact", "test-contact")
    return calls


def test_R420_R425_photo_is_proxied(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    exif = b"\xff\xe1\x00\x08Alo F."
    jpeg = b"\xff\xd8" + exif + b"\xff\xda\x00\x02pixels\xff\xd9"
    calls = fake_wikimedia(monkeypatch, FakeResponse(200, "image/jpeg", jpeg))
    ch = identify_round(client)
    r = client.get(ch["headshot_url"])
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    assert r.content == b"\xff\xd8\xff\xda\x00\x02pixels\xff\xd9"
    assert "content-disposition" not in r.headers
    assert calls[0]["url"].startswith("https://upload.wikimedia.org/")
    assert calls[0]["headers"] == {"User-Agent": "SoccerTriviaData/1.0 (test-contact)"}
    assert calls[0]["follow_redirects"] is False
    assert client.get(f"/photo/{uuid.uuid4()}").status_code == 404


@pytest.mark.parametrize(
    "response",
    [
        FakeResponse(302, "image/jpeg", b""),
        FakeResponse(200, "text/html", b"<p>"),
        FakeResponse(200, "image/svg+xml", b"<svg/>"),
        FakeResponse(200, "image/png", b"x" * (photo.MAX_BYTES + 1)),
    ],
)
def test_R420_photo_refuses_bad_upstream(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, response: FakeResponse
) -> None:
    fake_wikimedia(monkeypatch, response)
    ch = identify_round(client)
    assert client.get(ch["headshot_url"]).status_code == 404


def test_R420_photo_needs_a_contact_and_wikimedia(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = fake_wikimedia(monkeypatch, FakeResponse(200, "image/png", PNG))
    assert photo.fetch("https://upload.wikimedia.org.evil.example/a.png", "c") is None
    monkeypatch.setattr(settings, "wikimedia_contact", "")
    assert client.get(identify_round(client)["headshot_url"]).status_code == 404
    assert calls == []
    assert photo.fetch("https://thumb.wikimedia.org/a/500px-a.png", "c") is not None


def test_R421_R425_detective_clues_and_points(
    client: TestClient, db_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_wikimedia(monkeypatch, FakeResponse(200, "image/png", PNG))
    ch = post(client, "/detective/start", difficulty="hard")
    cid = ch["challenge_id"]
    who = player(db_engine, payload(db_engine, cid)["target_player_id"])
    assert len(ch["clues"]) == 1 and ch["clues"][0]["kind"] == "stats"
    assert_hidden(ch, who)
    assert client.get(f"/photo/{cid}").status_code == 404  # not before its clue
    while True:
        r = client.post("/detective/clue", json={"challenge_id": cid})
        if r.status_code == 409:
            break
        more = r.json()
        assert_hidden(more, who)
    assert len(more["clues"]) == more["total"] == 6
    assert more["clues"][-1]["image"] == f"/photo/{cid}"
    assert client.get(f"/photo/{cid}").status_code == 200
    wrong = post(client, "/game/validate", challenge_id=cid, answer="Nobody Here")
    assert wrong["result"] == "unknown_player" and wrong["attempts_left"] == 5
    done = post(client, "/game/validate", challenge_id=cid, player_id=str(who.player_id))
    assert done["points"] == 50  # 25 left after five extra clues, times 2 on hard
    assert done["reveal"]["player"]["name"] == who.display_name


def test_R421_detective_give_up(client: TestClient) -> None:
    ch = post(client, "/detective/start")
    assert post(client, "/game/reveal", challenge_id=ch["challenge_id"])["player"]["name"]
    again = post(client, "/detective/start", session_id=ch["session_id"])
    assert again["difficulty"] == "medium"


@pytest.mark.parametrize("level", LEVELS)
def test_R422_R424_every_grid_cell_has_an_answer(
    client: TestClient, db_engine: Engine, level: str
) -> None:
    out = post(client, "/grid/start", difficulty=level)
    built = payload(db_engine, out["challenge_id"])["grid"]
    assert all(r["kind"] == "club" for r in out["rows"])
    assert all(c["eligible"] is None and c["examples"] is None for c in out["cells"])
    with Session(db_engine) as s:
        member = grid.memberships(s)
    for r in range(3):
        for c in range(3):
            fits = [p for p, keys in member.items() if grid.keys_of(built, r, c) <= keys]
            assert len(fits) == built["counts"][r][c] >= grid.MIN_CELL
    over = post(client, "/grid/finish", challenge_id=out["challenge_id"])
    assert over["over"] and all(c["eligible"] and c["examples"] for c in over["cells"])


def test_R422_R424_R425_grid_guesses(client: TestClient, db_engine: Engine) -> None:
    out = post(client, "/grid/start", difficulty="easy")
    cid = out["challenge_id"]
    built = payload(db_engine, cid)["grid"]
    with Session(db_engine) as s:
        member = grid.memberships(s)
    # any eligible player counts, famous or not: take the least famous one
    pid = max(p for p, keys in member.items() if grid.keys_of(built, 0, 0) <= keys)
    cell = {"challenge_id": cid, "row": 0, "col": 0}
    nobody = post(client, "/grid/guess", **cell, answer="Nobody Here")
    assert nobody["result"] == "rejected" and nobody["guesses_left"] == 9
    miss = next(p for p, keys in member.items() if not grid.keys_of(built, 0, 0) <= keys)
    bad = post(client, "/grid/guess", **cell, player_id=str(miss))
    assert bad["result"] == "incorrect" and bad["guesses_left"] == 8
    assert all(c["eligible"] is None and c["examples"] is None for c in bad["cells"])
    good = post(client, "/grid/guess", **cell, answer=player(db_engine, pid).display_name)
    assert good["result"] == "correct" and good["cells"][0]["player_id"] == str(pid)
    assert good["stats"]["score"] == good["cells"][0]["points"] > 0
    assert good["cells"][1]["examples"] is None


def test_R422_earlier_clubs_come_from_transfers(db_engine: Engine) -> None:
    from datetime import date

    from app.db.models import Transfer

    with Session(db_engine) as s:
        for day, club in ((date(2009, 7, 1), 9), (date(2015, 7, 1), 11)):
            s.add(Transfer(player_id=1000, transfer_date=day, from_club_id=club, to_club_id=1))
        s.flush()
        keys = grid.memberships(s, [1000])[1000]
        assert "club:9" in keys and "club:11" not in keys
        assert "league:FR1" in keys  # club 9's league
        s.rollback()


@pytest.mark.parametrize("level", LEVELS)
def test_R423_R425_connections(client: TestClient, db_engine: Engine, level: str) -> None:
    ch = post(client, "/connections/start", difficulty=level)
    stored = payload(db_engine, ch["challenge_id"])
    assert len(ch["players"]) == 4 and len(set(ch["options"])) == 4
    assert stored["connection"] in ch["options"]
    assert "connection" not in ch and "reveal" not in ch
    done = post(
        client, "/game/validate", challenge_id=ch["challenge_id"], answer=stored["connection"]
    )
    assert done["result"] == "correct" and done["reveal"]["connection"] == stored["connection"]
    ch = post(client, "/connections/start", session_id=ch["session_id"])
    out = post(client, "/game/reveal", challenge_id=ch["challenge_id"])
    assert out["connection"] in ch["options"]
    assert client.get(f"/game/session/{ch['session_id']}").json()["stats"]["streak"] == 0


def test_R423_wrong_answer_ends_the_round(client: TestClient, db_engine: Engine) -> None:
    ch = post(client, "/connections/start")
    link = payload(db_engine, ch["challenge_id"])["connection"]
    wrong = next(o for o in ch["options"] if o != link)
    done = post(client, "/game/validate", challenge_id=ch["challenge_id"], answer=wrong)
    assert done["result"] == "incorrect" and done["round_over"] and done["points"] == 0


def test_R420_sessions_and_routes(client: TestClient) -> None:
    sess = post(client, "/game/session", mode="player_identification", difficulty="random")
    ch = post(client, "/game/next", session_id=sess["session_id"])
    assert ch["difficulty"] in LEVELS
    detail = client.get(f"/game/session/{sess['session_id']}").json()
    assert detail["history"][0]["status"] == "open" and detail["history"][0]["answers"] == []
    assert client.post("/grid/start", json={"session_id": sess["session_id"]}).status_code == 422
    assert client.post("/game/next", json={"session_id": str(uuid.uuid4())}).status_code == 404
    meta = client.get("/meta").json()
    assert meta["first_season"] == 2012 and meta["last_season"] == 2023
    assert {"code": "GB1", "name": "England"} in meta["leagues"]
    assert NEW_ROUND_PATHS <= set(client.get("/openapi.json").json()["paths"])


def test_R425_reload_keeps_history(db_engine: Engine) -> None:
    with Session(db_engine) as s:  # play tables never block a data reload
        s.execute(delete(PlayerPhoto))
        s.rollback()


def _png(kind: bytes, data: bytes) -> bytes:
    return len(data).to_bytes(4, "big") + kind + data + b"crc!"


def _webp(*chunks: tuple[bytes, bytes]) -> bytes:
    body = b"WEBP" + b"".join(
        k + len(d).to_bytes(4, "little") + d + b"\0" * (len(d) % 2) for k, d in chunks
    )
    return b"RIFF" + len(body).to_bytes(4, "little") + body


def test_R425_png_and_webp_metadata_is_stripped(monkeypatch: pytest.MonkeyPatch) -> None:
    keep = _png(b"IHDR", b"h") + _png(b"IDAT", b"pixels")
    named = b"".join(_png(k, b"Alo F") for k in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"))
    dirty_webp = _webp(
        (b"VP8X", b"\x0c" + b"\0" * 9), (b"VP8 ", b"pix"), (b"EXIF", b"Alo F"), (b"XMP ", b"Alo F")
    )
    cases = [
        ("image/png", PNG + keep + named + _png(b"IEND", b""), PNG + keep + _png(b"IEND", b"")),
        ("image/webp", dirty_webp, _webp((b"VP8X", b"\0" * 10), (b"VP8 ", b"pix"))),
    ]
    url = "https://upload.wikimedia.org/a"
    for kind, dirty, clean in cases:
        fake_wikimedia(monkeypatch, FakeResponse(200, kind, dirty))
        assert photo.fetch(url, "c") == (clean, kind)
    # bytes that are not the declared type could not be stripped
    for kind in ("image/png", "image/webp", "image/jpeg", "image/gif"):
        fake_wikimedia(monkeypatch, FakeResponse(200, kind, b"GIF89a Alo F"))
        assert photo.fetch(url, "c") is None


def test_R425_detective_photo_credit_never_names_the_player(
    db_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(detective, "_pick", lambda *a: 1000)
    with Session(db_engine) as s:
        s.get_one(PlayerPhoto, 1000).author = "Fennimore family archive"
        session = rounds.create_session(s, "career_detective", {})
        q = detective.start(s, session, "hard")
        assert "photo" not in [c["kind"] for c in q.payload["clues"]]
        s.rollback()


def test_R420_name_order_and_junior(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(names, "_cache", None)
    with Session(db_engine) as s:
        for pid, name in (
            (1000, "Heung-min Son"),
            (1001, "Min-jae Kim"),
            (1002, "Vinicius Junior"),
        ):
            s.get_one(Player, pid).display_name = name
        s.flush()
        for typed, pid in (
            ("Son Heung-min", 1000),
            ("Heung-min Son", 1000),
            ("Kim Min-jae", 1001),
            ("Vinicius Jr", 1002),
        ):
            assert names.resolve(s, typed, None) == [str(pid)], typed
            assert names.search(s, typed) == [pid], typed
        assert names.search(s, "Son Heung") == [1000]
        s.rollback()


def test_R422_a_shared_name_accepts_the_player_who_fits(
    client: TestClient, db_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = post(client, "/grid/start")
    assert "2012/13" in out["rules_text"] and "transfers" in out["rules_text"]
    built = payload(db_engine, out["challenge_id"])["grid"]
    with Session(db_engine) as s:
        member = grid.memberships(s)
    pid = next(p for p, keys in member.items() if grid.keys_of(built, 0, 0) <= keys)
    miss = next(p for p, keys in member.items() if not grid.keys_of(built, 0, 0) <= keys)
    monkeypatch.setattr(
        names, "resolve", lambda db, answer, one: [one] if one else [str(miss), str(pid)]
    )
    cell = {"challenge_id": out["challenge_id"], "row": 0, "col": 0}
    assert post(client, "/grid/guess", **cell, player_id=str(miss))["result"] == "incorrect"
    good = post(client, "/grid/guess", **cell, answer="Shared Name")
    assert good["result"] == "correct" and good["cells"][0]["player_id"] == str(pid)
