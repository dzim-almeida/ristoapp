"""DTOs of the production orders (Production 01 §5). Validation messages are shown to the end
user (422 error.details), hence PT-BR."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_core import InitErrorDetails, PydanticCustomError

from src.core.schemas import PaginationParams
from src.core.validators import DecimalText
from src.modules.inventory.public import ItemKind, Unit
from src.modules.production.constants import (
    JUSTIFICATION_MAX_LENGTH,
    JUSTIFICATION_MIN_LENGTH,
    SEARCH_MAX_LENGTH,
    SELECTION_MAX,
)
from src.modules.production.database.model import CancelKind, LossCategory, OrderStatus

OrderQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]


# --- requests ---------------------------------------------------------------------------------


class OrderLineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipe_id: uuid.UUID
    quantity: OrderQuantity  # desired volume in the recipe's unit of control (decision 12)


class OrderSelectionRequest(BaseModel):
    """Body of the preview and of the opening: several sub-recipes at once (decision 2)."""

    model_config = ConfigDict(extra="forbid")

    lines: list[OrderLineRequest] = Field(min_length=1, max_length=SELECTION_MAX)


class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_quantity: OrderQuantity  # real yield in the order's unit of control (decision 14)


def strip_text(value: object) -> object:
    """Trim a required text; the length rules count what is left (as the inventory's)."""
    return value.strip() if isinstance(value, str) else value


Justification = Annotated[
    str,
    BeforeValidator(strip_text),
    StringConstraints(min_length=JUSTIFICATION_MIN_LENGTH, max_length=JUSTIFICATION_MAX_LENGTH),
]


class UnusedCancellationRequest(BaseModel):
    """Cancelled before the items left the pantry: the reservation is released (decision 15)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["unused"]
    justification: Justification


class LossCancellationRequest(BaseModel):
    """The items were used and lost: they leave as a loss, never back to the shelf (decision 16)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["loss"]
    category: LossCategory
    justification: Justification


CancellationRequest = Annotated[UnusedCancellationRequest | LossCancellationRequest, Field(discriminator="kind")]


# --- responses --------------------------------------------------------------------------------


class StockStatus(StrEnum):
    AVAILABLE = "available"  # free (or balance) covers the requirement
    PARTIAL = "partial"  # covers at least half of it
    MISSING = "missing"  # covers less than half


class OrderItemRefOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit  # the item's display unit
    kind: ItemKind
    is_active: bool


class RecipeRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "REC-001"
    name: str
    category_name: str


class PreviewItemOut(BaseModel):
    item: OrderItemRefOut
    required_quantity: Decimal  # display unit, 3 places
    free_quantity: Decimal  # display unit, 3 places; below zero when a loss cut into a reservation
    status: StockStatus  # of the consolidated requirement of the item


class PreviewOrderOut(BaseModel):
    recipe: RecipeRefOut
    unit: Unit  # unit of control: kg, l or un
    quantity: Decimal  # as sent, 3 places
    recipe_yield_quantity: Decimal  # yield of the recipe card, 3 places ("Rendimento da Ficha")
    items: list[PreviewItemOut]  # this order's own requirements, by recipe position
    status: StockStatus  # worst status among its items: the card's badge (decision 33)


class OrderPreviewOut(BaseModel):
    orders: list[PreviewOrderOut]  # in the order sent
    items: list[PreviewItemOut]  # consolidated over the selection, by item name (decision 10)
    can_open: bool  # every consolidated item is available


class CreatedOrderOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-085"
    recipe: RecipeRefOut


class ClosedOrderOut(BaseModel):
    """Summary of a closing; the screen reloads the detail (Production 03)."""

    id: uuid.UUID
    code: str
    status: OrderStatus
    cancel_kind: CancelKind | None
    actual_quantity: Decimal | None  # unit of control, 3 places
    yield_variance_percent: Decimal | None  # 2 places


# --- reads (Production 03) --------------------------------------------------------------------


def _period_error(title: str, field: str) -> ValidationError:
    # On the field, as MovementPeriod does in the inventory
    error = InitErrorDetails(
        type=PydanticCustomError("value_error", "O fim do período deve ser depois do início."),
        loc=(field,),
        input=None,
    )
    return ValidationError.from_exception_data(title, [error])


class OrdersQuery(PaginationParams):
    """Filters of GET /orders. FastAPI takes a single query model, so it carries the page too.
    The period is of the opening (created_at): created_from inclusive, created_to exclusive, both
    with a time zone, either one optional."""

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX_LENGTH)] = None
    status: OrderStatus | None = None
    category_id: uuid.UUID | None = None  # recipe category, the current one of the recipe
    created_from: AwareDatetime | None = None
    created_to: AwareDatetime | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.created_from and self.created_to and self.created_to <= self.created_from:
            raise _period_error(type(self).__name__, "created_to")
        return self


class OrdersSummaryQuery(BaseModel):
    """day_from inclusive, day_to exclusive, both with a time zone: the browser's day (F13)."""

    model_config = ConfigDict(extra="forbid")

    day_from: AwareDatetime
    day_to: AwareDatetime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.day_to <= self.day_from:
            raise _period_error(type(self).__name__, "day_to")
        return self


class OrderListOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-084"
    created_at: datetime
    recipe: RecipeRefOut  # copied at opening (Production 01 D2)
    unit: Unit  # unit of control
    planned_quantity: Decimal  # "Previsto", 3 places
    actual_quantity: Decimal | None  # "Rendido"; null while pending and when cancelled
    status: OrderStatus
    cancel_kind: CancelKind | None  # "loss" shows the "Com perda" badge (decision 16)
    low_yield: bool  # completed with Δ% below −20% (decision 14)
    yield_variance_percent: Decimal | None  # 2 places
    author_name: str  # "Usuário" (decision 32)


class OrdersSummaryOut(BaseModel):
    pending_count: int
    completed_count: int
    cancelled_count: int


class OrderItemOut(BaseModel):
    item: OrderItemRefOut  # current name, unit, kind and status of the item
    required_quantity: Decimal  # display unit, 3 places; copied at opening
    balance_quantity: Decimal | None  # physical balance now, display unit; only while pending
    status: StockStatus | None  # balance against requirement; only while pending (decision 34)
    posted_total_value: Decimal | None  # R$ posted at closing, 2 places; null for cooks and before closing
    posted_unit_cost: Decimal | None  # R$ per display unit, 4 places; same nulls


class OrderOut(OrderListOut):
    recipe_yield_quantity: Decimal  # "5× a ficha" is out (decision 12); shown as reference only
    output_item: OrderItemRefOut  # the semi-prepared item credited at completion
    closed_at: datetime | None
    closed_by_name: str | None
    loss_category: LossCategory | None
    justification: str | None
    items: list[OrderItemOut]  # by recipe position
    # Values in R$ (decision 26): null for cooks; real and theoretical only when completed
    real_cost: Decimal | None  # 2 places
    real_unit_cost: Decimal | None  # per unit of control (R$/L, R$/kg, R$/un), 4 places
    theoretical_cost: Decimal | None
    theoretical_unit_cost: Decimal | None
    theoretical_missing_cost: bool | None
    loss_cost: Decimal | None  # only when cancelled with loss
