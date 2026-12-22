from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import make_url

from app.config import settings
from app.db.models import Base
from tests.fixture_db import empty


def test_R416_migrations_build_exactly_the_models() -> None:
    url = make_url(settings.database_url)
    name = "trivia_test_migrations"
    engine = empty(url.set(database="postgres").render_as_string(hide_password=False), name)
    config = Config("alembic.ini")
    config.set_main_option(
        "sqlalchemy.url", url.set(database=name).render_as_string(hide_password=False)
    )
    command.upgrade(config, "head")
    with engine.connect() as c:
        assert compare_metadata(MigrationContext.configure(c), Base.metadata) == []
    engine.dispose()
