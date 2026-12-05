"""The declared losses seen by the count (Stock-Count 27 §5; count decisions 105 to 107 and 138)."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.public import LossCause, Unit
from src.modules.stock_count.schemas.common import CodeRefOut, SearchText


class LossSituation(StrEnum):
    OPEN = "open"  # the window of the item is still open
    COUNTED = "counted"  # a validated count explained it
    EXCEEDS = "exceeds"  # counted, and the losses of that item in that window are larger than what left (decision 107)
    CANCELLED = "cancelled"


class ListDeclaredLossesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: SearchText = None  # part of the item name
    item_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None
    cause: LossCause | None = None
    occurred_from: AwareDatetime | None = None  # inclusive
    occurred_to: AwareDatetime | None = None  # exclusive

    @model_validator(mode="after")
    def ordered(self) -> "ListDeclaredLossesQuery":
        if self.occurred_from and self.occurred_to and self.occurred_from >= self.occurred_to:
            raise ValueError("occurred_to must be after occurred_from")
        return self


class LossItemViewOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit
    category_name: str


class DeclaredLossViewOut(BaseModel):
    id: uuid.UUID
    item: LossItemViewOut
    quantity: Decimal  # as typed, 3 places
    unit: Unit
    cause: LossCause
    occurred_at: datetime
    notes: str | None
    actor_id: uuid.UUID
    actor_name: str
    from_device: bool
    reference: CodeRefOut | None  # the order cancelled with a loss
    created_at: datetime
    can_edit: bool
    situation: LossSituation
    count: CodeRefOut | None  # the count that explained it; None when open or cancelled
    cancelled_at: datetime | None
    cancelled_by_name: str | None


class DeclaredLossViewAdminOut(DeclaredLossViewOut):
    """Only the admin sees R$ (decision 138): the stockist's schema has no such field."""

    estimated_value: Decimal | None


class LossActorOut(BaseModel):
    id: uuid.UUID
    name: str


class LossesSummaryOut(BaseModel):
    since: datetime | None  # cut of the last validated count, not reversed; None = never counted
    open_count: int  # losses not cancelled after `since`
    open_items: int  # distinct items among them
    top_cause: LossCause | None  # most frequent cause in the current month, local time
    month: str  # "2026-11": the month of top_cause
    exceeding_count: int  # items of the last validated count whose losses are larger than what left
    last_count: CodeRefOut | None
    actors: list[LossActorOut]  # the people filter


class LossesSummaryAdminOut(LossesSummaryOut):
    open_value: Decimal  # sum of the estimated values of the open ones; a loss without a cost counts zero
