"""Fetches the dataset once. The raw files stay in data/raw, which git ignores."""

import shutil
import zipfile
from pathlib import Path

import httpx

# the download link in the dataset's README (github.com/dcaribou/transfermarkt-datasets)
URL = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/transfermarkt-datasets.zip"
RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "tm"
TABLES = ("players", "clubs", "transfers", "appearances", "games", "game_lineups")


def download(offline: bool = False) -> Path:
    out = RAW / "csv"
    if all((out / f"{t}.csv.gz").exists() for t in TABLES):
        return out
    out.mkdir(parents=True, exist_ok=True)
    archive = RAW / "tm.zip"
    if not archive.exists():
        if offline:
            raise SystemExit("no downloaded dataset; run without --offline")
        part = archive.with_suffix(".part")
        with httpx.stream("GET", URL, timeout=60, follow_redirects=True) as r, part.open("wb") as f:
            r.raise_for_status()
            for chunk in r.iter_bytes():
                f.write(chunk)
        part.replace(archive)
    with zipfile.ZipFile(archive) as z:
        for t in TABLES:  # only the names we expect, so an entry cannot write elsewhere
            with z.open(f"{t}.csv.gz") as src, (out / f"{t}.csv.gz").open("wb") as dst:
                shutil.copyfileobj(src, dst)
    return out
