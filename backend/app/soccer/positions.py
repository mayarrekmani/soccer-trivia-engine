"""The one place dataset positions become GK, CB, FB, DM, CM, AM, W or ST."""

POSITIONS = ("GK", "CB", "FB", "DM", "CM", "AM", "W", "ST")
_DETAIL = {
    "Goalkeeper": "GK",
    "Centre-Back": "CB",
    "Sweeper": "CB",
    "Left-Back": "FB",
    "Right-Back": "FB",
    "Defensive Midfield": "DM",
    "Central Midfield": "CM",
    "Attacking Midfield": "AM",
    "Left Midfield": "W",
    "Right Midfield": "W",
    "Left Winger": "W",
    "Right Winger": "W",
    "Second Striker": "ST",
    "Centre-Forward": "ST",
}
_BROAD = {"Goalkeeper": "GK", "Defender": "CB", "Midfield": "CM", "Attack": "ST"}


def normalize_position(detail: str | None, broad: str | None) -> str | None:
    """The detailed position when known, else the broad one; None when the data has neither."""
    return _DETAIL.get(detail or "") or _BROAD.get(broad or "")
