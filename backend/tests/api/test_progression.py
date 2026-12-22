"""XP, quests, accounts, boards and the mascot."""

import uuid
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.models import Club
from app.engine import avatar, clock, progress, quests
from app.main import app
from app.soccer import dreamteam as dt
from tests.api.test_modes import payload, post

PASSWORD = "correct horse battery"
Wait = Callable[[], None]


@pytest.fixture
def later(monkeypatch: pytest.MonkeyPatch) -> Wait:
    """Lets time pass, as it does while a person reads a question."""
    offset, real = [timedelta()], clock.now
    monkeypatch.setattr(clock, "now", lambda: real() + offset[0])

    def wait() -> None:
        offset[0] += timedelta(seconds=5)

    return wait


def me() -> dict[str, str]:
    return {"x-player": str(uuid.uuid4())}


def signup(name: str) -> TestClient:
    web = TestClient(app, base_url="https://testserver")
    r = web.post(
        "/account/signup",
        json={"username": name, "password": PASSWORD},
        headers={"x-requested-with": "soccer-trivia"},
    )
    assert r.status_code == 201, r.text
    web.headers["x-csrf-token"] = r.json()["csrf"]
    return web


def claim(web: TestClient, cid: str, who: dict[str, str] | None = None) -> Any:
    r = web.post("/progress/claim", json={"challenge_id": cid}, headers=who or {})
    assert r.status_code == 200, r.text
    return r.json()


def answered(web: TestClient, db: Engine, wait: Wait | None = None, **body: Any) -> str:
    ch = post(web, "/game/generate", mode="player_identification", **body)
    cid: str = ch["challenge_id"]
    if wait:
        wait()
    target = payload(db, cid)["target_player_id"]
    post(web, "/game/validate", challenge_id=cid, player_id=str(target))
    return cid


def test_R440_xp_is_the_servers_and_paid_once(
    client: TestClient, db_engine: Engine, later: Wait
) -> None:
    who = me()
    cid = answered(client, db_engine, later)
    first = claim(client, cid, who)
    assert first["xp"] == 150 and first["level_up"] and "Off the mark" in first["achievements"]
    assert len(first["progress"]["quests"]) == 4
    assert claim(client, cid, who)["xp"] == 0 and claim(client, cid, me())["xp"] == 0
    got = client.get("/progress", headers=who).json()
    assert got["xp"] == first["progress"]["xp"] and got["streak"] == 1
    assert claim(client, answered(client, db_engine), who)["xp"] == 0  # bot speed
    case = client.get("/quests/trophies", headers=who).json()
    assert len(case) >= 40
    assert all(a["title"] == "Hidden" for a in case if a["group"] == "secrets" and not a["earned"])


def test_R440_giving_up_pays_nothing(client: TestClient, db_engine: Engine, later: Wait) -> None:
    who = me()
    ch = post(client, "/detective/start")
    later()
    post(client, "/game/validate", challenge_id=ch["challenge_id"], answer="Tavi Falconet")
    post(client, "/game/reveal", challenge_id=ch["challenge_id"])
    assert claim(client, ch["challenge_id"], who)["xp"] == 0
    grid = post(client, "/grid/start", difficulty="easy")
    later()
    post(client, "/grid/finish", challenge_id=grid["challenge_id"])
    assert claim(client, grid["challenge_id"], who)["xp"] == 0


@pytest.mark.parametrize(
    "path", ["/milestones/start", "/connections/start", "/detective/start", "/daily/start"]
)
def test_R440_every_mode_can_be_claimed(client: TestClient, later: Wait, path: str) -> None:
    who = me()  # a daily round pays only the browser that started it
    ch = client.post(path, json={"index": 2}, headers=who).json()
    later()
    post(client, "/game/reveal", challenge_id=ch["challenge_id"])
    assert claim(client, ch["challenge_id"], who)["xp"] == 0


def test_R440_dream_team_and_endless_pay_and_fill_the_hall(
    client: TestClient, db_engine: Engine, later: Wait
) -> None:
    who = me()
    run = post(client, "/endless/next")
    cid = run["challenge"]["challenge_id"]
    later()
    target = payload(db_engine, cid)["target_player_id"]
    post(client, "/game/validate", challenge_id=cid, player_id=str(target))
    assert claim(client, cid, who)["xp"] > 0

    state = post(client, "/dreamteam/spin/start", pack="league")
    cid = state["challenge_id"]
    later()
    for slot in dt.SLOTS:
        for p in dt.pool(Session(db_engine), state["constraint"]).values():
            out = post(
                client,
                "/dreamteam/spin/pick",
                challenge_id=cid,
                slot=slot,
                player_id=str(p.player_id),
            )
            if out["ok"]:
                state = out
                break
    post(client, "/dreamteam/finish", challenge_id=cid)
    assert claim(client, cid, who)["xp"] > 0
    [best] = client.get("/progress/lineups", headers=who).json()
    assert len(best["players"]) == 8 and best["grade"]


