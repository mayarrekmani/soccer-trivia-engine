"""Build the card catalogue from the loaded database and fame table. Pure of the clock, so a
re-run on the same data gives the same cards."""

from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.engine import tuning as t
from app.soccer.players import FIRST_SEASON, season_label

from . import rating

SERIES_SLUG = {"Base": "base", "Peak Season": "peak", "Legend": "legend", "Special": "special"}
SERIES_OF = {v: k for k, v in SERIES_SLUG.items()}


def _frames(conn: Connection) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    players = pd.read_sql(
        text(
            "SELECT p.player_id, p.display_name, p.position, p.first_season, p.last_season, "
            "p.national_team_caps AS caps, p.peak_value_eur AS value, f.fame_score, f.tier "
            "FROM players p LEFT JOIN player_fame f USING (player_id) ORDER BY p.player_id"
        ),
        conn,
    )
    players["fame_score"] = players["fame_score"].astype(float).fillna(0)
    sums = ", ".join(f"SUM({c}) AS {c}" for c in rating.SUMS)
    seasons = pd.read_sql(
        text(
            f"SELECT player_id, season, {sums}, "
            "(ARRAY_AGG(club_id ORDER BY appearances DESC, club_id))[1] AS team "
            "FROM season_stats GROUP BY player_id, season ORDER BY player_id, season"
        ),
        conn,
    )
    seasons = seasons.merge(players[["player_id", "position", "caps", "value"]], on="player_id")
    seasons = rating.metrics(seasons)
    career = seasons.groupby("player_id", as_index=False).agg(
        {**{c: "sum" for c in rating.SUMS}, "caps": "first", "value": "first", "position": "first"}
    )
    career = rating.metrics(career)
    longest = seasons.sort_values(["appearances", "season"]).groupby("player_id")["team"].last()
    career["team"] = longest.reindex(career["player_id"]).to_numpy()
    return players, seasons, career


def _card(
    p: Any,
    series: str,
    row: pd.Series,
    pcts: pd.Series,
    career: pd.Series,
    year: int | None,
    card_id: str | None = None,
) -> dict[str, Any]:
    overall = rating.overall(pcts, career, p.fame_score, p.position)
    if p.tier not in ("easy", "medium"):
        overall = min(overall, t.HARD_TIER_CAP)
    # an existing card keeps its ID; a Legend that no longer rates as one becomes a Peak Season
    if series == "Legend" and overall < t.LEGEND_MIN:
        series = "Peak Season"
    where = "career" if year is None else season_label(year)
    return {
        "card_id": card_id or f"{p.player_id}:{SERIES_SLUG[series]}:{year or 'career'}",
        "player_id": int(p.player_id),
        "display_name": p.display_name,
        "position": p.position,
        "team_at_edition": int(row["team"]),
        "card_series": series,
        "season_year": year,
        "overall_rating": overall,
        "rating_source": "custom",
        "rating_formula_version": t.RATING_VERSION,
        "source_reference": f"transfermarkt-datasets {where} league stats of {p.player_id}",
        "rarity": rating.rarity(overall),
        "artwork_key": f"{p.position.lower()}-{SERIES_SLUG[series]}",
        "attributes": rating.attributes(pcts, p.position),
        "inputs": {
            c: round(float(row[c]), 2)
            for c in dict.fromkeys(["appearances", *(c for _, c, _ in rating.ATTRS[p.position])])
        },
    }


def _player(
    p: Any,
    pool: tuple[pd.DataFrame, ...],
    prior_cards: list[dict[str, Any]],
    active_from: int,
    double: bool,
) -> list[dict[str, Any]]:
    """One player's cards. `pool` is his position's seasons, careers, their percentiles and the
    careers' volume."""
    seasons, careers, sp, cp, cv = pool
    mine = seasons[seasons["player_id"] == p.player_id]
    if mine.empty:
        return []
    ci = careers.index[careers["player_id"] == p.player_id][0]
    career_volume = cv.loc[ci]
    if p.first_season <= FIRST_SEASON:  # years before the data must not count against him
        career_volume = career_volume.clip(lower=cp.loc[ci])

    def season(series: str, i: Any, card_id: str | None = None) -> dict[str, Any]:
        year = int(seasons.loc[i, "season"])
        return _card(p, series, seasons.loc[i], sp.loc[i], career_volume, year, card_id)

    def whole(card_id: str | None = None) -> dict[str, Any]:
        return _card(p, "Legend", careers.loc[ci], cp.loc[ci], career_volume, None, card_id)

    made: list[dict[str, Any]] = []
    if prior_cards:  # re-rate what exists; add nothing that would change an ID
        for prior in prior_cards:
            year = prior["season_year"]
            series = SERIES_OF[prior["card_id"].split(":")[1]]
            if year is None:
                made.append(whole(prior["card_id"]))
            elif (rows := mine[mine["season"] == year]).shape[0]:
                made.append(season(series, rows.index[0], prior["card_id"]))
    else:
        full = mine[mine["appearances"] >= t.CARD_MIN_GAMES]
        full = mine if full.empty else full
        score = {
            i: rating.overall(sp.loc[i], career_volume, p.fame_score, p.position)
            for i in full.index
        }
        best = max(score, key=score.__getitem__)
        if p.last_season >= active_from:
            latest = max(full.tail(2).index, key=score.__getitem__)
            made.append(season("Base", latest))
            if double and best != latest:
                made.append(season("Peak Season", best))
        else:
            legend = whole()
            made.append(
                legend if legend["card_series"] == "Legend" else season("Peak Season", best)
            )
    great = mine[(mine["goals"] >= t.SPECIAL_GOALS) | (mine["assists"] >= t.SPECIAL_ASSISTS)]
    if not great.empty and not any(x["card_series"] == "Special" for x in made):
        made.append(season("Special", (great["goals"] + great["assists"]).idxmax()))
    return made


