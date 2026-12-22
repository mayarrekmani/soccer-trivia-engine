"""The daily puzzle date: one puzzle per New York calendar date."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

NEW_YORK = ZoneInfo("America/New_York")


def puzzle_date(now: datetime) -> date:
    return now.astimezone(NEW_YORK).date()


def seconds_to_next(now: datetime) -> int:
    midnight = datetime.combine(puzzle_date(now) + timedelta(days=1), datetime.min.time(), NEW_YORK)
    return int(midnight.timestamp() - now.timestamp())  # timestamps: correct across DST
