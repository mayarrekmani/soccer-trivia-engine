import json
from pathlib import Path

from app.engine import tuning as t

CARDS = Path(__file__).parents[2] / "catalogue" / "cards.json"


def test_R450_published_odds_only_name_rarities_the_real_catalogue_has() -> None:
    data = json.loads(CARDS.read_text(encoding="utf-8"))
    cards = data["cards"] if isinstance(data, dict) else data
    for key, pack in t.PACKS.items():
        have = {c["rarity"] for c in cards if pack["series"] in (None, c["card_series"])}
        assert sum(pack["odds"]) == 100, key
        assert {r for r, o in zip(t.RARITIES, pack["odds"], strict=True) if o} <= have, key
