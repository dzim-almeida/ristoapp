"""DTOs of the losses (Inventory 29 §5, revised by Inventory 39 §5; count decisions 105, 149, 160 and 162)."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from src.modules.inventory.database.model import LossCause
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.schemas.label_uses import Justification
from src.modules.inventory.schemas.lots import LotRefOut
from src.modules.inventory.schemas.movements import MovementQuantity


class DeclareLossRequest(BaseModel):
    """A loss of a raw item, written to the ledger now (count decisions 149 and 160)."""

    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: MovementQuantity
    unit: Unit
    cause: LossCause
    justification: Justification


class LossItemOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit


class DeclaredLossOut(BaseModel):
    id: uuid.UUID
    item: LossItemOut
    lot: LotRefOut | None  # the lot of a lot loss
    quantity: Decimal  # as typed, 3 places
    unit: Unit
    cause: LossCause
    justification: str
    actor_name: str
    movement_id: uuid.UUID
    created_at: datetime
