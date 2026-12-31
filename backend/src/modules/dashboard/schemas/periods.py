"""The options of the period field and the period chosen (Dashboard 01 §5)."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel

from src.modules.dashboard.schemas.common import CountRefOut, IncompleteCountOut, PeriodKind


class PeriodStage(StrEnum):
    CLOSED = "closed"  # at least one complete cycle
    EMPTY = "empty"  # the choice has no complete cycle ("Nenhum ciclo completo em outubro.")
    OPEN = "open"  # since the last complete count until today
    FIRST_COUNT = "first_count"  # open, and the company has a single complete count
    NO_COUNT = "no_count"  # no complete count: since the start of the use until today


class ExcludedRunOut(BaseModel):
    """Consecutive cycles left out of every number: the ones around a count with items not measured."""

    cycles: int
    start_day: date
    end_day: date
    counts: list[IncompleteCountOut]


class PeriodOut(BaseModel):
    period: PeriodKind
    stage: PeriodStage
    first_month: str | None  # "2026-09"; month kinds only
    last_month: str | None  # equal to first_month in "month"
    year: int | None
    start_day: date | None  # of the first count; None in no_count and empty
    end_day: date | None  # of the last count, or today when open; None in empty
    cycles: int
    first_count: CountRefOut | None
    last_count: CountRefOut | None  # the one of "Estoque contado"
    excluded: list[ExcludedRunOut]


class CyclesOptionOut(BaseModel):
    cycles: int  # 1 to 3
    start_day: date
    end_day: date


class MonthOptionOut(BaseModel):
    month: str
    cycles: int
    excluded_cycles: int


class MonthsRangeOut(BaseModel):
    first_month: str
    last_month: str
    cycles: int


class YearOptionOut(BaseModel):
    year: int
    cycles: int


class CountOptionOut(CountRefOut):
    complete: bool
    closes_cycle: bool  # the cycle that ends in it is complete: the screen counts the cycles of "Personalizado"


class PeriodsOut(BaseModel):
    selected: PeriodOut
    last_cycle: CyclesOptionOut | None
    last_3_cycles: CyclesOptionOut | None
    months: list[MonthOptionOut]  # with some cycle, newest first
    last_3_months: MonthsRangeOut | None
    years: list[YearOptionOut]  # newest first
    open_since: date | None  # day of the last complete count
    counts: list[CountOptionOut]  # newest first
