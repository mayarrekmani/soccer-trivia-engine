import json
import random
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.models import DailyPuzzle, Player, SeasonStats
from app.engine import clock
from app.engine import daily as calendar
from app.soccer import dreamteam as dt
from app.soccer import endless, grid, identify, milestones, wheel
from tests.api.test_modes import assert_hidden, famous, payload, player, post

LEVELS = ("easy", "medium", "hard")


@pytest.mark.parametrize("pack", list(wheel.PACKS))
def test_R430_no_spin_of_any_pack_is_impossible(db_engine: Engine, pack: str) -> None:
    rng = random.Random(pack)
    with Session(db_engine) as s:
        everyone = wheel.roster(s).players
        spent: list[str] = []
        for n in range(500):
            slots = rng.sample(list(dt.SLOTS), rng.randint(1, len(dt.SLOTS)))
            used = set(rng.sample(list(everyone), rng.randrange(0, 40)))
            c, face = dt.spin(s, pack, slots, used, spent, LEVELS[n % 3])
            groups = {g for x in slots for g in dt.SLOTS[x]}
            fits = [p for i, p in dt.pool(s, c).items() if i not in used and p.position in groups]
            assert fits, (c, slots)
            assert face["wedges"][face["landed"]]["full"] == c["label"]
            assert 8 <= len(face["wedges"]) <= 12
            spent = [*spent, f"{c['type']}:{c['value']}"][-8:]


def test_R430_easy_prefers_well_known_players(db_engine: Engine) -> None:
    known = famous(db_engine, "easy")
    slots = ["DEF1", "MID1"]
    with Session(db_engine) as s:
        for _ in range(30):
            c, _face = dt.spin(s, "country", slots, set(), [], "easy")
            here = [p.position for i, p in dt.pool(s, c).items() if i in known]
            assert all(sum(p in dt.SLOTS[x] for p in here) >= 3 for x in slots)


def test_R431_the_eight_slots() -> None:
    assert list(dt.SLOTS) == ["GK", "DEF1", "DEF2", "MID1", "MID2", "FWD1", "FWD2", "FLEX"]
    assert dt.SLOTS["DEF1"] == ("CB", "FB") and dt.SLOTS["MID1"] == ("DM", "CM", "AM")
    assert dt.SLOTS["FWD1"] == ("W", "ST") and "GK" not in dt.SLOTS["FLEX"]
    assert len(dt.SLOTS["FLEX"]) == 7


def test_R431_best_is_the_true_maximum() -> None:
    rng = random.Random(7)
    slots = list(dt.SLOTS)
    for _ in range(15):
        men = [
            wheel.Man(i, str(i), str(i), rng.choice(["GK", "CB", "CM", "ST"]),
                      rng.randint(1, 50), frozenset())
            for i in range(12)
        ]  # fmt: skip
        pools = [{p.player_id: p for p in rng.sample(men, 4)} for _ in range(3)]

        def brute(i: int, left: set[str], used: set[int], pools: list[Any]) -> float:
            if i == len(pools):
                return 0.0
            top = brute(i + 1, left, used, pools)
            for p in pools[i].values():
                for slot in list(left):
                    if p.position in dt.SLOTS[slot] and p.player_id not in used:
                        rest = brute(i + 1, left - {slot}, used | {p.player_id}, pools)
                        top = max(top, p.value + rest)
            return top

        got = dt.best(pools)
        assert len({p.player_id for _, p in got}) == len(got) == len({x for x, _ in got})
        assert sum(p.value for _, p in got) == brute(0, set(slots), set(), pools)


