"""Local days and months as UTC instants (Purchasing 12 §6.1), without database.

The database compares instants (`timestamptz`), so the time zone of its session never changes a result
(`_shared/2026-12-16-datetime-offset-follows-db-session-timezone`)."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def _midnight(day: date, timezone: str) -> datetime:
    return datetime.combine(day, time.min, tzinfo=ZoneInfo(timezone)).astimezone(UTC)


def day_range(date_from: date | None, date_to: date | None, timezone: str) -> tuple[datetime | None, datetime | None]:
    """[date_from 00:00 local, date_to + 1 day 00:00 local) as UTC instants; None stays open."""
    start = _midnight(date_from, timezone) if date_from is not None else None
    end = _midnight(date_to + timedelta(days=1), timezone) if date_to is not None else None
    return start, end


def month_range(now: datetime, timezone: str) -> tuple[date, datetime, datetime]:
    """The first day of the local month of `now` and [its 00:00 local, next month's 00:00 local) in UTC."""
    first = now.astimezone(ZoneInfo(timezone)).date().replace(day=1)
    following = date(first.year + 1, 1, 1) if first.month == 12 else date(first.year, first.month + 1, 1)
    return first, _midnight(first, timezone), _midnight(following, timezone)
