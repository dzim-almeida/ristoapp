"""The only clock of the module and the day it counts by (Sales 33; decision 250).

Tests move the module by patching now_utc; callers use clock.<name>, never an imported copy.
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from src.modules.sales.constants import OPERATIONAL_DAY_START_HOUR, SALES_TIMEZONE

_ZONE = ZoneInfo(SALES_TIMEZONE)


def now_utc() -> datetime:
    return datetime.now(UTC)


def operational_day(moment: datetime) -> date:
    """The day from 4 a.m. to 4 a.m. in São Paulo, as the stock count reads it (count decision 131)."""
    return (moment.astimezone(_ZONE) - timedelta(hours=OPERATIONAL_DAY_START_HOUR)).date()


def operational_today() -> date:
    return operational_day(now_utc())


def day_start(day: date) -> datetime:
    """The instant, in UTC, when an operational day begins."""
    return datetime.combine(day, time(OPERATIONAL_DAY_START_HOUR), _ZONE).astimezone(UTC)


def local_date(moment: datetime) -> date:
    """The calendar day in São Paulo, for the texts."""
    return moment.astimezone(_ZONE).date()