def test_R431_draft_fills_eight_slots_and_scores(client: TestClient, db_engine: Engine) -> None:
    state = post(client, "/dreamteam/spin/start", pack="country")
    cid = state["challenge_id"]
    again = post(client, "/dreamteam/spin/respin", challenge_id=cid)
    state = post(client, "/dreamteam/spin/respin", challenge_id=cid)
    assert again["respins"] == 1 and state["respins"] == 0
    assert client.post("/dreamteam/spin/respin", json={"challenge_id": cid}).status_code == 409
    wrong = post(client, "/dreamteam/spin/pick", challenge_id=cid, slot="GK", answer="No Body")
    assert not wrong["ok"] and wrong["picks"] == {}
    for slot in dt.SLOTS:
        with Session(db_engine) as s:
            taken = {int(p["player_id"]) for p in state["picks"].values()}
            fits = sorted(
                p.player_id
                for p in dt.pool(s, state["constraint"]).values()
                if p.position in dt.SLOTS[slot] and p.player_id not in taken
            )
        if not fits:
            state = None
            break
        who = player(db_engine, fits[0])
        hits = client.get(
            "/dreamteam/search",
            params={"challenge_id": cid, "slot": slot, "q": who.display_name},
        ).json()
        assert str(who.player_id) in [h["player_id"] for h in hits]
        state = post(
            client,
            "/dreamteam/spin/pick",
            challenge_id=cid,
            slot=slot,
            player_id=str(who.player_id),
        )
        assert state["ok"] and 0 < state["share"] <= 100
    if state:
        assert len(state["picks"]) == 8 and state["constraint"] is None and state["wheel"] is None
    result = post(client, "/dreamteam/finish", challenge_id=cid)
    assert 0 < result["percent"] <= 100 and result["grade"] and len(result["lineup"]) == 8
    assert post(client, "/dreamteam/finish", challenge_id=cid) == result
    late = client.post(
        "/dreamteam/spin/pick", json={"challenge_id": cid, "slot": "GK", "answer": "x"}
    )
    assert late.status_code == 409


@pytest.mark.parametrize("path", ["/game/validate", "/game/reveal", "/grid/finish"])
def test_R431_shared_endpoints_refuse_a_lineup(client: TestClient, path: str) -> None:
    cid = post(client, "/dreamteam/spin/start")["challenge_id"]
    r = client.post(path, json={"challenge_id": cid, "answer": "x"})
    assert r.status_code in (404, 422)
    assert client.get(f"/photo/{cid}").status_code == 404


def test_R433_three_misses_end_the_run(client: TestClient, db_engine: Engine) -> None:
    run = post(client, "/endless/next")
    sid = run["session_id"]
    assert run["challenge"]["mode"] == "player_identification" and run["lives"] == 3
    last = ""
    for lives in (2, 1, 0):
        ch = run["challenge"]
        assert ch["mode"] != last and ch["attempts_left"] == 1
        last = ch["mode"]
        assert "reveal" not in ch and "examples" not in ch
        post(client, "/game/reveal", challenge_id=ch["challenge_id"])
        run = post(client, "/endless/next", session_id=sid)
        assert run["lives"] == lives and run["score"] == 0
    assert run["challenge"] is None
    assert post(client, "/endless/state", session_id=sid)["lives"] == 0


def test_R433_skipping_costs_a_life_and_other_modes_cannot_drive_a_run(client: TestClient) -> None:
    sid = post(client, "/endless/next")["session_id"]
    assert post(client, "/endless/next", session_id=sid)["lives"] == 2
    for path in (
        "/game/next",
        "/detective/start",
        "/grid/start",
        "/connections/start",
        "/milestones/start",
        "/daily/start",
        "/dreamteam/spin/start",
    ):
        r = client.post(path, json={"session_id": sid, "index": 0})
        assert r.status_code == 422, path


