"""DTOs of the stock movements (Transactions 02 §5). Validation messages are shown to the end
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
    field_validator,
    model_validator,
)

from src.core.schemas import PaginationParams
from src.core.validators import DecimalText
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.inventory.schemas.lots import LotRefOut
from src.modules.inventory.constants import (
    MOVEMENT_HISTORY_SEARCH_MAX_LENGTH,
    MOVEMENT_NOTES_MAX_LENGTH,
    MOVEMENT_REASON_MAX_LENGTH,
    MOVEMENT_REASON_MIN_LENGTH,
    MOVEMENT_REASON_TYPED_MAX_LENGTH,
    REVERSAL_REASON_MIN_LENGTH,
)
from src.modules.inventory.database.model import MovementType, StockOrigin
from src.modules.inventory.schemas.items import InitialCostRequest, ItemKind, Unit, UnitPrice, blank_to_none, field_error

# g and ml are base units: whole numbers keep every balance exact in kg and L (decision 22).
# Here, not in constants.py: Unit comes from schemas/items.py, which imports constants.py
WHOLE_QUANTITY_UNITS = frozenset({Unit.G, Unit.ML})


def strip_text(value: object) -> object:
    """Trim a required text; the length rules count what is left."""
    return value.strip() if isinstance(value, str) else value


class AdjustmentDirection(StrEnum):
    INCREASE = "increase"
    DECREASE = "decrease"


MovementQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]
RequiredReason = Annotated[
    str,
    BeforeValidator(strip_text),
    StringConstraints(min_length=MOVEMENT_REASON_MIN_LENGTH, max_length=MOVEMENT_REASON_TYPED_MAX_LENGTH),
]
# The constraints sit on the str branch only: an explicit null must reach the union as None
OptionalReason = Annotated[
    Annotated[str, StringConstraints(max_length=MOVEMENT_REASON_TYPED_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]
NotesText = Annotated[
    Annotated[str, StringConstraints(max_length=MOVEMENT_NOTES_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]


def _whole_base_quantity(title: str, quantity: Decimal, unit: Unit) -> None:
    if unit in WHOLE_QUANTITY_UNITS and quantity != quantity.to_integral_value():
        raise field_error(title, ("quantity",), "Em g e ml, informe a quantidade sem casas decimais.", str(quantity))


class PurchaseRequest(BaseModel):
    """The Entrada, the one that takes the date of the receipt (count decisions 104 and 149)."""

    # No company_id nor created_by: they come from the token
    model_config = ConfigDict(extra="forbid")

    movement_type: Literal["purchase"]
    item_id: uuid.UUID
    quantity: MovementQuantity
    notes: NotesText = None
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # a package in place of the unit (decision 41)
    cost: InitialCostRequest  # unit_price per typed unit or per package (decisions 20 and 41)
    reason: OptionalReason = None
    received_at: AwareDatetime | None = None  # when it arrived; default now (count decision 104)
    supplier_id: uuid.UUID | None = None  # active and linked to the item (I-03); updates its price (I-04)

    @model_validator(mode="after")
    def unit_or_package(self) -> Self:
        title = type(self).__name__
        if self.unit is not None and self.package_id is not None:
            raise field_error(
                title, ("package_id",), "Informe a unidade ou o fardo, não os dois.", str(self.package_id)
            )
        if self.unit is None and self.package_id is None:
            raise field_error(title, ("unit",), "Informe a unidade ou o fardo.", None)
        if self.unit is not None:
            _whole_base_quantity(title, self.quantity, self.unit)
        elif self.quantity != self.quantity.to_integral_value():
            raise field_error(
                title, ("quantity",), "Informe a quantidade de fardos sem casas decimais.", str(self.quantity)
            )
        return self


class _MovementRequest(BaseModel):
    # No company_id, created_by nor cost of an outgoing movement: they come from the token and the ledger
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    notes: NotesText = None


class _UnitMovementRequest(_MovementRequest):
    """Saída, Perda and Ajuste: always in a unit, dated now (count decision 149); no lot (decision 152)."""

    unit: Unit

    @model_validator(mode="after")
    def whole_quantity_in_base_units(self) -> Self:
        _whole_base_quantity(type(self).__name__, self.quantity, self.unit)
        return self


class ProductionUseRequest(_UnitMovementRequest):
    movement_type: Literal["production_use"]
    reason: RequiredReason


class WasteRequest(_UnitMovementRequest):
    movement_type: Literal["waste"]
    reason: RequiredReason


class StockAdjustmentRequest(_UnitMovementRequest):
    movement_type: Literal["stock_adjustment"]
    direction: AdjustmentDirection
    unit_price: UnitPrice | None = None  # increase only; the screen fills in the average (decision 21)
    reason: RequiredReason

    @model_validator(mode="after")
    def price_follows_direction(self) -> Self:
        title = type(self).__name__
        if self.direction is AdjustmentDirection.INCREASE and self.unit_price is None:
            raise field_error(title, ("unit_price",), "Informe o preço por unidade.", None)
        if self.direction is AdjustmentDirection.DECREASE and self.unit_price is not None:
            raise field_error(title, ("unit_price",), "A retirada sai pelo custo médio: não informe o preço.", None)
        return self


CreateMovementRequest = Annotated[
    PurchaseRequest | ProductionUseRequest | WasteRequest | StockAdjustmentRequest,
    Field(discriminator="movement_type"),
]


class MovementSupplierOut(BaseModel):
    id: uuid.UUID
    name: str  # name of today (the supplier may be renamed; the ledger keeps the id)


class MovementItemOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category_name: str
    unit: Unit  # the item's display unit
    kind: ItemKind  # splits the count consumption: raw vs. "Saída sem leitura" (Inventory 36)


class MovementRefOut(BaseModel):
    id: uuid.UUID
    code: str


class MovementReferenceOut(BaseModel):
    id: uuid.UUID  # the production order: the screen links to it (Transactions 12)
    code: str  # "OP-2026-084"


class MovementLotOut(BaseModel):
    """A lot the line touched (Transactions 13); lot null = "Sem lote"."""

    lot: LotRefOut | None
    quantity: Decimal  # signed, item display unit, 3 places


class MovementOut(BaseModel):
    id: uuid.UUID
    code: str  # "MV-" + first 8 hex chars of the id, upper case (decision 29)
    created_at: datetime
    effective_at: datetime  # when the fact happened: the receipt of an Entrada (count decision 130)
    movement_type: MovementType  # the six ledger types
    item: MovementItemOut
    quantity: Decimal  # as typed, signed, 3 places
    quantity_unit: str  # typed unit label ("kg", "L", "un") or the package name
    stock_quantity: Decimal | None  # signed, item display unit, 3 places; null like balance_after
    unit_cost: Decimal | None  # R$ per typed unit, 4 places
    total_value: Decimal | None  # signed like quantity, 2 places
    balance_after: Decimal | None  # display unit; null when the line may be in an old base unit
    actor_name: str
    reason: str | None
    notes: str | None
    reversal_of: MovementRefOut | None  # this line reverses that one
    reversed_by: MovementRefOut | None  # that line reverses this one
    compensates: MovementRefOut | None  # the reversal this cost adjustment closes (Transactions 25)
    origin: StockOrigin | None  # "production", "sales", "stock_count" or "purchasing"; null for manual lines
    supplier: MovementSupplierOut | None  # the supplier of an Entrada; null otherwise
    reference: MovementReferenceOut | None
    is_reversible: bool  # reversible type, not reversed yet (decision 11) and without origin (production decision 25)
    lots: list[MovementLotOut]  # semi-prepared: the lots touched, "Sem lote" first; empty for a raw item


# --- history and cards (Transactions 03) ------------------------------------------------------


class MovementPeriod(BaseModel):
    """created_from inclusive, created_to exclusive, both with a time zone (decision 26)."""

    model_config = ConfigDict(extra="forbid")

    created_from: AwareDatetime | None = None
    created_to: AwareDatetime | None = None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.created_from and self.created_to and self.created_from >= self.created_to:
            raise field_error(
                type(self).__name__, ("created_to",), "O fim do período deve ser depois do início.", None
            )
        return self


class ListMovementsQuery(PaginationParams, MovementPeriod):
    """Filters of GET /movements. FastAPI takes a single query model, so it carries the page too."""

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=MOVEMENT_HISTORY_SEARCH_MAX_LENGTH)
    ] = None
    movement_type: MovementType | None = None
    origin: StockOrigin | None = None  # production decision 27; "production" or "sales"
    category_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None
    item_kind: ItemKind | None = None  # Inventory 36

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class MovementsSummaryQuery(MovementPeriod):
    created_from: AwareDatetime
    created_to: AwareDatetime


class MovementsSummaryOut(BaseModel):
    """Cards of the period, net of reversals (decision 27). A card may be negative (D5)."""

    purchases_value: Decimal
    production_use_value: Decimal
    waste_value: Decimal
    reversals_count: int


# --- reversal (Transactions 04) ---------------------------------------------------------------

ReversalReason = Annotated[
    str,
    BeforeValidator(strip_text),
    StringConstraints(min_length=REVERSAL_REASON_MIN_LENGTH, max_length=MOVEMENT_REASON_MAX_LENGTH),
]


class ReversalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # As typed (never stripped: it is the password); repr=False keeps it out of reprs and logs
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)
    reason: ReversalReason


class ReversalPreviewOut(BaseModel):
    """What the item is left with after the reversal (Transactions 25 §4.1)."""

    cost_adjusted: bool  # a person set the cost after the line: that cost keeps holding
    unit: Unit
    stock_after: Decimal  # display unit, 3 places
    average_cost_after: Decimal | None  # R$ per display unit, 4 places; null without balance and cost
    stock_value_after: Decimal
