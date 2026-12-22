"""Seeds the browser-test database named in DATABASE_URL."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import make_url  # noqa: E402

from tests.fixture_db import build  # noqa: E402

url = make_url(os.environ["DATABASE_URL"])
build(url.set(database="postgres").render_as_string(hide_password=False), url.database or "")
