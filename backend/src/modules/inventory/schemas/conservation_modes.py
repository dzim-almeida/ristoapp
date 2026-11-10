"""Schemas of the conservation modes (Inventory 16 §5; production decisions 52 and 53)."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from src.core.schemas import PaginationParams
from src.modules.inventory.constants import (
    CONSERVATION_MODE_NAME_MAX_LENGTH,
    HOURS_PER_DAY,
    SHELF_LIFE_HOURS_MAX,
    TEMPERATURE_RANGE_MAX_LENGTH,
)
from src.modules.inventory.normalization import clean_name
from src.modules.inventory.schemas.categories import CategoryStatus

ConservationModeName = Annotated[
    str,
    BeforeValidator(clean_name),
    StringConstraints(min_length=1, max_length=CONSERVATION_MODE_NAME_MAX_LENGTH),
]
# Printed on the label as typed ("até 4 °C"); only the ends are trimmed
TemperatureRange = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TEMPERATURE_RANGE_MAX_LENGTH)
]


class ShelfLifeUnit(StrEnum):
    HOURS = "hours"
    DAYS = "days"


def to_hours(value: int, unit: ShelfLifeUnit) -> int:
    return value * HOURS_PER_DAY if unit == ShelfLifeUnit.DAYS else value


def check_shelf_life_hours(hours: int) -> int:
    """1 hour to 365 days (decision 53); the message is for developers (422 VALIDATION_ERROR)."""
    if not 1 <= hours <= SHELF_LIFE_HOURS_MAX:
        raise ValueError("a shelf life goes from 1 hour to 365 days")
    return hours


class ShelfLifeRequest(BaseModel):
    """A period typed as hours or days; stored in hours (D1)."""

    model_config = ConfigDict(extra="forbid")

    value: Annotated[int, Field(ge=1, strict=True)]
    unit: ShelfLifeUnit

    @model_validator(mode="after")
    def within_limit(self) -> Self:
        check_shelf_life_hours(self.hours)
        return self

    @property
    def hours(self) -> int:
        return to_hours(self.value, self.unit)


class ShelfLifeOut(BaseModel):
    value: int
    unit: ShelfLifeUnit  # days when the hours divide by 24, else hours (D1)
    hours: int


def shelf_life_out(hours: int) -> ShelfLifeOut:
    if hours % HOURS_PER_DAY == 0:
        return ShelfLifeOut(value=hours // HOURS_PER_DAY, unit=ShelfLifeUnit.DAYS, hours=hours)
    return ShelfLifeOut(value=hours, unit=ShelfLifeUnit.HOURS, hours=hours)


def describe_shelf_life(hours: int) -> str:
    """PT-BR text of a period for end-user messages: "6 horas", "1 dia", "5 dias"."""
    out = shelf_life_out(hours)
    if out.unit == ShelfLifeUnit.DAYS:
        return f"{out.value} {'dia' if out.value == 1 else 'dias'}"
    return f"{out.value} {'hora' if out.value == 1 else 'horas'}"


class CreateConservationModeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ConservationModeName
    temperature_range: TemperatureRange
    default_shelf_life: ShelfLifeRequest
    max_shelf_life: ShelfLifeRequest | None = None


class UpdateConservationModeRequest(BaseModel):
    """Partial; `max_shelf_life: null` removes the ceiling. Absent fields stay as they are."""

    model_config = ConfigDict(extra="forbid")

    name: ConservationModeName | None = None
    temperature_range: TemperatureRange | None = None
    default_shelf_life: ShelfLifeRequest | None = None
    max_shelf_life: ShelfLifeRequest | None = None

    @model_validator(mode="after")
    def only_the_ceiling_takes_null(self) -> Self:
        for field in ("name", "temperature_range", "default_shelf_life"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class UpdateConservationModeStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class ListConservationModesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=CONSERVATION_MODE_NAME_MAX_LENGTH)
    ] = None
    status: CategoryStatus | None = None  # active · inactive; none = both

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class ConservationModeOut(BaseModel):
    id: uuid.UUID
    name: str
    temperature_range: str
    default_shelf_life: ShelfLifeOut
    max_shelf_life: ShelfLifeOut | None
    is_active: bool
    recipe_count: int  # recipes that use it now ("Fichas" column)
    created_at: datetime
    updated_at: datetime


class ConservationModeOptionOut(BaseModel):
    id: uuid.UUID
    name: str
    temperature_range: str
    default_shelf_life: ShelfLifeOut
    max_shelf_life: ShelfLifeOut | None


class SuggestedConservationModesOut(BaseModel):
    created: list[ConservationModeOut]
    skipped: list[str]  # names that already existed
