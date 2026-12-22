import pandas as pd
import pytest
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.models import Player, SeasonStats, Transfer
from app.soccer.positions import POSITIONS, normalize_position
from ingest.load import load
from ingest.transform import transform
from tests.fixture import raw


@pytest.fixture(scope="module")
def tables() -> dict[str, pd.DataFrame]:
    return transform(raw())


def test_R410_R417_season_totals_per_player_and_club(tables: dict[str, pd.DataFrame]) -> None:
    stats = tables["season_stats"]
    striker = stats[(stats.player_id == 1007) & (stats.season == 2020)]
    assert striker[["appearances", "goals", "assists", "minutes"]].values.tolist() == [
        [3, 3, 3, 270]
    ]
    assert striker.shirt_number.item() == 8
    assert len(tables["players"]) == 200
    assert len(stats) == 800


def test_R411_duplicate_identity_is_rejected() -> None:
    data = raw()
    data["players"] = pd.concat([data["players"], data["players"].head(1)])
    with pytest.raises(ValueError, match="duplicate"):
        transform(data)


def test_R411_impossible_values_are_rejected() -> None:
    data = raw()
    data["appearances"].loc[0, "goals"] = -1
    with pytest.raises(ValueError, match="negative"):
        transform(data)


def test_R411_unknown_club_gets_its_name_from_the_transfer_or_is_dropped() -> None:
    data = raw()
    data["transfers"].loc[0, ["from_club_id", "from_club_name"]] = [999, "Old Fixture FC"]
    data["transfers"].loc[1, ["from_club_id", "from_club_name"]] = [998, None]
    out = transform(data)
    names = dict(zip(out["clubs"].club_id, out["clubs"].name, strict=True))
    assert names[999] == "Old Fixture FC"
    assert 998 not in set(out["transfers"].from_club_id)


def test_R412_positions() -> None:
    assert normalize_position("Left-Back", "Defender") == "FB"
    assert normalize_position("Right Midfield", "Midfield") == "W"
    assert normalize_position(None, "Attack") == "ST"
    assert normalize_position(None, "Missing") is None
    assert set(transform(raw())["players"].position) == set(POSITIONS)


def test_R413_other_competitions_are_left_out() -> None:
    data = raw()
    data["appearances"]["competition_id"] = data["appearances"].competition_id.replace(
        "GB1", "MLS1"
    )
    assert set(transform(data)["season_stats"].league) == {"ES1", "L1", "IT1", "FR1"}


def test_R410_loading_twice_changes_nothing(
    db_engine: Engine, tables: dict[str, pd.DataFrame]
) -> None:
    def count() -> list[int]:
        with Session(db_engine) as s:
            return [
                s.scalar(select(func.count()).select_from(m)) or 0
                for m in (Player, SeasonStats, Transfer)
            ]

    before = count()
    load(db_engine, tables, "fixture")
    assert count() == before == [200, 800, 200]
