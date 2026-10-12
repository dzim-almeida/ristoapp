import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, StrictBool, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.constants import CATEGORY_NAME_MAX_LENGTH
from src.modules.inventory.normalization import clean_name

# Cleaned before the length check: "  Carnes   Bovinas " is measured as "Carnes Bovinas"
CategoryName = Annotated[
    str,
    BeforeValidator(clean_name),
    StringConstraints(min_length=1, max_length=CATEGORY_NAME_MAX_LENGTH),
]


class CategoryStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ListCategoriesQuery(PaginationParams):
    """Filters of GET /categories. FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=CATEGORY_NAME_MAX_LENGTH)
    ] = None
    status: CategoryStatus | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class CreateCategoryRequest(BaseModel):
    # No company_id nor created_by: they come from the token
    model_config = ConfigDict(extra="forbid")

    name: CategoryName


class UpdateCategoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: CategoryName


class UpdateCategoryStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool  # the screen always sends a boolean


class CategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    item_count: int  # active and inactive items (Inventory 02)
    created_at: datetime
    updated_at: datetime


class CategoryOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class SuggestedCategoriesOut(BaseModel):
    created: list[CategoryOut]
    skipped: list[str]
