"""Labels, prints and history of a lot (Inventory 19 §5; decisions 72, 74, 77 and 79). No R$."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from src.modules.inventory.database.model import MovementType
from src.modules.inventory.schemas.items import ItemKind, Unit
from src.modules.inventory.schemas.lots import LotItemOut, LotRefOut, PortionStatus
from src.modules.inventory.schemas.movements import MovementReferenceOut

LABELS_PER_PRINT_MAX = 60  # 50 labels of a completion plus leftovers (D3)


class LabelPrintRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=LABELS_PER_PRINT_MAX)]


class LabelOut(BaseModel):
    portion_id: uuid.UUID
    portion_number: int  # goes in the QR link (decision 79)
    label: str  # "Porção 2 de 4", "Restante", "Lote inteiro", "Sobra da Porção 3"
    label_code: str  # typed when the QR can't be read: "OP-2026-084-3" (Inventory 30 D2)
    quantity: Decimal  # display unit (title "MOLHO DE TOMATE BASE - 2 L")
    status: PortionStatus
    printable: bool
    not_printable_reason: str | None  # PT-BR, shown on the screen
    last_printed_at: datetime | None
    last_printed_by_name: str | None
    print_count: int


class LotLabelsOut(BaseModel):
    lot_id: uuid.UUID
    code: str
    item_name: str
    unit: Unit  # display unit of the item
    produced_at: datetime
    expires_at: datetime
    conservation_mode_name: str
    temperature_range: str
    responsible_name: str  # who completed the order
    lot_quantity: Decimal  # initial quantity, display unit ("Lote 9,5 L")
    labels: list[LabelOut]  # by number; replaced ones last


class LotMovementOut(BaseModel):
    created_at: datetime
    actor_name: str
    movement_type: MovementType
    label: str  # "Entrada de produção", "Consumo em OP", "Saída", "Perda", "Ajuste", "Estorno"
    movement_code: str  # "MV-7830"
    reference: MovementReferenceOut | None  # the order ("OP-2026-091")
    reason: str | None
    quantity: Decimal  # signed, from this lot, display unit
    lot_balance_after: Decimal  # running balance of the lot, display unit


class LotSourceOut(BaseModel):
    """A lot (or "Sem lote") an input of the lot came from (Inventory 19 D4)."""

    lot: LotRefOut | None
    quantity: Decimal  # display unit


class LotInputOut(BaseModel):
    item: LotItemOut
    kind: ItemKind
    quantity: Decimal  # display unit
    lots: list[LotSourceOut]  # semi-prepared: which lots (or "Sem lote"); raw: empty
