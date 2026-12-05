"""The movements of the kitchen (Inventory 33 §5; count decision 126): only what the person did, with
the quantity of the action itself. No balance and no R$."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from src.modules.inventory.database.model import LossCause
from src.modules.inventory.schemas.items import Unit

KitchenMovementKind = Literal["label_use", "label_return", "label_leftover", "production", "declared_loss", "discard"]


class KitchenItemOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit


class KitchenMovementOut(BaseModel):
    id: uuid.UUID  # the ledger line, or the declared loss
    kind: KitchenMovementKind
    occurred_at: datetime
    actor_name: str
    item: KitchenItemOut
    quantity: Decimal  # display unit, positive: what the action took, gave back, made or lost
    lot_code: str | None
    label: str | None  # "Porção 3 de 10"
    reference_code: str | None  # the production order
    use_id: uuid.UUID | None  # a reading: "Devolver" opens it
    loss_id: uuid.UUID | None
    cause: LossCause | None
    can_edit: bool | None  # a declared loss, for who asks (decision 106)
