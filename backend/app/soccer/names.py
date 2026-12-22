"""Name matching with accents and punctuation folded, and the in-memory name index."""

import re
import unicodedata
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import DataImport, Player, PlayerFame

_SUFFIXES = {"junior", "sr", "ii", "iii", "iv", "v"}
# letters NFKD leaves whole
_LETTERS = str.maketrans(
    {"ø": "o", "ł": "l", "đ": "d", "ð": "d", "ß": "ss", "æ": "ae", "œ": "oe", "þ": "th",
     "ı": "i", "ħ": "h"}
)  # fmt: skip


def normalize(name: str) -> str:
    """Lowercase, no accents or punctuation, single spaces, single-letter initials joined."""
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().translate(_LETTERS)
    s = re.sub(r"['’`]", "", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)  # "." and "-" become spaces
    out: list[str] = []
    run = ""
    for tok in s.split():
        tok = "junior" if tok == "jr" else tok
        if len(tok) == 1 and tok.isalpha():
            run += tok
            continue
        if run:
            out.append(run)
            run = ""
        out.append(tok)
    if run:
        out.append(run)
    return " ".join(out)


def strip_suffix(normalized: str) -> str:
    parts = normalized.split()
    return " ".join(parts[:-1]) if len(parts) > 2 and parts[-1] in _SUFFIXES else normalized


def names_player(credit: str, last_name: str | None, display_name: str) -> bool:
    """A photo credit shown during a round must not do this."""
    return normalize(last_name or display_name) in normalize(credit)


def _key(normalized: str) -> str:
    """The same for every word order: "Son Heung-min" and "Heung-min Son"."""
    return " ".join(sorted(normalized.split()))


@dataclass
class Index:
    exact: dict[str, set[int]]  # by _key
    names: dict[str, set[int]]  # in the written order, for suggestions
    fame: dict[int, float]
    display: dict[int, str]


_cache: tuple[object, Index] | None = None


def index(db: Session) -> Index:
    """Built once per data import: about 11,000 names."""
    global _cache
    key = (str(db.get_bind().engine.url), db.scalar(select(func.max(DataImport.id))))
    if _cache and _cache[0] == key:
        return _cache[1]
    ix = Index({}, {}, {}, {})
    rows = db.execute(
        select(
            Player.player_id,
            Player.display_name,
            Player.first_name,
            Player.last_name,
            PlayerFame.fame_score,
        ).outerjoin(PlayerFame, PlayerFame.player_id == Player.player_id)
    )
    for pid, display, first, last, fame in rows:
        ix.display[pid] = display
        ix.fame[pid] = float(fame or 0)
        for name in (display, f"{first or ''} {last or ''}"):
            n = normalize(name)
            for form in {n, strip_suffix(n)} - {""}:
                ix.exact.setdefault(_key(form), set()).add(pid)
                ix.names.setdefault(form, set()).add(pid)
    _cache = (key, ix)
    return ix


def resolve(db: Session, answer: str | None, player_id: str | None) -> list[str]:
    """Player IDs an answer can mean: the ID itself, or every player with that name."""
    ix = index(db)
    if player_id:
        known = player_id.isdecimal() and len(player_id) < 10 and int(player_id) in ix.display
        return [str(int(player_id))] if known else []
    n = normalize(answer or "")
    for form in (n, strip_suffix(n)):
        if ids := ix.exact.get(_key(form)):
            return [str(i) for i in sorted(ids)]
    return []


def search(db: Session, q: str, limit: int = 8) -> list[int]:
    """Exact name, then names starting with it, a later word, any word order; famous first."""
    n = normalize(q)
    if len(n) < 2:
        return []
    ix = index(db)
    best = dict.fromkeys(ix.exact.get(_key(n), ()), 0)
    typed = n.split()
    for name, ids in ix.names.items():
        if name.startswith(n):
            rank = 1
        elif f" {n}" in name:
            rank = 2
        elif len(typed) > 1 and all(any(w.startswith(t) for w in name.split()) for t in typed):
            rank = 3
        else:
            continue
        for i in ids:
            best[i] = min(rank, best.get(i, rank))
    return sorted(best, key=lambda i: (best[i], -ix.fame[i], ix.display[i]))[:limit]
