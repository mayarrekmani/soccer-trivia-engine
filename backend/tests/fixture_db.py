"""Creates a throwaway database holding the fixture. Used by pytest and the e2e server."""

import json
from pathlib import Path

from sqlalchemy import create_engine, make_url, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.models import Base, DataImport, Player

FIXTURE = Path(__file__).parent / "fixtures" / "players.json"


def build(url: str, name: str) -> Engine:
    # only ever drop a database whose name says it is a test one
    if not name.startswith(("trivia_e2e", "trivia_test")):
        raise ValueError(f"refusing to drop {name!r}")
    admin = create_engine(make_url(url), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        c.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        c.execute(text(f'CREATE DATABASE "{name}"'))
    admin.dispose()
    engine = create_engine(make_url(url).set(database=name))
    Base.metadata.create_all(engine)
    players = json.loads(FIXTURE.read_text(encoding="utf-8"))
    with Session(engine) as s:
        s.add_all(Player(**p) for p in players)
        s.add(DataImport(source="fixture", row_count=len(players)))
        s.commit()
    return engine
