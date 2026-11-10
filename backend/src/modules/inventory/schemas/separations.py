"""Schemas of the separation (Inventory 18 §5; production decisions 59 to 64 and 80)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.constants import LOT_SEARCH_MAX_LENGTH
from src.modules.inventory.schemas.lots import LotItemOut, LotOut, LotPortionOut, LotRefOut, LotStatus
from src.modules.inventory.schemas.movements import MovementQuantity

PortionNumber = Annotated[int, Field(ge=1, le=1000)]
PORTIONS_PER_CALL_MAX = 60  # 50 labels of a completion plus leftovers (as Inventory 19 D3)


def _one_way(lot_id, portions, item_id, quantity) -> None:
    """Exactly one of: portions of a lot, a quantity of a lot, a quantity of "Sem lote"."""
    ways = [
        lot_id is not None and portions is not None and quantity is None and item_id is None,
        lot_id is not None and portions is None and quantity is not None and item_id is None,
        lot_id is None and portions is None and item_id is not None and quantity is not None,
    ]
    if sum(ways) != 1:
        raise ValueError("send portions of a lot, a quantity of a lot, or item_id with a quantity")


class SeparateRequest(BaseModel):
    """Exactly one way: portions of a lot (QR or chips), a quantity of a whole lot, or the
    unlotted balance of an item (decisions 60 and 63)."""

    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID | None = None
    portion_numbers: Annotated[list[PortionNumber], Field(min_length=1, max_length=PORTIONS_PER_CALL_MAX)] | None = None
    item_id: uuid.UUID | None = None  # with quantity: "Sem lote"
    quantity: MovementQuantity | None = None  # display unit of the item

    @model_validator(mode="after")
    def one_way(self) -> Self:
        _one_way(self.lot_id, self.portion_numbers, self.item_id, self.quantity)
        if self.portion_numbers is not None and len(set(self.portion_numbers)) != len(self.portion_numbers):
            raise ValueError("a portion is read once per call")
        return self


class PortionReturn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    outcome: Literal["intact", "partial", "used"]
    quantity: MovementQuantity | None = None  # required with "partial", display unit

    @model_validator(mode="after")
    def quantity_only_with_partial(self) -> Self:
        if (self.outcome == "partial") != (self.quantity is not None):
            raise ValueError("a partial return needs a quantity, and only it has one")
        return self


class ReturnRequest(BaseModel):
    """One lot per call (its separated portions) or the unlotted separated of one item."""

    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID | None = None
    portions: Annotated[list[PortionReturn], Field(min_length=1, max_length=PORTIONS_PER_CALL_MAX)] | None = None
    item_id: uuid.UUID | None = None  # "Sem lote"
    quantity: MovementQuantity | None = None

    @model_validator(mode="after")
    def one_way(self) -> Self:
        lot_way = self.lot_id is not None and self.portions is not None and self.item_id is None and self.quantity is None
        unlotted_way = self.lot_id is None and self.portions is None and self.item_id is not None and self.quantity is not None
        if lot_way == unlotted_way:
            raise ValueError("send the portions of a lot, or item_id with a quantity")
        if self.portions is not None and len({p.portion_id for p in self.portions}) != len(self.portions):
            raise ValueError("a portion is declared once")
        return self


class ExpiredLossRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lot_id: uuid.UUID


class ListSeparationsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=LOT_SEARCH_MAX_LENGTH)] = None
    status: Literal["valid", "expiring", "expired", "unlotted"] | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class SeparationEntryOut(BaseModel):
    lot: LotRefOut | None  # null = "Sem lote"
    portions_label: str | None  # "Porções 1 e 2 de 4", "Porção 3 de 5"; null for unlotted or a quantity
    quantity: Decimal  # remaining separated, display unit
    status: LotStatus | None  # valid · expiring · expired; null for unlotted
    use_first: bool  # the entry an order consumes first ("Use primeiro")
    separated_at: datetime  # oldest active separation of the entry ("Separado há")
    created_by_name: str


class SeparationGroupOut(BaseModel):
    item: LotItemOut
    separated_valid: Decimal  # display unit
    requested: Decimal  # active reservations of the item (pending orders), display unit
    requested_by: list[str]  # reservation codes: "OP-2026-091"
    missing: Decimal  # max(requested − separated_valid, 0)
    entries: list[SeparationEntryOut]  # unlotted first, then by expiry (PVPS)


class SeparationsSummaryOut(BaseModel):
    items_count: int  # items with an active separation
    short_items_count: int  # items with missing > 0
    expired_count: int  # entries with expired separated


class SeparationResultOut(BaseModel):
    separation_ids: list[uuid.UUID]
    lot: LotOut | None
    item_separated_quantity: Decimal  # display unit


class ReturnResultOut(BaseModel):
    lot: LotOut | None
    leftovers: list[LotPortionOut]  # new portions in "label_pending" (decision 80)
