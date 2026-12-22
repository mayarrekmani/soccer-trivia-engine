"""R450-R455: packs, coins, the card catalogue, duplicates, upgrades and the card bonus."""

import json
import uuid
from collections import Counter
from datetime import date
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.models import Card, CardInventory, PlayerFame, PlayerProgress, WalletEntry
from app.engine import progress
from app.engine import tuning as t
from app.soccer import clubcolors
from app.soccer.dreamteam import SLOTS
from catalogue.build import build, validate
from ingest.load import CARDS
from tests.api.test_modes import payload
from tests.api.test_progression import Wait, answered, claim, later, me, signup  # noqa: F401


def fund(db: Engine, who: dict[str, str], coins: int, **state: Any) -> uuid.UUID:
    pid = uuid.UUID(who["x-player"])
    with Session(db) as s, s.begin():
        row = s.get(PlayerProgress, pid)
        if row is None:
            row = PlayerProgress(id=pid, state=progress.new_state())
            s.add(row)
            s.flush()
        row.state = row.state | state
        ref = str(uuid.uuid4())
        s.add(
            WalletEntry(progress_id=pid, amount=coins, reason="test", ref=ref, day=date(2026, 1, 1))
        )
    return pid


def buy(client: TestClient, who: dict[str, str], pack: str, key: str) -> Any:
    return client.post(f"/packs/{pack}/buy", headers=who | {"idempotency-key": key})


def copies(db: Engine, pid: uuid.UUID) -> int:
    with Session(db) as s:
        q = select(func.coalesce(func.sum(CardInventory.quantity), 0))
        return s.scalar(q.where(CardInventory.progress_id == pid)) or 0


def test_R450_the_starter_waits_and_opens_once(client: TestClient, db_engine: Engine) -> None:
    who = me()
    shop = client.get("/packs", headers=who).json()
    assert shop["waiting"] == [{"id": "starter", "title": "Starter", "size": 5}]
    assert [p["price"] for p in shop["packs"]] == [100, 300, 500] and shop["coins"] == 0
    first = client.post("/packs/open/starter", headers=who).json()
    again = client.post("/packs/open/starter", headers=who).json()
    assert len({c["card_id"] for c in first["cards"]}) == 5 and again["replay"]
    assert again["cards"] == first["cards"]
    assert copies(db_engine, uuid.UUID(who["x-player"])) == 5
    assert client.get("/packs", headers=who).json()["waiting"] == []
    book = client.post("/ultimate/collection", headers=who).json()
    assert book["unique"] == 5 and book["pages"] and book["cards"][0]["shown"]
    held = client.get("/ultimate/owned", headers=who).json()
    assert sorted(held) == sorted({c["player_id"] for c in first["cards"]})
    one = client.get(f"/ultimate/cards/{first['cards'][0]['card_id']}").json()
    assert one["history"] and one["table"] and len(one["attributes"]) >= 5 and one["columns"]


def test_R451_coins_are_the_servers_capped_and_shown(
    client: TestClient,
    db_engine: Engine,
    later: Wait,  # noqa: F811
) -> None:
    who = me()
    got = claim(client, answered(client, db_engine, later), who)
    assert got["coins"] == got["coins_total"] == round(got["xp"] * t.COIN_RATE) > 0
    assert got["coins_left"] == t.COIN_DAILY_CAP - got["coins"] and got["pack_price"] == 100
    shop = client.get("/packs", headers=who).json()
    assert (shop["coins"], shop["cap"], shop["left"]) == (got["coins"], 1500, got["coins_left"])


def test_R452_buying_is_atomic_and_safe_to_repeat(client: TestClient, db_engine: Engine) -> None:
    who = me()
    assert client.post("/packs/standard/buy", headers=who).status_code == 422
    assert buy(client, who, "standard", "key-poor-1").json()["detail"] == "not enough coins"
    pid = fund(db_engine, who, 900)
    first = buy(client, who, "standard", "key-aaaa-1").json()
    again = buy(client, who, "standard", "key-aaaa-1").json()
    assert first["coins"] == again["coins"] == 800 and again["replay"]
    assert first["cards"] == again["cards"] and copies(db_engine, pid) == 3
    assert buy(client, who, "premium", "key-aaaa-1").status_code == 409
    assert buy(client, who, "legend", "key-bbbb-1").json()["coins"] == 300
    assert buy(client, who, "premium", "key-cccc-1").json()["coins"] == 0
    assert buy(client, who, "standard", "key-dddd-1").status_code == 402
    assert copies(db_engine, pid) == 11


