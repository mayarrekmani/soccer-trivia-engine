import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import make_url
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_session
from app.main import app
from tests.fixture_db import build


@pytest.fixture(scope="session")
def db_engine() -> Iterator[Engine]:
    # one database per pytest-xdist worker
    name = f"trivia_test_{os.environ.get('PYTEST_XDIST_WORKER', 'main')}"
    url = make_url(settings.database_url).set(database="postgres")
    engine = build(url.render_as_string(hide_password=False), name)
    yield engine
    engine.dispose()


@pytest.fixture
def client(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    def session() -> Iterator[Session]:
        with Session(db_engine) as s:
            yield s

    monkeypatch.setattr(settings, "rate_limit", False)
    app.dependency_overrides[get_session] = session
    yield TestClient(app)
    app.dependency_overrides.clear()
