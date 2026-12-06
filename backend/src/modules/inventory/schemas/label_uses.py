"""Reading a label and the admin's reversal of a reading (Inventory 30 and 38; count decisions 94 to
100, 120 to 125, 139, 151 and 152). Quantities in the item's display unit; no balance and no R$ here (122)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.modules.inventory.constants import LOT_SEARCH_MAX_LENGTH
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.schemas.lots import (
    Justification,
    LotItemOut,
    LotRefOut,
    LotStatus,
    PortioningKind,
    PortionNumber,
    PortionStatus,
)
from src.modules.inventory.schemas.movements import MovementReferenceOut


class LabelUseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID
    portion_number: PortionNumber  # in the QR link and at the end of the label code


class LabelQuery(BaseModel):
    """A label by its typed code, or by what its QR carries."""

    model_config = ConfigDict(extra="forbid")

    code: Annotated[
        str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=LOT_SEARCH_MAX_LENGTH)
    ] = None
    lot_id: uuid.UUID | None = None
    portion_number: PortionNumber | None = None

    @model_validator(mode="after")
    def one_way(self) -> Self:
        by_qr = self.lot_id is not None and self.portion_number is not None
        partial_qr = (self.lot_id is None) != (self.portion_number is None)
        if partial_qr or (self.code is not None) == by_qr:
            raise ValueError("send the code, or the lot and the portion number")
        return self


class LabelUseReversalRequest(BaseModel):
    """Count decision 152: the admin reverses a reading made by mistake."""

    model_config = ConfigDict(extra="forbid")

    password: str = Field(repr=False)  # as typed, never stripped
    reason: Justification


class LabelReturnEntryOut(BaseModel):
    kind: Literal["return", "leftover"]
    quantity: Decimal
    actor_name: str
    justification: str | None
    created_at: datetime


class LabelUseOut(BaseModel):
    id: uuid.UUID
    lot: LotRefOut
    portion_number: int
    portion_label: str  # "Porção 2 de 4"
    unit: Unit
    quantity: Decimal  # of this reading
    returned_quantity: Decimal  # old returns and leftovers only: history (Inventory 38 D4)
    actor_name: str
    used_at: datetime
    reference: MovementReferenceOut | None  # the order it was read in
    returns: list[LabelReturnEntryOut]  # old returns and leftovers, oldest first: history only
    reversed: bool  # the reading line was reversed (count decision 152)
    can_reverse: bool  # admin only, now
    reversal_refusal: str | None  # error code when an admin cannot reverse it


class LabelInfoOut(BaseModel):
    lot: LotRefOut
    lot_status: LotStatus
    item: LotItemOut
    portioning: PortioningKind
    portion_number: int
    portion_label: str
    label_code: str  # "OP-2026-084-3"
    status: PortionStatus
    quantity: Decimal | None  # of the label; null on a whole lot (decision 122)
    can_use: bool
    use_refusal: str | None  # error code
    uses: list[LabelUseOut]  # not reversed, newest first (the admin reverses from there)
