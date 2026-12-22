"""Creates a throwaway database holding the fixture. Used by pytest and the e2e server."""

import csv
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, make_url, text
from sqlalchemy.engine import Engine

from app.db.models import Base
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
        load(engine, tables, "fixture", fame, photos)
    return engine
