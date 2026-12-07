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
from src.modules.inventory.public import (
    ItemKind,
    LossCause,
    LotModeOut,
    LotRefOut,
    LotStatus,
    PortioningKind,
    ShelfLifeOut,
    Unit,
)
from src.modules.production.constants import (
    JUSTIFICATION_MAX_LENGTH,
    JUSTIFICATION_MIN_LENGTH,
    LABELS_PER_ORDER_MAX,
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


def _field_error(title: str, field: str, message: str) -> ValidationError:
    error = InitErrorDetails(type=PydanticCustomError("value_error", message), loc=("portioning", field), input=None)
    return ValidationError.from_exception_data(title, [error])


class PortioningRequest(BaseModel):
    """"Lote inteiro" or "Porcionar" (decision 46): N portions of a quantity in the order's unit
    or a smaller one of the same dimension (D2); what is left is the "Restante"."""

    model_config = ConfigDict(extra="forbid")

    kind: PortioningKind
    portion_quantity: OrderQuantity | None = None  # required with "portions"
    portion_unit: Unit | None = None
    portion_count: Annotated[int, Field(ge=1, le=LABELS_PER_ORDER_MAX)] | None = None

    @model_validator(mode="after")
    def fields_follow_kind(self) -> Self:
        title = type(self).__name__
        given = (self.portion_quantity, self.portion_unit, self.portion_count)
        if self.kind is PortioningKind.WHOLE and any(value is not None for value in given):
            raise _field_error(title, "kind", "O lote inteiro não tem porções.")
        if self.kind is PortioningKind.PORTIONS:
            for field, value in zip(("portion_quantity", "portion_unit", "portion_count"), given, strict=True):
                if value is None:
                    raise _field_error(title, field, "Informe a porção: quantidade, medida e número de porções.")
            # Whole grams and milliliters (decision 38)
            if self.portion_unit in (Unit.G, Unit.ML) and self.portion_quantity != self.portion_quantity.to_integral_value():
                raise _field_error(title, "portion_quantity", "Use uma quantidade inteira em g ou ml.")
        return self


class CompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_quantity: OrderQuantity  # real yield in the order's unit of control (decision 14)
    conservation_mode_id: uuid.UUID | None = None  # default: the first copied mode (decision 53, D1)
    portioning: PortioningRequest | None = None  # default: whole lot (D1)
    # Count decision 157: a statement, required when the recipe has a semi-prepared item. Nothing is checked
    labels_read: bool = False


def strip_text(value: object) -> object:
    """Trim a required text; the length rules count what is left (as the inventory's)."""
    return value.strip() if isinstance(value, str) else value


Justification = Annotated[
    str,
    BeforeValidator(strip_text),
    StringConstraints(min_length=JUSTIFICATION_MIN_LENGTH, max_length=JUSTIFICATION_MAX_LENGTH),
]


class UnusedCancellationRequest(BaseModel):
    """Cancelled before the items left the pantry: nothing leaves the stock (decision 15)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["unused"]
    justification: Justification


class LossCancellationRequest(BaseModel):
    """The items were used and lost: they leave as a loss, never back to the shelf (decision 16)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["loss"]
    category: LossCause  # the five causes of a declared loss (count decision 105, revision 6)
    justification: Justification


CancellationRequest = Annotated[UnusedCancellationRequest | LossCancellationRequest, Field(discriminator="kind")]


# --- responses --------------------------------------------------------------------------------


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
    use_first: list[LotRefOut]  # semi-prepared: the lots that expire first (count decision 89); no stock figure


class OrderShelfLifeOut(BaseModel):
    conservation_mode_id: uuid.UUID
    name: str
    temperature_range: str
    shelf_life: ShelfLifeOut


class OrderLotCookOut(BaseModel):
    """The lot as a cook sees it: never what is left of it (count decision 122)."""

    id: uuid.UUID
    code: str
    expires_at: datetime
    status: LotStatus
    conservation_mode: LotModeOut
    label_count: int
    limited_by: LotRefOut | None
    origin_unlotted: bool  # only on a lot made before Production 22 (count decision 91): origin not informed
    origin_corrected: bool  # only on a lot made before Production 22 (count decision 125)


class OrderLotOut(OrderLotCookOut):
    balance: Decimal  # display unit


class ConsumedLotOut(BaseModel):
    lot: LotRefOut | None  # null = "Sem lote"
    quantity: Decimal  # display unit


class PreviewOrderOut(BaseModel):
    recipe: RecipeRefOut
    unit: Unit  # unit of control: kg, l or un
    quantity: Decimal  # as sent, 3 places
    recipe_yield_quantity: Decimal  # yield of the recipe card, 3 places ("Rendimento da Ficha")
    items: list[PreviewItemOut]  # this order's own requirements, by recipe position


class OrderPreviewOut(BaseModel):
    orders: list[PreviewOrderOut]  # in the order sent
    items: list[PreviewItemOut]  # consolidated over the selection, by item name (decision 10)


class CreatedOrderOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-085"
    recipe: RecipeRefOut


class RefOut(BaseModel):
    """A reference to a record: id and name."""

    id: uuid.UUID
    name: str


class _ClosedOrder(BaseModel):
    """Summary of a closing; the screen reloads the detail (Production 03)."""

    id: uuid.UUID
    code: str
    status: OrderStatus
    cancel_kind: CancelKind | None
    actual_quantity: Decimal | None  # unit of control, 3 places
    yield_variance_percent: Decimal | None  # 2 places
    labels_read_confirmed: bool | None  # None: the recipe has no semi-prepared item, or not completed
    loss_short: list[RefOut]  # cancelled with loss: raw items the ledger did not have (names only, 122)


class ClosedOrderOut(_ClosedOrder):
    lot: OrderLotOut | None  # the lot of a completion (Production 07)


class ClosedOrderCookOut(_ClosedOrder):
    lot: OrderLotCookOut | None


AnyClosedOrderOut = ClosedOrderOut | ClosedOrderCookOut


# --- reads (Production 03) --------------------------------------------------------------------


def _period_error(title: str, field: str) -> ValidationError:
    # On the field, as MovementPeriod does in the inventory
    error = InitErrorDetails(
        type=PydanticCustomError("value_error", "O fim do período deve ser depois do início."),
        loc=(field,),
        input=None,
    )
    return ValidationError.from_exception_data(title, [error])


class YieldFilter(StrEnum):
    """Yield of the completed orders (Production 22): the dashboard bar and the "Rendimento baixo" badge."""

    BELOW_PLANNED = "below_planned"  # completed, variance < 0
    LOW = "low"  # completed, variance < -20.00


class OrdersQuery(PaginationParams):
    """Filters of GET /orders. FastAPI takes a single query model, so it carries the page too.
    The period of the opening (created_at) and of the closing (closed_at, Production 22): *_from
    inclusive, *_to exclusive, both with a time zone, any one optional."""

    model_config = ConfigDict(populate_by_name=True)

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=SEARCH_MAX_LENGTH)] = None
    status: OrderStatus | None = None
    category_id: uuid.UUID | None = None  # recipe category, the current one of the recipe
    created_from: AwareDatetime | None = None
    created_to: AwareDatetime | None = None
    closed_from: AwareDatetime | None = None
    closed_to: AwareDatetime | None = None
    # `yield` is a Python keyword: the field takes another name and the query string keeps `yield`
    yield_filter: YieldFilter | None = Field(default=None, alias="yield")

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.created_from and self.created_to and self.created_to <= self.created_from:
            raise _period_error(type(self).__name__, "created_to")
        if self.closed_from and self.closed_to and self.closed_to <= self.closed_from:
            raise _period_error(type(self).__name__, "closed_to")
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
    # Who closed a closed order, who opened a pending one (operational decision 48)
    responsible_name: str
    lot: LotRefOut | None  # completed after the lots (Production 07)


