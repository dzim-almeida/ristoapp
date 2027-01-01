"""The only clock of the module (Dashboard 01 §6.6). Tests move it by patching now_utc; callers use
clock.<name>, never an imported copy."""

from datetime import UTC, date, datetime

from src.modules.stock_count.public import operational_day


def now_utc() -> datetime:
    return datetime.now(UTC)


def today() -> date:
    """The operational day of now, as the counts read it."""
    return operational_day(now_utc())
