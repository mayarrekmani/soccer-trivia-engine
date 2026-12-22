"""python -m ingest [--offline]: download, transform and load. Prints row counts."""

import sys

from sqlalchemy import text

from app.db.session import engine

from .download import URL, download
from .load import load
from .transform import read, transform

folder = download("--offline" in sys.argv)
for name, count in load(engine, transform(read(folder)), URL).items():
    print(f"{name}: {count}")
with engine.connect() as c:
    size = c.execute(text("SELECT pg_database_size(current_database())")).scalar_one()
print(f"database size: {size / 1e6:.0f} MB")