class OrdersSummaryOut(BaseModel):
    pending_count: int
    completed_count: int
    cancelled_count: int


class OrderItemCookOut(BaseModel):
    item: OrderItemRefOut  # current name, unit, kind and status of the item
    required_quantity: Decimal  # display unit, 3 places; copied at opening
    read_quantity: Decimal | None  # always null: nothing is read in an order (Production 22; count decision 157)
    use_first: list[LotRefOut]  # pending and semi-prepared: the lots that expire first
    consumed_lots: list[ConsumedLotOut]  # completed before Production 20: the lots its Saídas took; else empty


class OrderItemOut(OrderItemCookOut):
    # The estimate by the recipe, at the average cost of the closing (count decisions 84 and 90)
    posted_total_value: Decimal | None  # R$, 2 places
    posted_unit_cost: Decimal | None  # R$ per display unit, 4 places


class _OrderDetail(OrderListOut):
    recipe_yield_quantity: Decimal  # "5× a ficha" is out (decision 12); shown as reference only
    output_item: OrderItemRefOut  # the semi-prepared item credited at completion
    closed_at: datetime | None
    closed_by_name: str | None
    loss_category: LossCategory | None
    justification: str | None
    shelf_lives: list[OrderShelfLifeOut]  # copied at opening; empty on an order from before the lots
    labels_read_confirmed: bool | None  # None: the recipe has no semi-prepared item, or not completed (157)
    loss_short: list[RefOut]  # cancelled with loss: raw items the ledger did not have (names only, 122)


class OrderCookOut(_OrderDetail):
    """No R$ and no stock figure: the fields do not exist (count decision 122)."""

    items: list[OrderItemCookOut]  # by recipe position
    lot: OrderLotCookOut | None  # type: ignore[assignment]  # completed with a lot


class OrderOut(_OrderDetail):
    items: list[OrderItemOut]  # by recipe position
    lot: OrderLotOut | None  # type: ignore[assignment]  # completed with a lot: the full lot
    # Values in R$ (decision 26): real and theoretical only when completed
    real_cost: Decimal | None  # 2 places; by the recipe
    real_unit_cost: Decimal | None  # per unit of control (R$/L, R$/kg, R$/un), 4 places
    real_missing_cost: bool | None  # "custo incompleto": some item without any cost counted as zero
    theoretical_cost: Decimal | None
    theoretical_unit_cost: Decimal | None
    theoretical_missing_cost: bool | None
    loss_cost: Decimal | None  # only when cancelled with loss: what was written in the ledger (decision 158)


AnyOrderOut = OrderOut | OrderCookOut