def build(conn: Connection, previous: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Every Easy-tier player gets a card. `previous` is the committed catalogue: its cards are all
    kept, under the same IDs, and re-rated."""
    players, seasons, careers = _frames(conn)
    old: dict[int, list[dict[str, Any]]] = {}
    for card in previous or []:
        old.setdefault(card["player_id"], []).append(card)
    active_from = int(seasons["season"].max()) - t.ACTIVE_SEASONS + 1
    wanted = players[(players["tier"] == "easy") | players["player_id"].isin(old)]
    wanted = wanted.sort_values(["fame_score", "player_id"], ascending=[False, True])
    pools: dict[str, tuple[pd.DataFrame, ...]] = {}
    for pos in wanted["position"].unique():
        ss = seasons[seasons["position"] == pos]
        cs = careers[careers["position"] == pos]
        pool = ss[ss["appearances"] >= t.CARD_MIN_GAMES]
        cpool = cs[cs["appearances"] >= 2 * t.CARD_MIN_GAMES]
        # a small data set may have nobody with that many games: rank against everyone then
        pool, cpool = (ss if pool.empty else pool), (cs if cpool.empty else cpool)
        pools[pos] = (
            ss, cs, rating.percentiles(pool, ss, pos), rating.percentiles(cpool, cs, pos),
            rating.volume(cs, cpool, pos),
        )  # fmt: skip
    cards: dict[str, dict[str, Any]] = {}
    doubles = 0
    p: Any
    for p in wanted.itertuples():
        double = doubles < t.CATALOGUE_DOUBLE
        made = _player(p, pools[p.position], old.get(p.player_id, []), active_from, double)
        doubles += any(x["card_series"] == "Peak Season" for x in made) and len(made) > 1
        cards |= {x["card_id"]: x for x in made}
    return [cards[k] for k in sorted(cards)]


def validate(cards: list[dict[str, Any]], tiers: dict[int, str]) -> list[str]:
    """Problems found; an empty list means the catalogue is clean. `tiers`: player -> fame tier."""
    bad: list[str] = []
    for c in cards:
        cid = c["card_id"]
        if any(v is None for k, v in c.items() if k != "season_year"):
            bad.append(f"{cid}: missing field")
        if not 0 <= c["overall_rating"] <= 99:
            bad.append(f"{cid}: rating {c['overall_rating']}")
        if c["rarity"] not in t.RARITIES:
            bad.append(f"{cid}: rarity")
        if tiers.get(c["player_id"], "hard") == "hard" and (
            c["card_series"] == "Legend" or c["rarity"] == "Iconic"
        ):
            bad.append(f"{cid}: Hard-tier player is Legend or Iconic")
    if len({c["card_id"] for c in cards}) != len(cards):
        bad.append("duplicate card_id")
    have = {c["player_id"] for c in cards}
    bad += [
        f"Easy player {p} has no card" for p, v in tiers.items() if v == "easy" and p not in have
    ]
    return bad


def report(cards: list[dict[str, Any]], easy: dict[int, str]) -> str:
    df = pd.DataFrame(cards)
    out = [
        "# Card catalogue\n",
        "Written by `python -m catalogue`; do not edit.\n",
        f"{len(df)} cards, {df['player_id'].nunique()} players, rating {t.RATING_VERSION}. "
        "Validation passed: every Easy-tier player has a card, no Hard-tier player is Legend or "
        "Iconic, no missing fields or duplicate IDs.\n",
        "Ratings use only appearances, goals, assists, minutes, caps and peak market value. There "
        "are no saves, tackles or clean sheets, so goalkeepers and defenders rest on little.",
    ]
    for col in ("position", "card_series", "rarity"):
        out.append(f"\n## By {col}\n\n| {col} | cards |\n|---|---|")
        out += [f"| {k} | {v} |" for k, v in df[col].value_counts().items()]
    out.append(f"\nRatings run from {df['overall_rating'].min()} to {df['overall_rating'].max()}.")
    out.append(f"\n## Easy-tier players ({len(easy)}) and their cards\n")
    out.append("| Player | Cards |\n|---|---|")
    have: dict[int, list[dict[str, Any]]] = {}
    for c in cards:
        have.setdefault(c["player_id"], []).append(c)
    for pid, name in sorted(easy.items(), key=lambda x: (x[1], x[0])):
        mine = sorted(have.get(pid, []), key=lambda c: -c["overall_rating"])
        line = ", ".join(f"{c['overall_rating']} {c['rarity']} {c['card_series']}" for c in mine)
        out.append(f"| {name} | {line or 'none'} |")
    return "\n".join(out) + "\n"