@pytest.mark.parametrize("kind", endless.KINDS)
def test_R433_every_kind_can_be_won_without_leaking(
    client: TestClient, db_engine: Engine, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    monkeypatch.setattr(endless, "KINDS", (kind,))
    sid = post(client, "/endless/next")["session_id"]
    run = post(client, "/endless/next", session_id=sid)
    ch = run["challenge"]
    assert ch["mode"] == kind
    stored = payload(db_engine, ch["challenge_id"])
    with Session(db_engine) as s:
        if kind == "milestone":
            ids = sorted(milestones.eligible(s, stored["rule"]))
        elif kind == "grid_cell":
            want = grid.keys_of(stored["grid"], *stored["square"])
            ids = [p for p, keys in grid.memberships(s).items() if want <= keys]
        else:
            ids = [stored["target_player_id"]]
    if kind in ("player_identification", "career_detective"):
        assert_hidden(ch, player(db_engine, ids[0]), ch["choices"])
    done = post(client, "/game/validate", challenge_id=ch["challenge_id"], player_id=str(ids[0]))
    assert done["result"] == "correct" and done["points"] > 0 and done["reveal"]
    assert post(client, "/endless/state", session_id=sid)["multiplier"] == 1.25


def test_R433_the_ramp_and_harder_squares() -> None:
    assert [endless.tier(n) for n in (0, 3, 7, 30)] == ["easy", "medium", "hard", "hard"]
    assert endless.tier(30, "medium") == "medium"
    counts = [[9, 8, 7], [6, 5, 4], [3, 2, 1]]
    assert endless.square(counts, "easy")[0] == 0 and endless.square(counts, "hard")[0] == 2


def test_R434_everyone_gets_the_same_rounds(client: TestClient, db_engine: Engine) -> None:
    sessions: list[str] = []
    seen: list[list[Any]] = []
    for _ in range(2):
        sid, got = None, []
        for i in range(3):
            ch = post(client, "/daily/start", index=i, session_id=sid)
            sid = ch["session_id"]
            stored = payload(db_engine, ch["challenge_id"])
            got.append(stored.get("target_player_id") or stored["connection"])
            if ch["headshot_url"]:
                assert ch["headshot_url"] == f"/photo/{ch['challenge_id']}"
            if stored.get("target_player_id"):
                who = player(db_engine, stored["target_player_id"])
                assert_hidden(ch, who, ch["choices"])
            # asking again deals the same round, not a new one
            same = post(client, "/daily/start", index=i, session_id=sid)
            assert same["challenge_id"] == ch["challenge_id"]
            post(client, "/game/reveal", challenge_id=ch["challenge_id"])
            r = client.post("/daily/start", json={"index": i, "session_id": sid})
            assert r.status_code == 409
        state = post(client, "/daily/state", session_id=sid)
        assert [x["done"] for x in state["rounds"]] == [True] * 3
        assert not any(x["solved"] for x in state["rounds"]) and state["stats"]["streak"] == 0
        sessions.append(sid)
        seen.append(got)
    assert seen[0] == seen[1]
    assert post(client, "/daily/state")["stats"] is None


def test_R434_detective_photo_uses_the_copys_own_path(
    client: TestClient, db_engine: Engine
) -> None:
    ch = post(client, "/daily/start", index=1)
    clues = payload(db_engine, ch["challenge_id"])["clues"]
    assert clues[-1]["image"] == f"/photo/{ch['challenge_id']}"


def test_R434_a_new_york_date_and_no_photos(
    client: TestClient, db_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    late = datetime(2031, 3, 2, 3, 0, tzinfo=UTC)  # still 1 March in New York
    monkeypatch.setattr(clock, "now", lambda: late)
    monkeypatch.setattr(identify, "_photos", lambda db, difficulty: [])
    assert post(client, "/daily/state")["date"] == "2031-03-01"
    assert calendar.seconds_to_next(late) == 7200
    assert calendar.puzzle_date(late + timedelta(hours=2)).day == 2
    ch = post(client, "/daily/start", index=0)
    assert ch["mode"] == "milestone"
    with Session(db_engine) as s:
        s.delete(s.get_one(DailyPuzzle, late.date() - timedelta(days=1)))
        s.commit()


@pytest.mark.parametrize("level", LEVELS)
def test_R435_milestone_accepts_any_player_who_reached_it(
    client: TestClient, db_engine: Engine, level: str
) -> None:
    ch = post(client, "/milestones/start", difficulty=level)
    cid = ch["challenge_id"]
    rule = payload(db_engine, cid)["rule"]
    assert str(rule["threshold"]) in ch["prompt"] and ch["attempts_left"] == 3
    with Session(db_engine) as s:
        ids = milestones.eligible(s, rule)
        names = [player(db_engine, i).display_name for i in ids]
    assert not any(n in json.dumps(ch) for n in names)
    miss = post(client, "/game/validate", challenge_id=cid, player_id="1000")
    assert miss["result"] == "incorrect" and miss["reveal"] is None
    # the least famous one counts too
    done = post(client, "/game/validate", challenge_id=cid, player_id=str(max(ids)))
    assert done["result"] == "correct" and done["reveal"]["examples"]


def test_R435_no_question_twice_and_give_up(client: TestClient, db_engine: Engine) -> None:
    ch = post(client, "/milestones/start")
    asked = [payload(db_engine, ch["challenge_id"])["milestone"]]
    for _ in range(8):
        ch = post(client, "/milestones/start", session_id=ch["session_id"])
        asked.append(payload(db_engine, ch["challenge_id"])["milestone"])
    assert len(set(asked)) == len(asked)
    out = post(client, "/game/reveal", challenge_id=ch["challenge_id"])
    assert out["examples"]
    stats = client.get(f"/game/session/{ch['session_id']}").json()["stats"]
    assert stats["streak"] == 0 and stats["score"] == 0


def test_R435_thresholds_come_from_the_data(db_engine: Engine) -> None:
    with Session(db_engine) as s:
        table = milestones.table(s)
    assert table and all(ids for ids in table.values())
    assert ("any", 5) in table and ("any", 10) not in table  # the fixture's best season is 9


@pytest.mark.parametrize("path", ["/dreamteam/spin/respin", "/dreamteam/finish"])
def test_R431_other_rounds_are_not_lineups(client: TestClient, path: str) -> None:
    cid = post(client, "/milestones/start")["challenge_id"]
    assert client.post(path, json={"challenge_id": cid}).status_code == 404
    assert client.post(path, json={"challenge_id": str(uuid.uuid4())}).status_code == 404


def test_R430_letter_is_the_last_name(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wheel, "_cache", None)
    with Session(db_engine) as s:
        for pid, display, last in ((1000, "Kevin De Bruyne", "De Bruyne"), (1001, "Alo Zed", "")):
            who = s.get_one(Player, pid)
            who.display_name, who.last_name = display, last
        s.flush()
        men = wheel.roster(s).players
        assert "letter:D" in men[1000].keys and "letter:B" not in men[1000].keys
        assert "letter:Z" in men[1001].keys
        s.rollback()
    wheel._cache = None


def test_R430_a_season_counts_for_both_its_years(
    db_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(wheel, "_cache", None)
    with Session(db_engine) as s:
        s.execute(update(SeasonStats).where(SeasonStats.season == 2020).values(season=2019))
        s.execute(delete(SeasonStats).where(SeasonStats.season > 2019))
        assert "decade:2020s" in wheel.roster(s).players[1000].keys
        assert "2019/20" in wheel.label(s, "decade", "2020s")
        s.rollback()
    wheel._cache = None


@pytest.mark.parametrize(
    "name, shown",
    [
        ("Paris FC", "Paris FC"),
        ("1.FC Köln", "1.FC Köln"),
        ("1.FC Union Berlin", "1.FC Union Be."),
        ("Manchester United Football Club", "Manchester Un."),
        ("AFC Bournemouth", "Bournemouth"),
    ],
)
def test_R432_club_wedges_keep_their_own_name(
    db_engine: Engine, monkeypatch: pytest.MonkeyPatch, name: str, shown: str
) -> None:
    monkeypatch.setattr(grid, "clubs", lambda db: {1: (name, {"GB1"})})
    with Session(db_engine) as s:
        assert wheel.short(s, "club", "1") == shown


@pytest.mark.parametrize("typed", ["---", "   "])
def test_R431_search_without_letters_lists_nobody(client: TestClient, typed: str) -> None:
    cid = post(client, "/dreamteam/spin/start")["challenge_id"]
    for slot in dt.SLOTS:
        r = client.get("/dreamteam/search", params={"challenge_id": cid, "slot": slot, "q": typed})
        assert r.json() == []
