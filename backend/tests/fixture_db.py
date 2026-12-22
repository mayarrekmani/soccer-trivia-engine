"""Creates a throwaway database holding the fixture. Used by pytest and the e2e server."""

import csv
import tempfile
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, make_url, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session

from app.db.models import Base, Card
from app.engine import tuning as t
from catalogue import build as catalogue
from ingest.load import load
from ingest.transform import transform
from tests.fixture import raw


def empty(url: str, name: str) -> Engine:
    # only ever drop a database whose name says it is a test one
    if not name.startswith(("trivia_e2e", "trivia_test")):
        raise ValueError(f"refusing to drop {name!r}")
    admin = create_engine(make_url(url), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        c.execute(text(f'CREATE DATABASE "{name}"'))
    admin.dispose()
    return create_engine(make_url(url).set(database=name))


def _csv(path: Path, rows: list[dict[str, object]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return path


def cards(conn: Connection) -> list[dict[str, Any]]:
    """The fixture's own catalogue, with all rarities and some Legends so every pack opens."""
    out = catalogue.build(conn)
    for n, c in enumerate(out):
        i = n % len(t.RARITIES)
        c["overall_rating"], c["rarity"] = max(60, t.RARITY_FLOORS[i]), t.RARITIES[i]
        if i >= 2 and n % 2:
            c["card_series"] = "Legend"
    return out


def build(url: str, name: str) -> Engine:
    engine = empty(url, name)
    Base.metadata.create_all(engine)
    tables = transform(raw())
    ids = [int(i) for i in tables["players"].player_id]
    with tempfile.TemporaryDirectory() as tmp:
        fame = _csv(
            Path(tmp) / "fame.csv",
            [
                {"player_id": p, "fame_score": 90 - n * 0.4,
                 "tier": "easy" if n < 40 else "medium" if n < 120 else "hard"}
                for n, p in enumerate(ids)
            ],
        )  # fmt: skip
        photos = _csv(
            Path(tmp) / "photos.csv",
            [
                {"player_id": p, "url": f"https://upload.wikimedia.org/fixture/{p}.jpg",
                 "author": "Fixture Author", "license": "CC0",
                 "page_url": f"https://commons.wikimedia.org/wiki/File:{p}.jpg"}
                for p in ids
            ],
        )  # fmt: skip
        load(engine, tables, "fixture", fame, photos, Path(tmp) / "no-cards.json")
    with Session(engine) as s, s.begin():
        s.add_all(Card(**c) for c in cards(s.connection()))
    return engine
