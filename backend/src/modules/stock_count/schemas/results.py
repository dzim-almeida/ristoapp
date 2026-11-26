"""Bodies of the review, recount, validation and correction routes (Stock-Count 06 §5).

The stockist's result is another schema, without any money field (decision 13, D9): the server
omits the values, as the blind count omits the balance.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from src.core.schemas import PaginationParams
from src.modules.stock_count.constants import EXECUTION_ITEMS_MAX, REASON_MAX_LENGTH, REASON_MIN_LENGTH
from src.modules.stock_count.database.model import CauseCode, Modality
from src.modules.stock_count.schemas.common import RefOut, SearchText
from src.modules.stock_count.schemas.executions import Instructions
from src.modules.stock_count.schemas.items import MeasurementOut


class RecountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]
    responsible_id: uuid.UUID | None = None  # default: the execution's responsible


class CauseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID  # the count item
    cause: CauseCode


class ValidateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    accepted_moved_item_ids: list[uuid.UUID] = []
    causes: Annotated[list[CauseIn], Field(max_length=EXECUTION_ITEMS_MAX)] = []


class CorrectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Count items of the original; default: every one not excluded
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None
    responsible_id: uuid.UUID | None = None
    modality: Modality | None = None
    instructions: Instructions = None
    start: bool = False


class ResultQuery(PaginationParams):
    """Order: the frozen position."""

    model_config = ConfigDict(extra="forbid")

    group_id: uuid.UUID | None = None
    divergence: Literal["all", "shortage", "surplus", "zero", "moved", "no_cost"] = "all"
    search: SearchText = None


class ResultItemInfoOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category: str
    kind: str
    unit: str


class ResultItemReadOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ResultItemInfoOut
    groups: list[RefOut]
    expected: Decimal  # display unit, 3 places
    physical: Decimal
    difference: Decimal  # signed
    percent: Decimal | None  # 2 places; None when nothing was expected
    moved_during_count: bool
    round_number: int
    recount_count: int
    cause: str | None


class ResultItemOut(ResultItemReadOut):
    estimated_value: Decimal | None  # R$, 2 places, signed; None without cost
    cost_missing: bool


class ResultSummaryReadOut(BaseModel):
    items_total: int
    items_counted: int
    items_excluded: int
    items_with_difference: int
    shortage_count: int
    surplus_count: int
    accuracy: Decimal | None  # %, 2 places; None without counted items
    moved_items: int


class ResultSummaryOut(ResultSummaryReadOut):
    shortage_value: Decimal  # R$, signed
    surplus_value: Decimal
    net_value: Decimal
    items_without_cost: int


class RoundOut(BaseModel):
    number: int
    kind: str
    status: str
    reference_balance: Decimal  # display unit, 3 places
    reference_taken_at: datetime
    moved_during_count: bool
    requested_by_name: str | None
    request_reason: str | None
    started_at: datetime
    submitted_at: datetime | None
    measurements: list[MeasurementOut]


class EventOut(BaseModel):
    id: uuid.UUID
    event_type: str
    item: RefOut | None
    actor_name: str
    reason: str | None
    details: dict | None
    created_at: datetime
