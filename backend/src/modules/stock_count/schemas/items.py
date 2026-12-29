"""Bodies of the item routes (Stock-Count 05 §5).

Blind count (decision 8): `ItemOpenOut` is the only schema with `expected`, and the server picks
it only for an open execution in progress. Every other answer is `ItemOut`, which has no expected
balance, cost nor difference: the field does not exist, it is not null.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.schemas import PaginationParams
from src.core.validators.types import DecimalText
from src.modules.inventory.public import Unit
from src.modules.stock_count.constants import (
    LABEL_NUMBER_MAX,
    LABEL_TEXT_MAX_LENGTH,
    MEASUREMENTS_PER_ITEM_MAX,
    REASON_MAX_LENGTH,
    REASON_MIN_LENGTH,
)
from src.modules.stock_count.database.model import ItemStatus
from src.modules.stock_count.schemas.common import RefOut, SearchText

MeasurementQuantity = Annotated[Decimal, DecimalText, Field(ge=0, le=Decimal("99999999.999"), decimal_places=3)]


class MeasurementIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: MeasurementQuantity  # zero is a valid, explicit measurement
    unit: Unit | None = None  # exactly one of unit and package_id
    package_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def unit_or_package(self) -> "MeasurementIn":
        if (self.unit is None) == (self.package_id is None):
            raise ValueError("send exactly one of unit and package_id")
        return self


class SaveMeasurementsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    # Empty only for a semi-prepared item: nothing without a lot (Stock-Count 15 §6.3)
    measurements: Annotated[list[MeasurementIn], Field(max_length=MEASUREMENTS_PER_ITEM_MAX)]
    restart: bool = False  # drop what was measured and take another marker (decision 108)


class CountLabelRequest(BaseModel):
    """A label by its typed code, or by what its QR carries; the weight only for the pot of a whole lot."""

    model_config = ConfigDict(extra="forbid")

    code: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=LABEL_TEXT_MAX_LENGTH)] = None
    lot_id: uuid.UUID | None = None
    portion_number: Annotated[int | None, Field(ge=1, le=LABEL_NUMBER_MAX)] = None
    weight: MeasurementQuantity | None = None  # zero is an empty pot
    weight_unit: Unit | None = None

    @model_validator(mode="after")
    def one_way(self) -> "CountLabelRequest":
        by_qr = self.lot_id is not None and self.portion_number is not None
        partial_qr = (self.lot_id is None) != (self.portion_number is None)
        if partial_qr or (self.code is not None) == by_qr:
            raise ValueError("send the code, or the lot and the portion number")
        return self


class ExcludeItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]


class ListItemsQuery(PaginationParams):
    """Order: the frozen position."""

    model_config = ConfigDict(extra="forbid")

    group_id: uuid.UUID | None = None  # frozen group of the execution
    status: ItemStatus | None = None
    search: SearchText = None  # name (no accents) or SKU of the frozen copy
    moved: bool | None = None


class MeasurementOut(BaseModel):
    id: uuid.UUID
    position: int
    quantity: Decimal  # as typed, 3 places
    unit: str | None
    package: RefOut | None
    applied_factor: Decimal  # 4 places
    created_by_name: str
    created_at: datetime


class PackageOut(BaseModel):
    id: uuid.UUID
    name: str
    factor: Decimal  # base units per package, 4 places


class ItemInfoOut(BaseModel):
    """Frozen copies of the item, plus its active packages read now."""

    id: uuid.UUID
    name: str
    sku: str | None
    category: str
    kind: str
    unit: str
    base_unit: str
    packages: list[PackageOut]


class ExcludedOut(BaseModel):
    reason: str
    by: str
    at: datetime


class ExecutionStatusRefOut(BaseModel):
    id: uuid.UUID
    code: str
    status: str


class CookItemOut(BaseModel):
    """An item for the cook: never `expected` (even in an open count) nor the other open counts (decision 190)."""

    id: uuid.UUID
    position: int
    item: ItemInfoOut
    status: str
    version: int
    groups: list[RefOut]
    measurements: list[MeasurementOut]
    total: Decimal | None  # display unit, 3 places; None without parts
    excluded: ExcludedOut | None
    measured_at: datetime | None  # the first save (decision 108)
    labels_read: int
    pots_weighed: int  # whole-lot labels read with a weight in this round (count decision 120)
    moved_during_count: bool


class ItemOut(CookItemOut):
    other_executions: list[ExecutionStatusRefOut]


class ItemOpenOut(ItemOut):
    expected: Decimal  # balance of the marker (of the opening, before the first save) in the display unit, 3 places (open count only)


class CountLabelOut(BaseModel):
    """A label in a count. No quantity of the label: it is not checked (decision 110)."""

    portion_id: uuid.UUID
    lot_id: uuid.UUID
    lot_code: str
    label: str
    label_code: str
    portioning: str
    read_at: datetime | None  # None: expected and not read (open count only)
    read_by_name: str | None
    weight: Decimal | None  # display unit; the pot of a whole lot
    already_used: bool  # decision 112


class ItemRefOut(BaseModel):
    id: uuid.UUID  # the count item
    name: str
    status: str
    version: int


class CountLabelReadOut(BaseModel):
    """A label read in the count, with the item it went to: that item is now counted (decision 110,
    revision 6)."""

    label: CountLabelOut
    item: ItemRefOut
