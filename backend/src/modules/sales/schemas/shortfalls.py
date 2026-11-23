"""Bodies of the shortfall routes (Sales 07 §5)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.public import Unit
from src.modules.sales.constants import SHORTFALLS_SEARCH_MAX_LENGTH

ShortfallReasonOut = Literal["NO_STOCK", "ONLY_EXPIRED"]


class ShortfallsQuery(PaginationParams):
    """FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=SHORTFALLS_SEARCH_MAX_LENGTH)] = None
    reason: ShortfallReasonOut | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class ResolveShortfallIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID


class ShortfallPostingOut(BaseModel):
    posting_id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date
    confirmed_at: datetime
    pending: Decimal  # item display unit, 3 places
    reason: ShortfallReasonOut


class ShortfallOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: Unit  # display unit
    pending: Decimal  # sum over the postings
    reason: Literal["NO_STOCK", "ONLY_EXPIRED", "MIXED"]  # MIXED when the postings differ
    balance: Decimal  # the item's balance now
    coverable: Decimal  # what a resolution would write off now
    coverable_value: Decimal  # 2 places, at the average cost of the day
    average_cost: Decimal | None  # per display unit, 4 places
    postings: list[ShortfallPostingOut]  # oldest first: the order of the resolution


class ResolutionPostingOut(BaseModel):
    posting_id: uuid.UUID
    code: str
    resolved: Decimal  # display unit
    still_pending: Decimal


class ShortfallsSummaryOut(BaseModel):
    items: int  # items with a pending shortfall
    postings: int  # postings that still have one
    posting_codes: list[str]  # up to 3, oldest first
    oldest_posting_code: str | None
    oldest_confirmed_at: datetime | None
    resolvable_items: int  # items whose coverable > 0 now


class ResolutionOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: Unit
    resolved: Decimal  # total written off now
    total_value: Decimal  # 2 places, at the average cost of the day
    still_pending: Decimal  # 0 when fully resolved; the resolution may be partial (decision 17)
    postings: list[ResolutionPostingOut]  # the ones touched, oldest first
