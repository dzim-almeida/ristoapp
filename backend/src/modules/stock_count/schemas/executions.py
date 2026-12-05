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
    EXECUTION_ITEMS_MAX,
    REASON_MAX_LENGTH,
    REASON_MIN_LENGTH,
    TEXT_MAX_LENGTH,
)
from src.modules.stock_count.database.model import ExecutionScope, ExecutionStatus, Modality
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut, SearchText


def _blank_to_none(value: str | None) -> str | None:
    return value or None


Instructions = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] | None,
    AfterValidator(_blank_to_none),
]
Reason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)
]
SELECTION_FIELDS = {"categories": "category_ids", "groups": "group_ids", "items": "item_ids"}


class SelectionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scope: Literal["all", "categories", "groups", "items"]
    category_ids: Annotated[list[uuid.UUID], Field(min_length=1)] | None = None
    group_ids: Annotated[list[uuid.UUID], Field(min_length=1)] | None = None
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None

    @model_validator(mode="after")
    def only_the_scope_field(self) -> "SelectionBody":
        wanted = SELECTION_FIELDS.get(self.scope)
        for field in SELECTION_FIELDS.values():
            if (getattr(self, field) is not None) != (field == wanted):
                raise ValueError(f"scope {self.scope} takes {wanted or 'no selection'}")
        return self


class CreateExecutionRequest(SelectionBody):
    responsible_id: uuid.UUID | None = None  # admin only; default: the caller
    modality: Modality | None = None  # admin only; default: blind
    instructions: Instructions = None
    start: bool = False  # create and start in one transaction


class OccurrenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduled_for: date
    responsible_id: uuid.UUID | None = None  # admin only; default: the routine's responsible


class OccurrenceCancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scheduled_for: date
    reason: Reason


class AssignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    responsible_id: uuid.UUID


class CancelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason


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
    routine_id: uuid.UUID | None = None
    responsible_id: uuid.UUID | None = None
    date_from: date | None = None  # expected date of the routine, or the local day of creation
    date_to: date | None = None
    origin: ExecutionOrigin | None = None
    search: SearchText = None  # code, routine name, group name or item name
    sort: ExecutionSort = ExecutionSort.CREATED_DESC


class ProgressOut(BaseModel):
    total: int
    counted: int
    pending: int
    excluded: int


class ExecutionListOut(BaseModel):
    id: uuid.UUID
    code: str
    scope: str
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
    cut_at: datetime | None  # the first submission (count decision 119)
    validated_at: datetime | None
    cancelled_at: datetime | None
    completeness: str | None  # complete | partial, once validated (count decision 115)
    missing_items: int | None
    reversed_at: datetime | None  # "Estornada": the count stays completed (Stock-Count 17)
    corrects: CodeRefOut | None
    corrected_by: CodeRefOut | None
    accuracy: Decimal | None  # %, 2 places, from awaiting validation on (Stock-Count 06)


class GroupProgressOut(BaseModel):
    id: uuid.UUID  # the frozen group of the execution
    name: str
    position: int
    total: int
    counted: int
    excluded: int


class OverlapOut(BaseModel):
    execution: CodeRefOut
    item_count: int


class SubmitRequest(BaseModel):
    """The first submission declares the day the count closes (Stock-Count 31)."""

    model_config = ConfigDict(extra="forbid")

    closing_day: date | None = None


class ClosingDayChoices(BaseModel):
    """The two days a count may close, none of them marked (dashboard decision 67)."""

    previous: date  # counted before opening
    same: date  # counted after closing


class ExecutionOut(ExecutionListOut):
    closing_day: date | None  # effective day once submitted; None before the first submission
    # In progress before the first submission (from now), or awaiting validation (from the cut)
    closing_day_choices: ClosingDayChoices | None
    covers_all_items: bool  # the execution has every countable item
    period_start: date | None  # covering every item, the day after the previous complete count closes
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


class PreviewGroupOut(BaseModel):
    id: uuid.UUID
    name: str
    item_count: int


class PreviewOut(BaseModel):
    item_count: int
    skipped_inactive: int
    groups: list[PreviewGroupOut]
    too_large: bool
