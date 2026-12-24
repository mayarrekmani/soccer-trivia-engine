"""python -m photos: record a freely licensed photo link and its credit for each player.

Reads the players from the database, finds the Commons file through Wikidata (matched by player id,
never by name) and asks Commons for its licence. No image is downloaded or stored.
"""

import csv
import html
import re
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Player
from app.db.session import engine
from app.soccer.photo import HOSTS
from fame import wiki

from .licenses import is_free

OUT = Path(__file__).with_name("photos.csv")
API = "https://commons.wikimedia.org/w/api.php"
COLS = ["player_id", "url", "author", "license", "page_url"]


def plain(s: str) -> str:
    """Credit text without markup or e-mail addresses."""
    text = html.unescape(re.sub(r"<[^>]+>", "", s))
    text = re.sub(r"\S+@\S+", "", text)
    return " ".join(text.split())[:200]


def record(info: dict[str, Any]) -> dict[str, str] | None:
    """One Commons imageinfo entry as a row, or None unless it is free and credited."""
    meta = info.get("extmetadata", {})
    lic = plain(meta.get("LicenseShortName", {}).get("value", ""))
    author = plain(meta.get("Artist", {}).get("value", ""))
    url = info.get("thumburl", "")
    if not is_free(lic) or not url.startswith(HOSTS):
        return None
    if not author:
        if not lic.lower().startswith(("cc0", "public domain", "pd")):
            return None
        author = "Unknown author"
    return {"url": url, "author": author, "license": lic, "page_url": info["descriptionurl"]}


def main() -> None:
    with Session(engine) as s:
        ids = [str(i) for i in s.scalars(select(Player.player_id).order_by(Player.player_id))]
    with wiki.client() as c:
        found = wiki.items(c, ids)
        files = sorted(
            {
                v["file"]
                for v in found.values()
                if v and v["file"] and v["file"].lower().endswith((".jpg", ".jpeg", ".png"))
            }
        )

        def fetch(batch: list[str]) -> dict[str, Any]:
            params = {
                "action": "query",
                "format": "json",
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiextmetadatafilter": "LicenseShortName|Artist",
                "iiurlwidth": "500",
                "titles": "|".join(f"File:{f}" for f in batch),
            }
            r = wiki.request(c, "POST", API, data=params)
            r.raise_for_status()
            q = r.json()["query"]
            asked = {n["to"]: n["from"] for n in q.get("normalized", [])}
            return {
                asked.get(p["title"], p["title"]).removeprefix("File:"): record(p["imageinfo"][0])
                for p in q["pages"].values()
                if "imageinfo" in p
            }

        rows = wiki.cached("commons", files, 50, fetch)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        for pid in ids:
            item = found[pid]
            row = rows.get(item["file"]) if item and item["file"] else None
            if row:
                w.writerow({"player_id": pid, **row})
        print(f"photos written to {OUT.name}")


if __name__ == "__main__":
    main()
