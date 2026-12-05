"""The day a count closes (Stock-Count 31; dashboard decisions 63 to 67). Pure functions.

Whoever submits a count declares the last day it stands for: the operational day of the cut or the
one before. Nothing is suggested (decision 67). A count submitted before the column existed stands
for the operational day of its cut. Every read of the day goes through `closing_day_of`.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Protocol, TypeVar
from zoneinfo import ZoneInfo

from src.modules.stock_count.constants import DEFAULT_TIMEZONE, OPERATIONAL_DAY_START_HOUR

_ZONE = ZoneInfo(DEFAULT_TIMEZONE)  # count decision 9
_SHIFT = timedelta(hours=OPERATIONAL_DAY_START_HOUR)


def operational_day(moment: datetime) -> date:
    """The day from 4 a.m. to 4 a.m., local (count decision 131)."""
    return (moment.astimezone(_ZONE) - _SHIFT).date()


class _HasDay(Protocol):
    @property
    def cut(self) -> datetime | None: ...

    @property
    def closing_day(self) -> date | None: ...


def closing_day_of(execution: _HasDay) -> date:
    """The declared day, or the operational day of the cut of a count from before the column."""
    if execution.closing_day is not None:
        return execution.closing_day
    assert execution.cut is not None, "a count without a cut closes no day"
    return operational_day(execution.cut)


@dataclass(frozen=True, slots=True)
class DayChoices:
    previous: date  # counted before opening
    same: date  # counted after closing

    def __contains__(self, day: object) -> bool:
        return day in (self.previous, self.same)


def closing_day_choices(moment: datetime) -> DayChoices:
    """The operational day of the moment and the one before, none of them marked."""
    same = operational_day(moment)
    return DayChoices(previous=same - timedelta(days=1), same=same)


class _Cut(Protocol):
    @property
    def cut_at(self) -> datetime: ...

    @property
    def closing_day(self) -> date: ...  # effective


@dataclass(frozen=True, slots=True)
class Cut:
    cut_at: datetime
    closing_day: date  # effective


C = TypeVar("C", bound=_Cut)


def keep_last_cut_per_day(cuts: Iterable[C]) -> list[C]:
    """In order of instant, with strictly growing days (D5): a later cut drops the earlier ones that
    close the same day or a later one."""
    kept: list[C] = []
    for cut in sorted(cuts, key=lambda cut: cut.cut_at):
        while kept and kept[-1].closing_day >= cut.closing_day:
            kept.pop()
        kept.append(cut)
    return kept
