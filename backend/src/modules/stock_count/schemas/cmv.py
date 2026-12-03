"""The CMV of a period of days (Stock-Count 23 §5; count decisions 131 to 135)."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class CmvQuery(BaseModel):
    """Operational days, both ends included."""

    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class CmvSeal(StrEnum):  # count decision 132
    EXACT = "exact"
    PRORATED = "prorated"
    ESTIMATED = "estimated"


class CmvDayStatus(StrEnum):
    EXACT = "exact"  # its window lies whole inside the period
    PRORATED = "prorated"  # its window crosses an end of the period
    ESTIMATED = "estimated"  # after the last complete cut (134)
    NONE = "none"  # before the first complete cut, or no closed window to estimate from


class CmvSpread(StrEnum):  # how the rest of a window was divided (133)
    SALES = "sales"
    EVEN = "even"


class CmvDayOut(BaseModel):
    day: date
    status: CmvDayStatus
    value: Decimal | None  # R$, None when "none"
    known: Decimal | None  # the part with a known day, R$


class CmvWindowOut(BaseModel):
    start: datetime  # the cut that opens it
    end: datetime  # the cut that closes it
    first_day: date
    last_day: date
    total: Decimal
    known: Decimal
    spread: CmvSpread


class CmvPeriodOut(BaseModel):
    start: date
    end: date
    seal: CmvSeal | None  # None: no day with a CMV
    total: Decimal | None
    inexact_days: int
    inexact_value: Decimal
    days_without_cmv: int
    revenue: Decimal | None  # only when whole postings cover every day (135)
    cmv_percent: Decimal | None
    days: list[CmvDayOut]
    windows: list[CmvWindowOut]
