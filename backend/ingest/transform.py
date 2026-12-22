"""Raw dataset tables to the app's small derived tables. No network and no database here."""

from pathlib import Path

import pandas as pd

from app.soccer.positions import normalize_position

# England, Spain, Germany, Italy, France. MLS is listed by the dataset but has no appearances.
LEAGUES = ("GB1", "ES1", "L1", "IT1", "FR1")
FIRST_SEASON = 2012
MAX_GAMES = 70  # per player, season, club and league; above this the input is broken

USECOLS = {
    "players": [
        "player_id", "name", "first_name", "last_name", "position", "sub_position",
        "date_of_birth", "country_of_citizenship", "international_caps", "international_goals",
        "height_in_cm", "highest_market_value_in_eur",
    ],
    "clubs": ["club_id", "name", "domestic_competition_id"],
    "games": [
        "game_id", "season", "home_club_id", "away_club_id", "home_club_name", "away_club_name",
    ],
    "appearances": [
        "game_id", "player_id", "player_club_id", "competition_id",
        "goals", "assists", "minutes_played",
    ],
    "transfers": [
        "player_id", "transfer_date", "from_club_id", "to_club_id",
        "from_club_name", "to_club_name", "transfer_fee",
    ],
}  # fmt: skip
KEY = ["player_id", "season", "club_id", "league"]


def read(folder: Path) -> dict[str, pd.DataFrame]:
    raw = {n: pd.read_csv(folder / f"{n}.csv.gz", usecols=c) for n, c in USECOLS.items()}
    # 3 million lineup rows: keep only the games that count
    games = set(raw["appearances"].loc[raw["appearances"].competition_id.isin(LEAGUES), "game_id"])
    parts = pd.read_csv(
        folder / "game_lineups.csv.gz",
        usecols=["game_id", "player_id", "club_id", "number"],
        dtype={"number": "string"},
        chunksize=250_000,
    )
    raw["game_lineups"] = pd.concat([p[p.game_id.isin(games)] for p in parts])
    return raw


def _number(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def transform(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Returns clubs, players, season_stats and transfers, keyed by table name."""
    if raw["players"].player_id.duplicated().any():
        raise ValueError("duplicate player_id in players")

    a = raw["appearances"]
    a = a[a.competition_id.isin(LEAGUES)].merge(raw["games"][["game_id", "season"]], on="game_id")
    a = a[a.season >= FIRST_SEASON].drop_duplicates(["game_id", "player_id"])
    a = a.rename(columns={"player_club_id": "club_id", "competition_id": "league"})
    if ((a.goals < 0) | (a.assists < 0) | (a.minutes_played < 0)).any():
        raise ValueError("negative goals, assists or minutes in appearances")
    stats = a.groupby(KEY, as_index=False).agg(
        appearances=("game_id", "size"),
        goals=("goals", "sum"),
        assists=("assists", "sum"),
        minutes=("minutes_played", "sum"),
    )
    if (stats.appearances > MAX_GAMES).any():
        raise ValueError(f"more than {MAX_GAMES} league games in one season")

    # the shirt number worn most often
    n = raw["game_lineups"].merge(
        a[["game_id", "player_id", "club_id", "season", "league"]],
        on=["game_id", "player_id", "club_id"],
    )
    n = n.assign(shirt_number=_number(n.number))
    n = n[n.shirt_number.between(1, 99)]
    n = n.value_counts([*KEY, "shirt_number"]).reset_index().drop_duplicates(KEY)
    stats = stats.merge(n[[*KEY, "shirt_number"]], on=KEY, how="left")

    p = raw["players"]
    p = p[p.player_id.isin(stats.player_id)]
    detail = p.sub_position.astype(object).where(p.sub_position.notna(), None)
    broad = p.position.astype(object).where(p.position.notna(), None)
    pairs = zip(detail, broad, strict=True)
    p = p.assign(
        position=pd.Series([normalize_position(str(d), str(b)) for d, b in pairs], p.index)
    )
    p = p[p.position.notna() & p.name.notna()]
    stats = stats[stats.player_id.isin(p.player_id)]

    t = raw["transfers"]
    t = t[t.player_id.isin(p.player_id)].dropna(
        subset=["transfer_date", "from_club_id", "to_club_id"]
    )
    t = t.drop_duplicates(["player_id", "transfer_date", "from_club_id", "to_club_id"])

    # clubs: the covered ones by their profile, others by the name a game or transfer gave
    known = raw["clubs"].rename(columns={"domestic_competition_id": "league"})
    named = [known[["club_id", "name", "league"]]]
    for df, i, label in (
        (raw["games"], "home_club_id", "home_club_name"),
        (raw["games"], "away_club_id", "away_club_name"),
        (t, "from_club_id", "from_club_name"),
        (t, "to_club_id", "to_club_name"),
    ):
        named.append(df[[i, label]].set_axis(["club_id", "name"], axis=1))
    clubs = pd.concat(named).dropna(subset=["club_id", "name"]).drop_duplicates("club_id")
    used = set(stats.club_id) | set(t.from_club_id) | set(t.to_club_id)
    clubs = clubs[clubs.club_id.isin(used)]
    # a club nobody can name is dropped with its rows rather than shown as a number
    stats = stats[stats.club_id.isin(clubs.club_id)]
    t = t[t.from_club_id.isin(clubs.club_id) & t.to_club_id.isin(clubs.club_id)]
    p = p[p.player_id.isin(stats.player_id)]
    t = t[t.player_id.isin(p.player_id)]
    clubs = clubs[clubs.club_id.isin(set(stats.club_id) | set(t.from_club_id) | set(t.to_club_id))]

    seasons = stats.groupby("player_id").season.agg(["min", "max"])
    moved = t.assign(season=pd.to_datetime(t.transfer_date).dt.year).groupby("player_id").season
    # the career may start before the appearance data: the first transfer shows it
    first = pd.concat([seasons["min"], moved.min()], axis=1).min(axis=1)
    players = pd.DataFrame(
        {
            "player_id": p.player_id,
            "display_name": p.name,
            "first_name": p.first_name,
            "last_name": p.last_name,
            "position": p.position,
            "birth_date": pd.to_datetime(p.date_of_birth, errors="coerce").dt.date,
            "nationality": p.country_of_citizenship,
            "national_team_caps": _number(p.international_caps),
            "national_team_goals": _number(p.international_goals),
            "height_cm": _number(p.height_in_cm).where(lambda h: h.between(140, 220)),
            "peak_value_eur": _number(p.highest_market_value_in_eur),
            "first_season": p.player_id.map(first),
            "last_season": p.player_id.map(seasons["max"]),
        }
    )
    transfers = pd.DataFrame(
        {
            "player_id": t.player_id,
            "transfer_date": pd.to_datetime(t.transfer_date).dt.date,
            "from_club_id": t.from_club_id,
            "to_club_id": t.to_club_id,
            "fee_eur": _number(t.transfer_fee),
        }
    )
    return {"clubs": clubs, "players": players, "season_stats": stats, "transfers": transfers}
