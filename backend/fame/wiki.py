"""Wikimedia APIs, the only network use of the fame and photo steps. Free, no key.

Answers are cached in data/raw, so a stopped run resumes and a re-run asks nothing again.
Wikimedia's robot policy wants a contact (URL or e-mail) in the User-Agent: set
WIKIMEDIA_CONTACT. It is never stored in the repository.
"""

import json
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import httpx

CACHE = Path(__file__).resolve().parents[2] / "data" / "raw"
SPARQL = "https://query.wikidata.org/sparql"
VIEWS = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/"
    "user/{title}/monthly/20251201/20261130"
)
PAUSE = 0.1


def contact() -> str:
    return os.environ.get("WIKIMEDIA_CONTACT", "").strip()


def client() -> httpx.Client:
    if not contact():
        raise SystemExit("set WIKIMEDIA_CONTACT to a URL or e-mail Wikimedia can reach you at")
    agent = f"SoccerTriviaData/1.0 ({contact()}) httpx/{httpx.__version__}"
    return httpx.Client(timeout=90, headers={"User-Agent": agent})


def request(c: httpx.Client, method: str, url: str, **kw: Any) -> httpx.Response:
    for wait in (5, 20, 60, None):
        r = c.request(method, url, **kw)
        if r.status_code not in (429, 502, 503) or wait is None:
            break
        time.sleep(int(r.headers.get("retry-after", 0)) or wait)
    time.sleep(PAUSE)
    return r


def cached(
    name: str, keys: list[str], size: int, fetch: Callable[[list[str]], dict[str, Any]]
) -> dict[str, Any]:
    """{key: value} for every key, asking `fetch` only for the unknown ones, `size` at a time."""
    path = CACHE / f"{name}.json"
    have: dict[str, Any] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    todo = [k for k in keys if k not in have]
    path.parent.mkdir(parents=True, exist_ok=True)
    for i in range(0, len(todo), size):
        batch = todo[i : i + size]
        got = fetch(batch)
        have |= {k: got.get(k) for k in batch}
        if i // size % 10 == 0 or i + size >= len(todo):
            path.write_text(json.dumps(have), encoding="utf-8")
            print(f"{name}: {i + len(batch)}/{len(todo)}", flush=True)
    return {k: have[k] for k in keys}


def items(c: httpx.Client, ids: list[str]) -> dict[str, Any]:
    """Transfermarkt player id -> English article and Commons file, by Wikidata property P2446."""

    def fetch(batch: list[str]) -> dict[str, Any]:
        values = " ".join(f'"{int(i)}"' for i in batch)
        query = (
            f"SELECT ?tm ?title ?img WHERE {{ VALUES ?tm {{ {values} }} ?i wdt:P2446 ?tm . "
            "OPTIONAL { ?i wdt:P18 ?img } OPTIONAL { ?a schema:about ?i ; "
            "schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title } }"
        )
        r = request(c, "POST", SPARQL, data={"query": query, "format": "json"})
        r.raise_for_status()
        out: dict[str, Any] = {}
        for b in r.json()["results"]["bindings"]:
            row = out.setdefault(b["tm"]["value"], {"title": None, "file": None})
            if "title" in b:
                row["title"] = b["title"]["value"]
            if "img" in b:
                row["file"] = unquote(b["img"]["value"].rsplit("/", 1)[1])
        return out

    return cached("wikidata", ids, 300, fetch)


def views(c: httpx.Client, titles: list[str]) -> dict[str, Any]:
    """Article title -> views over twelve months."""

    def fetch(batch: list[str]) -> dict[str, Any]:
        out = {}
        for t in batch:
            r = request(c, "GET", VIEWS.format(title=quote(t.replace(" ", "_"), safe="")))
            if r.status_code == 404:
                out[t] = 0
                continue
            r.raise_for_status()
            out[t] = sum(i["views"] for i in r.json()["items"])
        return out

    return cached("views", titles, 20, fetch)
