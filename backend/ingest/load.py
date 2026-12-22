"""Writes the derived tables in one transaction. Players and clubs are updated in place, never
deleted, so anything a visitor owns keeps pointing at them."""

import csv
import json
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import Integer, delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.models import (
    Base,
    Card,
    Club,
    DataImport,
    Player,
    PlayerFame,
    PlayerPhoto,
    SeasonStats,
    Transfer,
)

BACKEND = Path(__file__).resolve().parents[1]
FAME = BACKEND / "fame" / "fame.csv"
PHOTOS = BACKEND / "photos" / "photos.csv"
CARDS = BACKEND / "catalogue" / "cards.json"
BATCH = 2000


def _rows(df: pd.DataFrame, model: type[Base]) -> list[dict[str, Any]]:
    ints = {c.name for c in model.__table__.columns if isinstance(c.type, Integer)}
    rows = df.astype(object).where(df.notna(), None).to_dict("records")
    for row in rows:
        for k in ints & row.keys():
            if row[k] is not None:
                row[k] = int(row[k])
    return rows  # type: ignore[return-value]


def _write(s: Session, model: type[Base], rows: list[dict[str, Any]], update: bool = False) -> None:
    keys = [c.name for c in model.__table__.primary_key]
    for i in range(0, len(rows), BATCH):
        q = insert(model).values(rows[i : i + BATCH])
        if update:
            q = q.on_conflict_do_update(
                index_elements=keys, set_={k: q.excluded[k] for k in rows[0] if k not in keys}
            )
        s.execute(q)


def _csv(path: Path, players: set[int]) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f) if int(r["player_id"]) in players]


def load_cards(s: Session, path: Path, players: set[int], clubs: set[int]) -> None:
    """The committed catalogue. Cards are permanent: added or re-rated, never removed."""
    if not path.exists():
        return
    cards = [
        c
        for c in json.loads(path.read_text(encoding="utf-8"))
        if c["player_id"] in players and c["team_at_edition"] in clubs
    ]
    if cards:
        _write(s, Card, cards, update=True)


def load(
    engine: Engine,
    tables: dict[str, pd.DataFrame],
    source: str,
    fame: Path = FAME,
    photos: Path = PHOTOS,
    cards: Path = CARDS,
) -> dict[str, int]:
    players = {int(i) for i in tables["players"].player_id}
    with Session(engine) as s, s.begin():
        _write(s, Club, _rows(tables["clubs"], Club), update=True)
        _write(s, Player, _rows(tables["players"], Player), update=True)
        for model in (SeasonStats, Transfer, PlayerFame, PlayerPhoto):
            s.execute(delete(model))
        _write(s, SeasonStats, _rows(tables["season_stats"], SeasonStats))
        _write(s, Transfer, _rows(tables["transfers"], Transfer))
        extra: dict[type[Base], list[dict[str, Any]]] = {
            PlayerFame: _csv(fame, players),
            PlayerPhoto: _csv(photos, players),
        }
        for table, rows in extra.items():
            if rows:
                _write(s, table, rows)
        load_cards(s, cards, players, {int(i) for i in tables["clubs"].club_id})
        counts = {name: len(df) for name, df in tables.items()}
        counts |= {table.__tablename__: len(rows) for table, rows in extra.items()}
        s.add(DataImport(source=source, row_count=counts["players"]))
    return counts
