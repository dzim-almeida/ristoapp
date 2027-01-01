"""What every route of the dashboard shares: the period asked and the references (Dashboard 01 §4.2 and §5)."""

import uuid
from datetime import date
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from src.modules.dashboard.constants import SEARCH_MAX_LENGTH


class PeriodKind(StrEnum):
    LAST_CYCLE = "last_cycle"
    LAST_3_CYCLES = "last_3_cycles"
    CUSTOM = "custom"  # from one complete count to another
    MONTH = "month"
    LAST_3_MONTHS = "last_3_months"
    YEAR = "year"
    OPEN = "open"  # since the last complete count


class PeriodQuery(BaseModel):
    """The same in every route. Without `period`: the last cycle, or the open one when none is complete."""

    model_config = ConfigDict(extra="forbid")

    period: PeriodKind | None = None
    first_count_id: uuid.UUID | None = None  # custom
    last_count_id: uuid.UUID | None = None  # custom
    month: str | None = Field(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")  # month
    year: int | None = Field(None, ge=2000, le=2999)  # year


# Free-text search of the lists (api-contract §4.3): trimmed, blank becomes None
SearchText = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX_LENGTH)] | None,
    AfterValidator(lambda value: value or None),
]


class RefOut(BaseModel):
    id: uuid.UUID
    name: str


class CountRefOut(BaseModel):
    """A complete count: where the screen leads to."""

    id: uuid.UUID
    code: str  # "CT-0021"
    day: date


class IncompleteCountOut(CountRefOut):
    missing_items: int
