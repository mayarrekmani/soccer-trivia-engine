"""A made-up league in the dataset's raw shape: 200 fictional players, 20 clubs, five leagues.

Deterministic, so tests can rely on it: player i plays for club i % 20 and the next one.
"""

import pandas as pd

from ingest.transform import LEAGUES

FIRST = (
    "Alo Bero Cade Dario King Falk Gino Hale Ivo Juno Fox Lorin Maro Nilo Osk Pavo Quin Rafe "
    "Soren Tavi"
).split()
LAST = ["Fennimore", "Castellan", "Marrowick", "Veltrame", "Ashgrove",
        "Brindle", "Corvane", "Dunmere", "Everhart", "Falconet"]  # fmt: skip
SUB = ["Goalkeeper", "Centre-Back", "Right-Back", "Defensive Midfield", "Central Midfield",
       "Attacking Midfield", "Left Winger", "Centre-Forward"]  # fmt: skip
NATIONS = ["Norvia", "Estmark", "Sudrel", "Westan"]
CLUBS = 20
PLAYERS = 200
SEASONS = (2020, 2021, 2022, 2023)


def raw() -> dict[str, pd.DataFrame]:
    players, games, appearances, transfers, lineups = [], [], [], [], []
    clubs = [
        {"club_id": c, "name": f"Fixture Town {c}", "domestic_competition_id": LEAGUES[c % 5]}
        for c in range(1, CLUBS + 1)
    ]
    for c in clubs:
        for season in SEASONS:
            for _ in range(3):
                games.append(
                    {
                        "game_id": len(games) + 1,
                        "season": season,
                        "home_club_id": c["club_id"],
                        "away_club_id": c["club_id"] % CLUBS + 1,
                        "home_club_name": c["name"],
                        "away_club_name": f"Fixture Town {c['club_id'] % CLUBS + 1}",
                    }
                )
    by_club = {}
    for g in games:
        by_club.setdefault((g["home_club_id"], g["season"]), []).append(g["game_id"])
    for i in range(PLAYERS):
        pid = 1000 + i
        players.append(
            {
                "player_id": pid,
                "name": f"{FIRST[i % 20]} {LAST[i // 20]}",
                "first_name": FIRST[i % 20],
                "last_name": LAST[i // 20],
                "position": "Attack",
                "sub_position": SUB[i % 8],
                "date_of_birth": f"{1990 + i % 12}-03-15",
                # the second term mixes the nations within each club, so a grid can be built
                "country_of_citizenship": NATIONS[(i + i // 20) % 4],
                "international_caps": i % 90,
                "international_goals": i % 9,
                "height_in_cm": 170 + i % 25,
                "highest_market_value_in_eur": (PLAYERS - i) * 100_000,
            }
        )
        first, second = i % CLUBS + 1, (i + 1) % CLUBS + 1
        for season in SEASONS:
            club = first if season < 2022 else second
            for game in by_club[(club, season)]:
                appearances.append(
                    {
                        "game_id": game,
                        "player_id": pid,
                        "player_club_id": club,
                        "competition_id": LEAGUES[club % 5],
                        # every 16th has a season worth a milestone question
                        "goals": (3 if i % 16 == 15 else 1) if i % 8 == 7 else 0,
                        "assists": i % 2,
                        "minutes_played": 90,
                    }
                )
                lineups.append(
                    {"game_id": game, "player_id": pid, "club_id": club, "number": str(1 + i % 30)}
                )
        transfers.append(
            {
                "player_id": pid,
                "transfer_date": "2022-07-01",
                "from_club_id": first,
                "to_club_id": second,
                "from_club_name": f"Fixture Town {first}",
                "to_club_name": f"Fixture Town {second}",
                "transfer_fee": 1_000_000,
            }
        )
    tables = {
        "players": players,
        "clubs": clubs,
        "games": games,
        "appearances": appearances,
        "transfers": transfers,
        "game_lineups": lineups,
    }
    return {name: pd.DataFrame(rows) for name, rows in tables.items()}
