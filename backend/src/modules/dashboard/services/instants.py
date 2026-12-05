"""The instants of a period of operational days (Dashboard 01 §6.1): what the shortcuts send to the
lists of other screens, so a list opens with the population of its card (decision 11)."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from src.modules.dashboard.schemas.period import PeriodOut
from src.modules.dashboard.services.period import Span
from src.modules.stock_count.public import DEFAULT_TIMEZONE, OPERATIONAL_DAY_START_HOUR

_ZONE = ZoneInfo(DEFAULT_TIMEZONE)


def day_start(day: date) -> datetime:
    """The start of an operational day, in UTC: 4 a.m. local."""
    return datetime.combine(day, time(OPERATIONAL_DAY_START_HOUR), tzinfo=_ZONE).astimezone(UTC)


def period_instants(start: date, end: date) -> tuple[datetime, datetime]:
    """[start_at, end_at): from the start of `start` to the start of the day after `end`."""
    return day_start(start), day_start(end + timedelta(days=1))


def period_out(span: Span) -> PeriodOut:
    start_at, end_at = period_instants(span.start, span.end)
    return PeriodOut(
        start=span.start, end=span.end, days=span.days, is_partial=span.is_partial, start_at=start_at, end_at=end_at
    )
