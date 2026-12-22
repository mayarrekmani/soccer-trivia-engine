"""Rating v1: pure functions. Each position has up to six attributes, each one stored stat.

An attribute is the percentile (0-1) of its stat among all seasons (or careers) at the position;
overall blends it with the career's volume and the player's fame (docs/game-design.md). The data
holds no saves, tackles or clean sheets, so goalkeepers and defenders are judged on little.
"""

import pandas as pd

from app.engine import tuning as t

Attrs = tuple[tuple[str, str, float], ...]  # (label, column, weight); columns come from `metrics`
_CAPS_VALUE = (("Caps", "caps", 1.0), ("Market value", "value", 2.0))
_PLAYED = (("Games", "appearances", 1.5), ("Minutes", "minutes", 1.5))
_CREATOR: Attrs = (
    ("Goals", "goals", 2), ("Assists", "assists", 2), ("Goals+assists/90", "ga90", 1),
    ("Games", "appearances", 1), ("Caps", "caps", 0.5), ("Market value", "value", 1.5),
)  # fmt: skip
ATTRS: dict[str, Attrs] = {
    "GK": (*_PLAYED, ("Minutes/game", "mpg", 1), *_CAPS_VALUE),
    "CB": (*_PLAYED, ("Minutes/game", "mpg", 1), ("Goals", "goals", 0.5), *_CAPS_VALUE),
    "FB": (*_PLAYED, ("Assists", "assists", 1.5), ("Goals", "goals", 0.5), *_CAPS_VALUE),
    "DM": (*_PLAYED, ("Assists", "assists", 1), ("Goals", "goals", 0.5), *_CAPS_VALUE),
    "CM": (("Games", "appearances", 1), ("Minutes", "minutes", 1), ("Assists", "assists", 1.5),
           ("Goals", "goals", 1), *_CAPS_VALUE),
    "AM": _CREATOR,
    "W": _CREATOR,
    "ST": (("Goals", "goals", 2.5), ("Goals/90", "g90", 1.5), ("Assists", "assists", 1),
           ("Games", "appearances", 1), ("Caps", "caps", 0.5), ("Market value", "value", 1.5)),
}  # fmt: skip
SUMS = ["appearances", "goals", "assists", "minutes"]


def metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add the derived columns to rows of summed stats (a season or a career)."""
    d = df.copy()
    d[SUMS + ["caps", "value"]] = d[SUMS + ["caps", "value"]].fillna(0).astype(float)
    nineties = d["minutes"].clip(lower=900) / 90  # a short spell is not a scoring rate
    d["mpg"] = d["minutes"] / d["appearances"].clip(lower=1)
    d["g90"] = d["goals"] / nineties
    d["ga90"] = (d["goals"] + d["assists"]) / nineties
    return d


def percentiles(pool: pd.DataFrame, rows: pd.DataFrame, position: str) -> pd.DataFrame:
    """For each of `rows`, the share of `pool` it ranks at or above, per attribute column."""
    out = pd.DataFrame(index=rows.index)
    for _, c, _ in ATTRS[position]:
        ref = pool[c].sort_values().to_numpy()
        out[c] = pd.Series(ref).searchsorted(rows[c].to_numpy(), side="right") / len(ref)
    return out


def volume(career: pd.DataFrame, pool: pd.DataFrame, position: str) -> pd.DataFrame:
    """For each career, how much of an outstanding career at the position it is, per column (0-1).
    Unlike a percentile this keeps separating the long careers from the merely good ones."""
    out = pd.DataFrame(index=career.index)
    for _, c, _ in ATTRS[position]:
        full = float(pool[c].quantile(t.CAREER_FULL)) or 1.0
        out[c] = (career[c] / full).clip(0, 1)
    return out


def _mean(values: pd.Series, position: str) -> float:
    a = ATTRS[position]
    return float(sum(w * values[c] for _, c, w in a) / sum(w for _, _, w in a))


def overall(pcts: pd.Series, career: pd.Series, fame: float, position: str) -> int:
    w = t.RATING_WEIGHTS
    m = w[0] * _mean(pcts, position) + w[1] * _mean(career, position) + w[2] * (fame / 100) ** 2
    return min(99, t.RATING_BASE + round(t.RATING_SPAN * m**t.RATING_CURVE))


def attributes(pcts: pd.Series, position: str) -> list[dict[str, int | str]]:
    return [
        {"label": lab, "value": max(1, min(99, round(100 * pcts[c])))}
        for lab, c, _ in ATTRS[position]
    ]


def rarity(rating: int) -> str:
    """Rarity follows the rating, so a higher card is never the more common one."""
    return [r for r, floor in zip(t.RARITIES, t.RARITY_FLOORS, strict=True) if rating >= floor][-1]
