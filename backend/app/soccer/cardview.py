"""What a card shows. Every number comes from stored rows; history is a fixed template."""

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Card, Club, Player, PlayerPhoto, SeasonStats
from app.soccer import positions
from app.soccer.players import season_label

COLUMNS = ("appearances", "goals", "assists", "minutes")
# goalkeepers have no save or clean-sheet data, so their card shows only playing time
_LABELS = {"appearances": "Games", "goals": "Goals", "assists": "Assists", "minutes": "Minutes"}


def _columns(position: str) -> list[tuple[str, str]]:
    keys = ("appearances", "minutes") if position == "GK" else COLUMNS
    return [(_LABELS[k], k) for k in keys]


def clubs(db: Session) -> dict[int, str]:
    q = select(Club.club_id, Club.name).join(Card, Card.team_at_edition == Club.club_id)
    return {i: n for i, n in db.execute(q.distinct())}


def summary(c: Card, names: dict[int, str]) -> dict[str, Any]:
    return {
        "card_id": c.card_id, "player_id": str(c.player_id), "display_name": c.display_name,
        "position": c.position, "group": positions.group(c.position),
        "team": names.get(c.team_at_edition or 0), "series": c.card_series,
        "season_year": c.season_year, "rating": c.overall_rating, "rarity": c.rarity,
    }  # fmt: skip


def history(p: Player, seasons: list[dict[str, Any]], teams: list[str]) -> str:
    """A paragraph from a fixed template; claims only what the data supports."""
    if not seasons:
        return f"{p.display_name} has no top-five league games in our data."
    total = {k: sum(s[k] for s in seasons) for k in COLUMNS}
    n = len(seasons)
    out = [
        f"{p.display_name} appears in our data for {n} top-five league season{'s' if n > 1 else ''}"
        f" from {seasons[0]['season']} to {seasons[-1]['season']}, with {', '.join(teams)}."
    ]
    parts = [f"{total[k]:,} {label.lower()}" for label, k in _columns(p.position)]
    out.append(f"League totals since 2012/13: {', '.join(parts)}.")
    best_key = "appearances" if p.position in ("GK", "CB", "FB", "DM") else "goals"
    best = max(seasons, key=lambda s: s[best_key])
    out.append(
        f"Most {_LABELS[best_key].lower()} in a season: {best[best_key]} in {best['season']}."
    )
    if p.national_team_caps:
        country = f" for {p.nationality}" if p.nationality else ""
        out.append(f"Senior international caps{country}: {p.national_team_caps}.")
    return " ".join(out)


def detail(db: Session, c: Card) -> dict[str, Any]:
    p = db.get_one(Player, c.player_id)
    sums = [func.sum(getattr(SeasonStats, k)).label(k) for k in COLUMNS]
    mine = SeasonStats.player_id == c.player_id
    rows = db.execute(
        select(SeasonStats.season, *sums).where(mine).group_by(SeasonStats.season)
        .order_by(SeasonStats.season)
    ).mappings()  # fmt: skip
    seasons: list[dict[str, Any]] = [
        dict(r) | {"year": r["season"], "season": season_label(r["season"])} for r in rows
    ]
    # the club with the most games in each season, in the order first played for
    teams = db.execute(
        select(Club.name).join(SeasonStats, SeasonStats.club_id == Club.club_id).where(mine)
        .group_by(Club.name).order_by(func.min(SeasonStats.season), Club.name)
    ).scalars()  # fmt: skip
    this = next((s for s in seasons if s["year"] == c.season_year), None)
    total = {k: sum(s[k] for s in seasons) for k in COLUMNS}
    columns = _columns(c.position)
    names = clubs(db)
    photo = db.get(PlayerPhoto, c.player_id)

    def lines(row: dict[str, Any] | None) -> list[dict[str, Any]]:
        return [{"label": lab, "value": row[k]} for lab, k in columns] if row else []

    return summary(c, names) | {
        "team_name": names.get(c.team_at_edition or 0),
        "team_color": None,  # shortcut: no club color table yet, S7 adds one
        "team_color2": None,
        "attributes": c.attributes,
        "season_line": lines(this),
        "career_line": lines(total if seasons else None),
        "history": history(p, seasons, list(teams)),
        "table": [{k: s[k] for k in ("season", *COLUMNS)} for s in seasons],
        "columns": [{"label": lab, "key": k} for lab, k in columns],
        "rating_source": c.rating_source,
        "formula": f"Custom rating {c.rating_formula_version}",
        "photo": {
            "url": photo.url, "author": photo.author, "license": photo.license,
            "page_url": photo.page_url, "action": False,
        } if photo else None,
        "headshot": None,
    }  # fmt: skip


def catalogue(db: Session) -> list[dict[str, Any]]:
    names = clubs(db)
    query = select(Card).order_by(Card.overall_rating.desc(), Card.card_id)
    return [summary(c, names) for c in db.scalars(query)]
