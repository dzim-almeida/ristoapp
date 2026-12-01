"""Reading, returning and labelling the leftover of a label (Inventory 30 §5; count decisions 94 to
100, 120 to 125 and 139). Quantities in the item's display unit; no balance and no R$ here (122)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.modules.inventory.constants import LOT_SEARCH_MAX_LENGTH, MOVEMENT_REASON_MAX_LENGTH, REVERSAL_REASON_MIN_LENGTH
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.schemas.lots import (
    LotItemOut,
    LotPortionOut,
    LotRefOut,
    LotStatus,
    PortioningKind,
    PortionStatus,
)
from src.modules.inventory.schemas.movements import MovementQuantity, MovementReferenceOut
from src.modules.inventory.schemas.separations import PortionNumber

Justification = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=REVERSAL_REASON_MIN_LENGTH, max_length=MOVEMENT_REASON_MAX_LENGTH),
]


class LabelUseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID
    portion_number: PortionNumber  # in the QR link and at the end of the label code
    quantity: MovementQuantity | None = None  # whole lot only (decision 120)
    corrects_use_id: uuid.UUID | None = None  # "Ler a etiqueta certa" (decision 125)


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


class LabelReturnRequest(BaseModel):
    """The password goes as typed, never stripped; only an admin past the time limit needs it (139)."""

    model_config = ConfigDict(extra="forbid")

    quantity: MovementQuantity | None = None  # whole lot only
    password: str | None = Field(default=None, repr=False)
    justification: Justification | None = None


class LabelLeftoverRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: MovementQuantity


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
    returned_quantity: Decimal  # returned or labelled as leftover
    remaining_quantity: Decimal
    actor_name: str
    used_at: datetime
    reference: MovementReferenceOut | None  # the order it was read in
    returns: list[LabelReturnEntryOut]  # oldest first
    can_return: bool  # for this role, now
    needs_password: bool  # admin, past the time limit (decision 139)
    return_refusal: str | None  # error code when can_return is false
    can_label_leftover: bool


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
    needs_quantity: bool  # whole lot
    can_use: bool
    use_refusal: str | None  # error code
    uses: list[LabelUseOut]  # with something left to return, newest first


class LabelReturnOut(BaseModel):
    use: LabelUseOut
    corrected_lot: LotRefOut | None  # the lot of the completed order, now "origem corrigida" (decision 125)


class LabelLeftoverOut(BaseModel):
    use: LabelUseOut
    portion: LotPortionOut  # the new label, waiting for its print
