"""python -m fame: score every player, write fame.csv and docs/fame-tiers.md. Run after photos.

Without WIKIMEDIA_CONTACT there are no pageviews and the score uses the dataset alone.
"""

import csv
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Player
from app.db.session import engine

from . import wiki
from .score import CANDIDATES, data_score, fame

OUT = Path(__file__).with_name("fame.csv")
DOC = Path(__file__).resolve().parents[2] / "docs" / "fame-tiers.md"
PHOTOS = Path(__file__).resolve().parents[1] / "photos" / "photos.csv"


def _views(players: pd.DataFrame) -> pd.Series[float]:
    top = players.loc[data_score(players).nlargest(CANDIDATES).index, "player_id"]
    with wiki.client() as c:
        items = wiki.items(c, [str(i) for i in players.player_id])
        titles = {str(i): (items[str(i)] or {}).get("title") for i in top}
        counts = wiki.views(c, sorted({t for t in titles.values() if t}))
    return pd.Series(
        [counts.get(titles.get(str(i)) or "") for i in players.player_id],
        index=players.index,
        dtype="float",
    )


def main() -> None:
    with Session(engine) as s:
        found = s.scalars(select(Player).order_by(Player.player_id)).all()
    players = pd.DataFrame(
        {
            "player_id": [p.player_id for p in found],
            "peak_value": pd.Series([p.peak_value_eur for p in found], dtype="float"),
            "caps": pd.Series([p.national_team_caps for p in found], dtype="float"),
            "career": [p.last_season - p.first_season + 1 for p in found],
        }
    )
    photographed: set[int] = set()
    if PHOTOS.exists():
        with PHOTOS.open(encoding="utf-8", newline="") as f:
            photographed = {int(r["player_id"]) for r in csv.DictReader(f)}
    # before any photo is recorded, tiers cannot depend on them
    players["photo"] = players.player_id.isin(photographed) if photographed else True
    players["views"] = _views(players) if wiki.contact() else float("nan")
    ranked = fame(players)
    ranked.sort_values("player_id").to_csv(OUT, index=False, lineterminator="\n")
    names = {p.player_id: p.display_name for p in found}
    lines = ["# Fame tiers", "", "The top 50 of each tier, for the owner to review.", ""]
    for tier in ("easy", "medium", "hard"):
        group = ranked[ranked.tier == tier]
        lines += [
            f"## {tier.title()} ({len(group)} players)",
            "",
            "| # | Player | Fame |",
            "|---|---|---|",
        ]
        lines += [
            f"| {n} | {names[int(str(r.player_id))]} | {r.fame_score:.1f} |"
            for n, r in enumerate(group.head(50).itertuples(), 1)
        ]
        lines.append("")
    DOC.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(ranked.tier.value_counts().to_string())


if __name__ == "__main__":
    main()
