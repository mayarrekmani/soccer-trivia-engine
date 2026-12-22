"""Fame: who is a household name. Tuning numbers for the three tiers live here."""

import pandas as pd

WEIGHTS = {"peak_value": 0.2, "caps": 0.15, "career": 0.1, "views": 0.55}
EASY, MEDIUM = 300, 900
CANDIDATES = 3500  # only these cost a pageview request


def data_score(players: pd.DataFrame) -> pd.Series:
    """0-100 from the dataset alone: peak value, caps and career length percentiles."""
    parts = {
        "peak_value": players.peak_value.fillna(0),
        "caps": players.caps.fillna(0),
        "career": players.career,
    }
    total = sum(WEIGHTS[k] for k in parts)
    ranked = [v.rank(pct=True) * WEIGHTS[k] for k, v in parts.items()]
    return pd.concat(ranked, axis=1).sum(axis=1) / total * 100


def fame(players: pd.DataFrame) -> pd.DataFrame:
    """players: player_id, peak_value, caps, career, views (NaN if not asked), photo (bool).
    Returns player_id, fame_score, tier, most famous first."""
    attention = players.views.rank(pct=True).fillna(0) * 100
    share = WEIGHTS["views"] if players.views.notna().any() else 0.0
    score = data_score(players) * (1 - share) + attention * share
    out = players.assign(fame_score=score.round(2)).sort_values(
        ["fame_score", "player_id"], ascending=[False, True]
    )
    easy = out.index[out.photo][:EASY]
    cut = out.fame_score[easy].min()
    rest = out.drop(easy)
    medium = rest.index[rest.photo][:MEDIUM]
    out["tier"] = "hard"
    # a star without a free photo still counts as known in the text modes
    out.loc[~out.photo & (out.fame_score >= cut), "tier"] = "medium"
    out.loc[medium, "tier"] = "medium"
    out.loc[easy, "tier"] = "easy"
    return out[["player_id", "fame_score", "tier"]]