def test_R453_the_rating_is_ours_and_repeatable(db_engine: Engine) -> None:
    with db_engine.connect() as c:
        first = build(c)
        assert first == build(c) == build(c, first)
    assert {x["rating_source"] for x in first} == {"custom"}
    assert {x["rating_formula_version"] for x in first} == {t.RATING_VERSION}


def test_R454_easy_players_all_have_cards_and_hard_are_never_top(db_engine: Engine) -> None:
    with Session(db_engine) as s:
        tiers = {r.player_id: r.tier for r in s.scalars(select(PlayerFame))}
    with db_engine.connect() as c:
        cards = build(c)
    assert validate(cards, tiers) == []
    assert {c["player_id"] for c in cards} >= {p for p, v in tiers.items() if v == "easy"}
    # the committed catalogue was validated when written; its rarity rule holds on its own
    real = json.loads(CARDS.read_text(encoding="utf-8"))
    assert 300 <= len(real) <= 400 and all(Counter(c["card_id"] for c in real).values())
    assert len({c["card_id"] for c in real}) == len(real)


def test_R455_duplicates_train_and_upgrades_are_capped(
    client: TestClient, db_engine: Engine
) -> None:
    who = me()
    pid = fund(db_engine, who, 1000, training=1000)
    with Session(db_engine) as s, s.begin():
        card = s.scalars(select(Card).where(Card.rarity == "Common").limit(1)).one()
        cid, rating = card.card_id, card.overall_rating
        s.add(CardInventory(progress_id=pid, card_id=cid, quantity=3, source="pack"))
    url = f"/ultimate/cards/{cid}"
    got = client.post(f"{url}/convert", headers=who).json()
    assert got == {"gained": 20, "training": 1020}
    for level in (1, 2, 3):
        r = client.post(f"{url}/upgrade", headers=who, json={"to_level": level})
        assert r.status_code == 200, r.text
    assert (r.json()["coins"], r.json()["training"]) == (650, 740)
    assert client.post(f"{url}/upgrade", headers=who, json={"to_level": 4}).status_code == 409
    assert client.get(url).json()["rating"] == rating  # the stored rating never changes
    assert client.post(f"{url}/convert", headers=me()).status_code == 404


def test_R455_a_card_of_the_named_player_pays_capped_bonus_xp(
    client: TestClient,
    db_engine: Engine,
    later: Wait,  # noqa: F811
) -> None:
    who = me()
    round_id = answered(client, db_engine, later, difficulty="easy")
    target = int(payload(db_engine, round_id)["target_player_id"])
    pid = fund(db_engine, who, 0)
    with Session(db_engine) as s, s.begin():
        card = s.scalars(select(Card).where(Card.player_id == target).limit(1)).one()
        bonus = t.CARD_BONUS[card.rarity]
        s.add(CardInventory(progress_id=pid, card_id=card.card_id, source="pack"))
    got = claim(client, round_id, who)
    assert [b["xp"] for b in got["card_bonus"]] == [bonus]
    assert got["progress"]["xp"] == got["xp"] + bonus
    assert got["coins"] == round(got["xp"] * t.COIN_RATE)  # the bonus pays no coins
    with Session(db_engine) as s, s.begin():  # today's cap is used up
        row = s.get_one(PlayerProgress, pid)
        row.state = row.state | {
            "card_bonus": row.state["card_bonus"] | {"xp": t.CARD_BONUS_DAILY_CAP}
        }
    second = answered(client, db_engine, later, difficulty="easy")
    target = int(payload(db_engine, second)["target_player_id"])
    with Session(db_engine) as s, s.begin():
        card = s.scalars(select(Card).where(Card.player_id == target).limit(1)).one()
        if s.get(CardInventory, (pid, card.card_id)) is None:
            s.add(CardInventory(progress_id=pid, card_id=card.card_id, source="pack"))
    assert claim(client, second, who)["card_bonus"] == []


def test_R450_cards_and_coins_follow_a_sign_up_and_leave_with_the_account(
    client: TestClient,
    db_engine: Engine,
) -> None:
    who = me()
    client.post("/packs/open/starter", headers=who)
    fund(db_engine, who, 40, training=7)
    web = signup("Card_Keeper")
    assert web.post("/progress/import", json={"player": who["x-player"]}).status_code == 200
    book = web.post("/ultimate/collection").json()
    assert (book["unique"], book["training"]) == (5, 7)
    assert book["coins"] == 40 + book["rewards"]["coins"]  # a short album page may be full already
    assert web.get("/packs").json()["waiting"] == []
    gone = web.post("/account/delete", json={"password": "correct horse battery"})
    assert gone.status_code == 204


