import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DataImport(Base):
    __tablename__ = "data_imports"
    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str]
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    row_count: Mapped[int]


class Club(Base):
    __tablename__ = "clubs"
    club_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str]
    league: Mapped[str | None] = mapped_column(String(4))  # null: seen only in transfers


class Player(Base):
    __tablename__ = "players"
    player_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)  # the dataset's
    display_name: Mapped[str]
    first_name: Mapped[str | None]
    last_name: Mapped[str | None]
    position: Mapped[str] = mapped_column(String(2))
    birth_date: Mapped[date | None] = mapped_column(Date)
    nationality: Mapped[str | None]
    national_team_caps: Mapped[int | None]
    national_team_goals: Mapped[int | None]
    height_cm: Mapped[int | None]
    peak_value_eur: Mapped[int | None]
    first_season: Mapped[int]
    last_season: Mapped[int]


class SeasonStats(Base):
    """One player, season and club in the top five leagues. A season is its starting year."""

    __tablename__ = "season_stats"
    __table_args__ = (CheckConstraint("appearances > 0 AND goals >= 0 AND assists >= 0"),)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    season: Mapped[int] = mapped_column(primary_key=True)
    club_id: Mapped[int] = mapped_column(ForeignKey("clubs.club_id"), primary_key=True, index=True)
    league: Mapped[str] = mapped_column(String(4), primary_key=True)
    appearances: Mapped[int]
    goals: Mapped[int]
    assists: Mapped[int]
    minutes: Mapped[int]
    shirt_number: Mapped[int | None]


class Transfer(Base):
    __tablename__ = "transfers"
    player_id: Mapped[int] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    transfer_date: Mapped[date] = mapped_column(Date, primary_key=True)
    from_club_id: Mapped[int] = mapped_column(ForeignKey("clubs.club_id"), primary_key=True)
    to_club_id: Mapped[int] = mapped_column(ForeignKey("clubs.club_id"), primary_key=True)
    fee_eur: Mapped[int | None]


class PlayerFame(Base):
    """Loaded from backend/fame/fame.csv."""

    __tablename__ = "player_fame"
    player_id: Mapped[int] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    fame_score: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    tier: Mapped[str] = mapped_column(String(6))


class PlayerPhoto(Base):
    """Loaded from backend/photos/photos.csv. A link and its credit; no image is stored."""

    __tablename__ = "player_photos"
    player_id: Mapped[int] = mapped_column(ForeignKey("players.player_id"), primary_key=True)
    url: Mapped[str]
    author: Mapped[str]
    license: Mapped[str]
    page_url: Mapped[str]


# Game tables. Player IDs in them have no foreign key: a data reload never touches play history.


class GameSession(Base):
    __tablename__ = "game_sessions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    mode: Mapped[str]
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Question(Base):
    __tablename__ = "questions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("game_sessions.id"), index=True)
    mode: Mapped[str]
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)  # holds the answer: never sent as is
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserAnswer(Base):
    __tablename__ = "user_answers"
    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("questions.id"), index=True)
    submitted: Mapped[str]
    player_id: Mapped[str | None]
    result: Mapped[str]
    points: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class UserStats(Base):
    __tablename__ = "user_stats"
    session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("game_sessions.id"), primary_key=True)
    score: Mapped[int]
    streak: Mapped[int]
    best_streak: Mapped[int]
    correct: Mapped[int]
    attempts: Mapped[int]


class DailyPuzzle(Base):
    """One New York date's rounds, the same for every player. Holds answers."""

    __tablename__ = "daily_puzzles"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
