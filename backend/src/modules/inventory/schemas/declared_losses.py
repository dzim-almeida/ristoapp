"""DTOs of the declared losses (Inventory 29 §5; count decisions 105 and 106)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Self

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, StringConstraints, model_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.constants import DECLARED_LOSS_NOTES_MAX_LENGTH
from src.modules.inventory.database.model import LossCause
from src.modules.inventory.schemas.items import Unit, blank_to_none, field_error
from src.modules.inventory.schemas.movements import MovementQuantity, MovementReferenceOut

LossNotes = Annotated[
    Annotated[str, StringConstraints(max_length=DECLARED_LOSS_NOTES_MAX_LENGTH)] | None, BeforeValidator(blank_to_none)
]


class DeclareLossRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    unit: Unit
    cause: LossCause
    occurred_at: AwareDatetime | None = None  # default now
    notes: LossNotes = None


class UpdateLossRequest(BaseModel):
    """Every field optional; the quantity goes with its unit. The item never changes."""

    model_config = ConfigDict(extra="forbid")

    quantity: MovementQuantity | None = None
    unit: Unit | None = None
    cause: LossCause | None = None
    occurred_at: AwareDatetime | None = None
    notes: LossNotes = None  # null clears

    @model_validator(mode="after")
    def quantity_with_unit(self) -> Self:
        if (self.quantity is None) != (self.unit is None):
            raise field_error(type(self).__name__, ("unit",), "Informe a quantidade e a unidade.", None)
        for field in ("cause", "occurred_at"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise field_error(type(self).__name__, (field,), "Campo obrigatório.", None)
        return self


class ListLossesQuery(PaginationParams):
    """occurred_from inclusive, occurred_to exclusive."""

    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None
    occurred_from: AwareDatetime | None = None
    occurred_to: AwareDatetime | None = None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.occurred_from and self.occurred_to and self.occurred_from >= self.occurred_to:
            raise field_error(type(self).__name__, ("occurred_to",), "O fim do período deve ser depois do início.", None)
        return self


class LossItemOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit


class DeclaredLossOut(BaseModel):
    id: uuid.UUID
    item: LossItemOut
    quantity: Decimal  # as typed, 3 places
    unit: Unit
    cause: LossCause
    occurred_at: datetime
    notes: str | None
    actor_id: uuid.UUID
    actor_name: str
    reference: MovementReferenceOut | None  # the order cancelled with a loss (decision 92)
    created_at: datetime
    can_edit: bool  # for who asks, now (decision 106)


class DeclaredLossAdminOut(DeclaredLossOut):
    """Only the admin sees R$ (decision 138): the stockist's schema has no such field."""

    estimated_value: Decimal | None  # at the cost recorded when declared (Inventory 39), 2 places; None without one
