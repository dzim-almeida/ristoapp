"""DTOs of the stock movements (Transactions 02 §5). Validation messages are shown to the end
user (422 error.details), hence PT-BR."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator

from src.core.validators import DecimalText
from src.modules.inventory.constants import (
    MOVEMENT_NOTES_MAX_LENGTH,
    MOVEMENT_REASON_MIN_LENGTH,
    MOVEMENT_REASON_TYPED_MAX_LENGTH,
)
from src.modules.inventory.database.model import MovementType
from src.modules.inventory.schemas.items import InitialCostRequest, Unit, UnitPrice, blank_to_none, field_error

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


class _MovementRequest(BaseModel):
    # No company_id, created_by nor cost of an outgoing movement: they come from the token
    # and from the ledger
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    unit: Unit
    notes: NotesText = None

    @model_validator(mode="after")
    def whole_quantity_in_base_units(self) -> Self:
        if self.unit in WHOLE_QUANTITY_UNITS and self.quantity != self.quantity.to_integral_value():
            raise field_error(
                type(self).__name__,
                ("quantity",),
                "Em g e ml, informe a quantidade sem casas decimais.",
                str(self.quantity),
            )
        return self


class PurchaseRequest(_MovementRequest):
    movement_type: Literal["purchase"]
    cost: InitialCostRequest  # total_value or unit_price, same rule as the initial cost (decision 20)
    reason: OptionalReason = None


class ProductionUseRequest(_MovementRequest):
    movement_type: Literal["production_use"]
    reason: RequiredReason


class WasteRequest(_MovementRequest):
    movement_type: Literal["waste"]
    reason: RequiredReason


class StockAdjustmentRequest(_MovementRequest):
    movement_type: Literal["stock_adjustment"]
    direction: AdjustmentDirection
    unit_price: UnitPrice | None = None  # per typed unit; the screen fills in the average (decision 21)
    reason: RequiredReason

    @model_validator(mode="after")
    def price_follows_direction(self) -> Self:
        title = type(self).__name__
        if self.direction is AdjustmentDirection.INCREASE and self.unit_price is None:
            raise field_error(title, ("unit_price",), "Informe o preço por unidade.", None)
        if self.direction is AdjustmentDirection.DECREASE and self.unit_price is not None:
            raise field_error(
                title, ("unit_price",), "A retirada sai pelo custo médio: não informe o preço.", None
            )
        return self


CreateMovementRequest = Annotated[
    PurchaseRequest | ProductionUseRequest | WasteRequest | StockAdjustmentRequest,
    Field(discriminator="movement_type"),
]


class MovementItemOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category_name: str
    unit: Unit  # the item's display unit


class MovementRefOut(BaseModel):
    id: uuid.UUID
    code: str


class MovementOut(BaseModel):
    id: uuid.UUID
    code: str  # "MV-" + first 8 hex chars of the id, upper case (decision 29)
    created_at: datetime
    movement_type: MovementType  # the six ledger types
    item: MovementItemOut
    quantity: Decimal  # as typed, signed, 3 places
    quantity_unit: str  # typed unit label ("kg", "L", "un") or the package name of an old line
    unit_cost: Decimal | None  # R$ per typed unit, 4 places
    total_value: Decimal | None  # signed like quantity, 2 places
    balance_after: Decimal | None  # display unit; null when the line may be in an old base unit
    actor_name: str
    reason: str | None
    notes: str | None
    reversal_of: MovementRefOut | None  # this line reverses that one
    reversed_by: MovementRefOut | None  # that line reverses this one
    is_reversible: bool  # reversible type and not reversed yet (decision 11)
