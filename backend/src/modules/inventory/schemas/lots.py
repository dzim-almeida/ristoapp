"""Schemas of the lots (Inventory 17 §5; production decisions 43 to 58). No values in R$ (PDF §8)."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.constants import LOT_SEARCH_MAX_LENGTH, MOVEMENT_REASON_MAX_LENGTH, REVERSAL_REASON_MIN_LENGTH
from src.modules.inventory.database.model import LossCause, LotPortionKind, PortioningKind, PortionStatus
from src.modules.inventory.schemas.conservation_modes import ShelfLifeOut
from src.modules.inventory.schemas.items import Unit

__all__ = [
    "ListLotsQuery",
    "LotItemOut",
    "LotListOut",
    "LotModeOut",
    "LotOut",
    "LotPortionKind",
    "LotPortionOut",
    "LotRefOut",
    "LotStatus",
    "LotsSummaryOut",
    "PortionStatus",
    "PortioningKind",
]


class LotStatus(StrEnum):
    """Computed on read with the server clock (decision 58); no scheduled job."""

    VALID = "valid"
    EXPIRING = "expiring"  # less than 24 h
    EXPIRED = "expired"
    DEPLETED = "depleted"  # balance zero; wins over the others


class LotStatusFilter(StrEnum):
    """The statuses of LotStatus plus a band of the dashboard (Inventory 37 D5): a lot of that
    band keeps the output status `valid`."""

    VALID = "valid"
    EXPIRING = "expiring"
    EXPIRED = "expired"
    DEPLETED = "depleted"
    IN_2_TO_3_DAYS = "in_2_to_3_days"  # filter only: never an output status


class ListLotsQuery(PaginationParams):
    """Filters of GET /lots. Order: expiry, then production, then code (PVPS)."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=LOT_SEARCH_MAX_LENGTH)] = None
    status: LotStatusFilter | None = None
    category_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class LotByCodeQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LOT_SEARCH_MAX_LENGTH)]


class LotItemOut(BaseModel):
    id: uuid.UUID
    name: str
    category_name: str
    unit: Unit  # display unit of the item


class LotModeOut(BaseModel):
    name: str  # copied at completion (decision 52)
    temperature_range: str
    shelf_life: ShelfLifeOut  # the period of the mode chosen


class LotRefOut(BaseModel):
    id: uuid.UUID
    code: str
    item_name: str
    expires_at: datetime


class LotListOut(BaseModel):
    id: uuid.UUID
    code: str  # "OP-2026-084" (decision 43)
    item: LotItemOut
    produced_at: datetime
    expires_at: datetime
    status: LotStatus
    conservation_mode: LotModeOut
    initial_quantity: Decimal  # display unit, 3 places ("de 10 kg")
    balance: Decimal  # display unit, 3 places
    label_count: int  # portions, remainder and leftovers not replaced; "Lote inteiro" counts 1
    limited_by_shorter_expiry: bool  # "Menor prazo" (decision 54)
    created_by_name: str  # "Responsável": who completed the order


class LotPortionOut(BaseModel):
    id: uuid.UUID
    number: int
    kind: LotPortionKind
    label: str  # "Porção 2 de 4", "Restante", "Lote inteiro", "Sobra da Porção 3"
    quantity: Decimal  # display unit
    status: PortionStatus


class LotOut(LotListOut):
    reference_id: uuid.UUID  # the production order (link)
    portioning: PortioningKind
    portion_quantity: Decimal | None  # display unit
    portion_count: int | None
    remainder_quantity: Decimal | None  # display unit
    origin_unlotted: bool  # "Origem sem lote" (decision 54)
    origin_corrected: bool  # a label read in its order was returned later (count decision 125)
    limited_by: LotRefOut | None  # the consumed lot that set the expiry
    portions: list[LotPortionOut]  # by number


class LotsSummaryOut(BaseModel):
    valid_count: int  # with balance, not expired
    expiring_count: int  # with balance, expires in less than 24 h
    expired_with_balance_count: int
    unlotted_items_count: int  # semi-prepared items with "Sem lote" > 0 (decision 49)


class LotCookListOut(BaseModel):
    """A lot as a cook sees it (count decision 122): "7 de 10 porções de 0,5 kg", never the kg left."""

    id: uuid.UUID
    code: str
    item: LotItemOut
    produced_at: datetime
    expires_at: datetime
    status: LotStatus
    conservation_mode: LotModeOut
    portioning: PortioningKind
    label_count: int
    labels_in_stock: int  # stored or waiting for the print
    portion_count: int | None  # portioned lots only
    portion_quantity: Decimal | None  # display unit; portioned lots only
    limited_by_shorter_expiry: bool
    created_by_name: str


class LotPortionCookOut(BaseModel):
    id: uuid.UUID
    number: int
    kind: LotPortionKind
    label: str
    quantity: Decimal | None  # display unit; None on the pot of a whole lot
    status: PortionStatus


class LotCookOut(LotCookListOut):
    reference_id: uuid.UUID
    origin_unlotted: bool
    origin_corrected: bool
    limited_by: LotRefOut | None
    portions: list[LotPortionCookOut]


AnyLotListOut = LotListOut | LotCookListOut
AnyLotOut = LotOut | LotCookOut


# Defined here, not in label_uses.py, which imports this module (Inventory 39 §5)
PortionNumber = Annotated[int, Field(ge=1, le=1000)]

Justification = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=REVERSAL_REASON_MIN_LENGTH, max_length=MOVEMENT_REASON_MAX_LENGTH),
]


class LotLossRequest(BaseModel):
    """Count decision 162: the labels lost, or the whole pot of a whole lot (no portion numbers)."""

    model_config = ConfigDict(extra="forbid")

    cause: LossCause
    justification: Justification
    portion_numbers: Annotated[list[PortionNumber], Field(max_length=1000)] = []


class DiscardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    justification: Justification  # count decision 163
