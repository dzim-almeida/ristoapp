"""Pieces the sections of the dashboard share: the variation against the previous cycle and the revision
note (Dashboard 02 §5; Dashboard 13 reuses them)."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel


class Direction(StrEnum):
    UP = "up"
    DOWN = "down"
    FLAT = "flat"


class NoComparison(StrEnum):
    FIRST_CYCLE = "first_cycle"  # no older closed cycle: "Sem comparação · primeiro ciclo" (decision 87)
    NOT_ADJACENT = "not_adjacent"  # an incomplete closing sits between the two (P4 of Stock-Count 33)
    WITHOUT_VALUE = "without_value"  # losses: an old declaration without a cost in either cycle (decision 104)


class Variation(BaseModel):
    previous: Decimal  # R$ of the previous cycle, 2 places
    change_percent: Decimal | None  # (current - previous) / |previous| x 100, 1 place; None when previous is zero
    difference: Decimal | None  # current - previous, R$; only when previous is zero (decision 4)
    direction: Direction  # of the R$ value


class RevisionNote(BaseModel):
    """The newest revision of the cycle (decision 84)."""

    at: datetime
    reason: str | None
    count: int  # how many revisions the cycle has
