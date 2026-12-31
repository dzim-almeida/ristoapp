"""Bodies of the execution routes (Stock-Count 04 §5). No stock quantity, balance or cost here:
those belong to the measurement and the review, which respect the blind count."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.schemas import PaginationParams
from src.modules.stock_count.constants import (
    COUNT_NAME_MAX_LENGTH,
    EXECUTION_ITEMS_MAX,
    INVENTORY_GROUPS_MAX,
    REASON_MAX_LENGTH,
    REASON_MIN_LENGTH,
    TEXT_MAX_LENGTH,
)
from src.modules.stock_count.database.model import ExecutionKind, ExecutionScope, ExecutionStatus, Modality
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut, SearchText


def _blank_to_none(value: str | None) -> str | None:
    return value or None


Instructions = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] | None,
    AfterValidator(_blank_to_none),
]
CountName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=COUNT_NAME_MAX_LENGTH)
]  # decision 188: free text, not unique, no default
Reason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)
]
SELECTION_FIELDS = {"item_groups": "item_group_ids", "items": "item_ids"}


class SelectionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: Literal["all", "item_groups", "items"]  # remodeling decision 186 and D4: no categories, no count groups
    item_group_ids: Annotated[list[uuid.UUID], Field(min_length=1)] | None = None
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None

    @model_validator(mode="after")
    def only_the_scope_field(self) -> "SelectionBody":
        wanted = SELECTION_FIELDS.get(self.scope)
        for field in SELECTION_FIELDS.values():
            if (getattr(self, field) is not None) != (field == wanted):
                raise ValueError(f"scope {self.scope} takes {wanted or 'no selection'}")
        if self.item_group_ids is not None and len(set(self.item_group_ids)) != len(self.item_group_ids):
            raise ValueError("item_group_ids must not repeat")
        return self


class CardResponsibleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_group_id: uuid.UUID
    responsible_id: uuid.UUID


class CreateExecutionRequest(SelectionBody):
    name: CountName
    responsible_id: uuid.UUID | None = None  # admin only; default: the caller
    modality: Modality | None = None  # admin only; default: blind
    instructions: Instructions = None
    # The responsible of each card by item group (decision 199); a card without an entry keeps the count's
    cards: Annotated[list[CardResponsibleIn], Field(max_length=INVENTORY_GROUPS_MAX)] | None = None
    start: bool = False  # create and start in one transaction


class AssignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    responsible_id: uuid.UUID


class AssignCardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    responsible_id: uuid.UUID  # the admin assumes with his own id (decision 196)


class CancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason


class FinalizeRequest(BaseModel):
    """The optional body of the finalization."""

    model_config = ConfigDict(extra="forbid")

    last_sales_day: date | None = None  # closings only; None keeps what is there (decisions 209 and 211)


class SalesDayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_sales_day: date


class SalesDayOut(BaseModel):
    """The last day of sales a closing includes (sales decisions 205 to 211). Admin only."""

    suggested: date | None  # by the latest measurement; None before any
    confirmed: date | None  # None: no CMV % (209)
    earliest: date  # the limits of decision 208
    latest: date
    spans_days: bool  # the measurements lead to different suggestions


class ExecutionOrigin(StrEnum):
    ROUTINE = "routine"
    AD_HOC = "ad_hoc"
    CORRECTION = "correction"


class ExecutionSort(StrEnum):
    CREATED_DESC = "-created_at"
    CREATED = "created_at"
    SCHEDULED_DESC = "-scheduled_for"


class ListExecutionsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: ExecutionStatus | None = None
    scope: ExecutionScope | None = None
    kind: ExecutionKind | None = None
    routine_id: uuid.UUID | None = None
    responsible_id: uuid.UUID | None = None
    date_from: date | None = None  # expected date of the routine, or the local day of creation
    date_to: date | None = None
    origin: ExecutionOrigin | None = None
    search: SearchText = None  # code, name, routine name, group name or item name
    sort: ExecutionSort = ExecutionSort.CREATED_DESC


class ProgressOut(BaseModel):
    total: int
    counted: int
    pending: int
    excluded: int


class ExecutionListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str | None  # null for counts created before Stock-Count 49 and for routine occurrences
    display_name: str  # the name, else the code (ADR-004 §2.5)
    scope: str
    kind: ExecutionKind
    origin: ExecutionOrigin
    status: str
    modality: str
    routine: RefOut | None
    scheduled_for: date | None
    responsible: RefOut
    progress: ProgressOut
    moved_count: int  # live rounds moved during the count
    day_cancelled: bool
    created_at: datetime
    started_at: datetime | None
    submitted_at: datetime | None
    cut_at: datetime | None  # the first finalization (remodeling decision 204)
    validated_at: datetime | None
    cancelled_at: datetime | None
    completeness: str | None  # complete | partial, once validated (count decision 115)
    missing_items: int | None
    reversed_at: datetime | None  # "Estornada": the count stays completed (Stock-Count 17)
    corrects: CodeRefOut | None
    corrected_by: CodeRefOut | None
    accuracy: Decimal | None  # %, 2 places, from awaiting validation on (Stock-Count 06)
    closing: CodeRefOut | None  # the closing a late count completes (Stock-Count 29)
    closing_missing_items: int | None  # closings only, once validated: items still unmeasured


class GroupProgressOut(BaseModel):
    id: uuid.UUID  # the frozen group of the execution
    name: str
    position: int
    total: int
    counted: int
    excluded: int
    responsible: RefOut | None  # null on cards frozen before Stock-Count 49 (decision 201)
    submitted_at: datetime | None  # written by the card submission (Stock-Count 50)
    submitted_by_name: str | None


class CardOut(BaseModel):
    """A card as the cook sees it (decisions 190 and 192): progress counts only, no value."""

    id: uuid.UUID
    name: str
    position: int
    total: int
    counted: int
    excluded: int
    submitted_at: datetime | None
    submitted_by_name: str | None


class CookExecutionListOut(BaseModel):
    """A count in the cook's list: no responsible of the count, no routine, no accuracy, no other card."""

    id: uuid.UUID
    code: str
    name: str | None
    display_name: str
    status: str
    started_at: datetime | None
    cards: list[CardOut]  # only the caller's cards, in the frozen order


class CookExecutionOut(CookExecutionListOut):
    instructions: str | None


class OverlapOut(BaseModel):
    execution: CodeRefOut
    item_count: int


class ExecutionOut(ExecutionListOut):
    timezone: str
    instructions: str | None
    created_by_name: str
    validated_by_name: str | None
    cancelled_by_name: str | None
    cancel_reason: str | None
    reversed_by_name: str | None
    reversal_reason: str | None
    last_saved_at: datetime | None
    groups: list[GroupProgressOut]
    overlaps: list[OverlapOut]
    sales_day: SalesDayOut | None  # closings only, admin only, while the sales are read (sales decision 227)


class PreviewGroupOut(BaseModel):
    id: uuid.UUID  # the item group (the card the opening will create)
    name: str
    item_count: int
    responsible: RefOut  # the default: the caller (decision 199)


class PreviewOut(BaseModel):
    item_count: int
    skipped_inactive: int
    groups: list[PreviewGroupOut]
    too_large: bool
    closing: bool  # the selection covers every countable item: the count will be a closing
