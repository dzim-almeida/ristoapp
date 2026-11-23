"""Bodies of the history, the result and the reversal of a posting (Sales 08 §5)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.modules.sales.constants import (
    POSTINGS_SEARCH_MAX_LENGTH,
    REVERSAL_REASON_MAX_LENGTH,
    REVERSAL_REASON_MIN_LENGTH,
)
from src.modules.sales.schemas.postings import PostingOut


class PostingsSummaryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirmed_from: AwareDatetime | None = None  # inclusive
    confirmed_to: AwareDatetime | None = None  # exclusive


class PostingsQuery(PaginationParams):
    """FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["confirmed", "reversed"] | None = None
    source: Literal["file", "manual"] | None = None
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=POSTINGS_SEARCH_MAX_LENGTH)] = None
    confirmed_from: AwareDatetime | None = None
    confirmed_to: AwareDatetime | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class PostingListOut(BaseModel):
    id: uuid.UUID
    code: str
    status: Literal["confirmed", "reversed"]
    source: Literal["file", "manual"]
    file_format: Literal["csv", "xlsx"] | None  # from the file name; None in manual entry
    products_count: int
    period_start: date
    period_end: date
    confirmed_at: datetime
    created_by_name: str
    revenue_percent: Decimal | None  # coverage; None without revenue
    units_percent: Decimal | None
    items_count: int  # lines of the posting
    items_with_shortfall: int  # items with a pending shortfall now
    reversed_at: datetime | None
    reversed_by_name: str | None


class PostingsSummaryOut(BaseModel):
    month_postings: int  # confirmed (not reversed) postings confirmed in the current UTC month
    last_period_start: date | None  # of the last confirmed posting
    last_period_end: date | None
    consumption_value: Decimal  # confirmed postings in the range (all when absent), with their resolutions
    last_revenue_percent: Decimal | None  # coverage of the last confirmed posting
    open_shortfall_items: int
    open_shortfall_postings: int


class PostingReversalOut(BaseModel):
    reversed_at: datetime
    reversed_by_name: str
    reason: str


class ResolutionLineOut(BaseModel):
    item_id: uuid.UUID
    name: str
    quantity: Decimal  # display unit
    total_value: Decimal  # 2 places
    resolved_by_name: str
    created_at: datetime


class PostingDetailOut(PostingOut):
    reversal: PostingReversalOut | None  # filled when status is "reversed"
    resolutions: list[ResolutionLineOut]  # shortfall resolutions applied to this posting


class ReversalIn(BaseModel):
    """The password goes as typed and is never stripped; its length is checked by the service, so
    an empty or oversized one answers INVALID_PASSWORD like a wrong one (Sales 08 revision 1)."""

    model_config = ConfigDict(extra="forbid")

    password: str = Field(repr=False)
    reason: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=REVERSAL_REASON_MIN_LENGTH, max_length=REVERSAL_REASON_MAX_LENGTH),
    ]
