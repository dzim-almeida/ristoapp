"""Bodies of the history, the result and the reversal of a posting (Sales 08 §5)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.modules.sales.constants import (
    PERIOD_OVERLAPS_SHOWN,
    POSTINGS_SEARCH_MAX_LENGTH,
    REVERSAL_REASON_MAX_LENGTH,
    REVERSAL_REASON_MIN_LENGTH,
)
from src.modules.sales.schemas.postings import OverlapOut, PostingOut


class PostingsSummaryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sales_from: date | None = None  # inclusive: a posting with some day in the range (Sales 39)
    sales_to: date | None = None  # inclusive
    confirmed_from: AwareDatetime | None = None  # inclusive
    confirmed_to: AwareDatetime | None = None  # exclusive


class PostingsQuery(PaginationParams):
    """FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["confirmed", "reversed"] | None = None
    source: Literal["file", "manual"] | None = None
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=POSTINGS_SEARCH_MAX_LENGTH)] = None
    sales_from: date | None = None  # as in PostingsSummaryQuery
    sales_to: date | None = None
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
    reversed_at: datetime | None
    reversed_by_name: str | None
    total_revenue: Decimal | None  # None = the posting has no value
    value_pending: bool  # products without value nobody confirmed yet (Sales 31)


class PostingsSummaryOut(BaseModel):
    month_postings: int  # confirmed (not reversed) postings confirmed in the current operational month
    last_period_start: date | None  # of the last confirmed posting
    last_period_end: date | None
    consumption_value: Decimal  # expected by the confirmed postings in the range (all when absent)
    last_revenue_percent: Decimal | None  # coverage of the last confirmed posting
    # The cards of one range of sales days, all over its confirmed postings (Sales 39; decision 262)
    postings: int
    total_revenue: Decimal | None  # None when no posting has revenue
    covered_percent: Decimal | None  # covered / total, over the ones with revenue
    postings_without_value: int
    postings_value_pending: int  # their revenue is in total_revenue, still to be confirmed


class PostingReversalOut(BaseModel):
    reversed_at: datetime
    reversed_by_name: str
    reason: str


class OverlapConfirmationRequest(BaseModel):
    """The postings with days in common the admin declares to be other sales (decision 217)."""

    model_config = ConfigDict(extra="forbid")

    posting_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=PERIOD_OVERLAPS_SHOWN)]


class PostingDetailOut(PostingOut):
    reversal: PostingReversalOut | None  # filled when status is "reversed"
    pending_overlaps: list[OverlapOut]  # pairs not declared yet, newest first, up to PERIOD_OVERLAPS_SHOWN
    pending_overlaps_total: int
    missing_value_products: int
    value_pending: bool
    value_confirmed_at: datetime | None
    value_confirmed_by_name: str | None


class ReversalIn(BaseModel):
    """Only the justification: cancelling never touches the stock (write-off decision 59)."""

    model_config = ConfigDict(extra="forbid")

    reason: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=REVERSAL_REASON_MIN_LENGTH, max_length=REVERSAL_REASON_MAX_LENGTH),
    ]
