"""cards, card inventory, coin ledger and pack openings"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


UUID = postgresql.UUID(as_uuid=True)
TABLES = ("cards", "card_inventory", "wallet_ledger", "pack_openings")


def _owner(**kw: bool) -> sa.Column[object]:
    return sa.Column("progress_id", UUID, sa.ForeignKey("player_progress.id"), **kw)


def _now(name: str) -> sa.Column[object]:
    return sa.Column(
        name, sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def _text(name: str, size: int | None = None) -> sa.Column[object]:
    return sa.Column(name, sa.String(size), nullable=False)


def _int(name: str, **kw: object) -> sa.Column[object]:
    return sa.Column(name, sa.Integer(), nullable=False, **kw)  # type: ignore[arg-type]


def upgrade() -> None:
    op.create_table(
        "cards",
        sa.Column("card_id", sa.String(), primary_key=True),
        sa.Column("player_id", sa.Integer(), sa.ForeignKey("players.player_id"), nullable=False),
        _text("display_name"),
        _text("position", 2),
        sa.Column("team_at_edition", sa.Integer(), sa.ForeignKey("clubs.club_id")),
        _text("card_series", 12),
        sa.Column("season_year", sa.Integer()),
        _int("overall_rating"),
        _text("rating_source", 16),
        _text("rating_formula_version", 8),
        _text("source_reference"),
        _text("rarity", 10),
        _text("artwork_key"),
        sa.Column("attributes", postgresql.JSONB(), nullable=False),
        sa.Column("inputs", postgresql.JSONB(), nullable=False),
    )
    op.create_index("ix_cards_player_id", "cards", ["player_id"])
    op.create_table(
        "card_inventory",
        _owner(primary_key=True),
        sa.Column("card_id", sa.String(), sa.ForeignKey("cards.card_id"), primary_key=True),
        _int("quantity", server_default="1"),
        _text("source", 16),
        _int("level", server_default="0"),
        _now("acquired_at"),
        sa.CheckConstraint("quantity >= 1", name="ck_inventory_quantity"),
        sa.CheckConstraint("level BETWEEN 0 AND 3", name="ck_inventory_level"),
    )
    op.create_table(
        "wallet_ledger",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        _owner(nullable=False),
        _int("amount"),
        _text("reason", 16),
        _text("ref", 64),
        sa.Column("day", sa.Date(), nullable=False),
        _now("created_at"),
        sa.UniqueConstraint("progress_id", "reason", "ref", name="uq_wallet_ref"),
    )
    op.create_index("ix_wallet_progress_day", "wallet_ledger", ["progress_id", "day"])
    op.create_table(
        "pack_openings",
        _owner(primary_key=True),
        sa.Column("idem_key", sa.String(64), primary_key=True),
        _text("pack", 16),
        sa.Column("card_ids", postgresql.JSONB(), nullable=False),
        _now("created_at"),
    )
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_table(table)