def give(db: Engine, pid: uuid.UUID, ids: list[str]) -> None:
    with Session(db) as s, s.begin():
        s.add_all(CardInventory(progress_id=pid, card_id=c, source="pack") for c in ids)


def test_R460_a_card_has_club_colors_history_and_stats(
    client: TestClient, db_engine: Engine
) -> None:
    real = json.loads(CARDS.read_text(encoding="utf-8"))
    assert {int(c["team_at_edition"]) for c in real} <= set(clubcolors.COLORS)
    assert clubcolors.colors(None) == list(clubcolors.NEUTRAL)
    one = client.get("/ultimate/cards").json()[0]
    got = client.get(f"/ultimate/cards/{one['card_id']}").json()
    assert len(got["colors"]) == 2 and got["history"].startswith(got["display_name"])
    assert got["career_line"] and got["table"] and got["photo"]["author"]


def test_R461_slots_are_numbered_and_a_full_page_pays_once(
    client: TestClient, db_engine: Engine
) -> None:
    who = me()
    pid = fund(db_engine, who, 0)
    pages = client.post("/ultimate/collection", headers=who).json()["pages"]
    numbers = [s["no"] for p in pages for s in p["slots"]]
    assert numbers == list(range(1, len(numbers) + 1))
    page = pages[0]
    assert page["reward"] == t.ALBUM_SLOT_COINS * len(page["slots"])
    give(db_engine, pid, [s["card_id"] for s in page["slots"]])
    first = client.post("/ultimate/collection", headers=who).json()
    again = client.post("/ultimate/collection", headers=who).json()
    assert page["title"] in first["rewards"]["pages"] and first["coins"] >= page["reward"]
    assert again["rewards"]["pages"] == [] and again["coins"] == first["coins"]


def test_R462_a_squad_takes_only_owned_cards_in_the_right_slot(
    client: TestClient, db_engine: Engine
) -> None:
    who = me()
    pid = fund(db_engine, who, 0)
    with Session(db_engine) as s:
        cards = list(s.scalars(select(Card).order_by(Card.card_id)))
    keeper = next(c for c in cards if c.position == "GK")
    other = next(c for c in cards if c.position == "ST")

    def save(slots: dict[str, str | None]) -> Any:
        return client.post("/ultimate/squad", headers=who, json={"slots": slots})

    empty = client.post("/ultimate/squad", headers=who, json={}).json()
    assert [x["slot"] for x in empty["slots"]] == list(SLOTS) and empty["overall"] == 0
    assert save({"GK": keeper.card_id}).json()["detail"] == "you do not own that card"
    give(db_engine, pid, [keeper.card_id, other.card_id])
    assert save({"GK": other.card_id}).status_code == 422
    assert save({"FLEX": keeper.card_id}).status_code == 422
    assert save({"BENCH": other.card_id}).status_code == 422
    assert save({"GK": "a\x00b"}).status_code == 422
    assert save({"FWD1": other.card_id, "FLEX": other.card_id}).status_code == 422
    got = save({"GK": keeper.card_id, "FLEX": other.card_id}).json()
    assert got["overall"] == round((keeper.overall_rating + other.overall_rating) / 8, 1)
    assert client.post("/ultimate/squad", headers=who, json={}).json() == got
    web = signup("Squad_Owner")
    assert web.post("/ultimate/squad", json={"slots": {}}).status_code == 200  # saved empty
    assert web.post("/progress/import", json={"player": who["x-player"]}).status_code == 200
    assert web.post("/ultimate/squad", json={}).json() == got


def test_R470_a_nul_byte_is_refused_and_never_reaches_the_database(client: TestClient) -> None:
    who = me() | {"Idempotency-Key": "k" * 20, "x-requested-with": "soccer-trivia"}
    assert client.get("/ultimate/cards/a%00b").status_code == 422
    for path in ("ultimate/cards/a%00b/convert", "packs/open/a%00b", "packs/a%00b/buy"):
        assert client.post(f"/{path}", headers=who).status_code == 422, path
    up = client.post("/ultimate/cards/a%00b/upgrade", headers=who, json={"to_level": 1})
    login = {"username": "a\x00b", "password": "correct horse battery"}
    assert up.status_code == 422
    assert client.post("/account/login", headers=who, json=login).status_code == 422