def test_R441_favorite_club_and_number(client: TestClient, db_engine: Engine) -> None:
    who = me()

    def save(**change: object) -> Any:
        return client.post("/avatar", json=avatar.DEFAULT | change, headers=who)

    assert client.get("/avatar", headers=who).json()["favorite_team"] is None
    club = client.get("/teams").json()[0]
    assert save(team=club["team_id"]).json()["favorite_team"] == club["name"]
    assert client.get("/avatar", headers=who).json()["avatar"]["team"] == club["team_id"]
    assert save(team="").json()["favorite_team"] is None
    with Session(db_engine) as s:
        other = s.scalar(select(Club.club_id).where(Club.league.is_(None)))
    for bad in ("999999", "NOPE", str(other or 888888)):
        assert save(team=bad).status_code == 422, bad
    for number in ("00", "0", "7", "99"):
        assert save(number=number).json()["avatar"]["number"] == number
    for wrong in ("100", "-1", "07", "000", "", "a", 1.5):
        assert save(number=wrong).status_code == 422, wrong
    assert save(helmet=9).status_code == 422  # still locked


def test_R442_accounts_boards_and_import(
    client: TestClient, db_engine: Engine, later: Wait
) -> None:
    anon = me()
    earned = claim(client, answered(client, db_engine, later), anon)["xp"]
    web = signup("Keeper_One")
    mine = answered(web, db_engine, later, difficulty="hard")
    # an account's session takes rounds only from that account
    session = web.post("/game/generate", json={"mode": "player_identification"}).json()
    other = client.post("/game/next", json={"session_id": session["session_id"]})
    assert other.status_code == 404
    stolen = client.post("/progress/claim", json={"challenge_id": mine}, headers=me())
    assert stolen.status_code == 404
    got = web.post("/progress/import", json={"player": anon["x-player"]})
    assert got.status_code == 200 and got.json()["xp"] == earned and got.json()["imported"]
    assert web.post("/progress/import", json={"player": anon["x-player"]}).status_code == 409
    board = web.get("/boards?mode=player_identification&period=all&difficulty=hard").json()
    assert board["you"]["username"] == "Keeper_One" and board["you"]["score"] > 0
    assert web.get("/account/me").json()["standings"]
    assert web.post("/account/delete", json={"password": PASSWORD}).status_code == 204
    assert web.get("/account/me").status_code == 401


@pytest.mark.parametrize("signed", [False, True])
def test_R442_the_daily_is_played_once(client: TestClient, signed: bool) -> None:
    web, head = (signup("Daily_Fan"), {}) if signed else (client, me())

    def start() -> Any:
        return web.post("/daily/start", json={"index": 2}, headers=head)

    first = start().json()
    assert start().json()["challenge_id"] == first["challenge_id"]  # a new tab, same round
    web.post("/game/reveal", json={"challenge_id": first["challenge_id"]})
    assert start().status_code == 409
    state = web.post("/daily/state", json={}, headers=head).json()
    assert state["rounds"][2] == {"done": True, "solved": False, "gave_up": True}
    assert state["streak"] == (0 if signed else None)


def test_R440_levels_streaks_freezes_and_quests() -> None:
    assert progress.level(0) == (1, 0, 60) and progress.level(10**7) == (50, 0, 0)
    assert progress.title(50) == "Hall of Famer" and progress.multiplier(99) == 2
    day = date(2026, 3, 2)
    days = progress.new_state()["days"]
    for i in range(7):
        days = progress.play_day(days, day + timedelta(days=i))
    assert (days["streak"], days["freezes"]) == (7, 1)
    assert progress.play_day(days, day + timedelta(days=8))["streak"] == 8
    assert len(quests.FLAT) >= 40 and set(avatar.REWARDS) <= set(quests.FLAT)
    assert len(set(quests.pick(day, 1, quests.ALL))) == 3


def test_R440_a_replayed_daily_pays_nothing_to_another_record(client: TestClient) -> None:
    ch = client.post("/daily/start", json={"index": 2}).json()  # no x-player: a throwaway session
    client.post("/game/reveal", json={"challenge_id": ch["challenge_id"]})
    r = client.post("/progress/claim", json={"challenge_id": ch["challenge_id"]}, headers=me())
    assert r.status_code == 404
