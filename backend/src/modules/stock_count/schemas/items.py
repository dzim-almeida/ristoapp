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
from src.modules.stock_count.constants import MEASUREMENTS_PER_ITEM_MAX, REASON_MAX_LENGTH, REASON_MIN_LENGTH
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
    measurements: Annotated[list[MeasurementIn], Field(min_length=1, max_length=MEASUREMENTS_PER_ITEM_MAX)]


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


class ItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemInfoOut
    status: str
    version: int
    groups: list[RefOut]
    measurements: list[MeasurementOut]
    total: Decimal | None  # display unit, 3 places; None without parts
    excluded: ExcludedOut | None
    moved_during_count: bool
    other_executions: list[ExecutionStatusRefOut]


class ItemOpenOut(ItemOut):
    expected: Decimal  # reference balance in the display unit, 3 places (open count only)
