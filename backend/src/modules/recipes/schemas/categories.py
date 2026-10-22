import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, StrictBool, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.modules.inventory.public import clean_name
from src.modules.recipes.constants import CATEGORY_NAME_MAX_LENGTH

# Cleaned before the length check, with the inventory's rules (tech-spec decision 13)
RecipeCategoryName = Annotated[
    str,
    BeforeValidator(clean_name),
    StringConstraints(min_length=1, max_length=CATEGORY_NAME_MAX_LENGTH),
]


class RecipeCategoryStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ListRecipeCategoriesQuery(PaginationParams):
    """Filters of GET /categories. FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=CATEGORY_NAME_MAX_LENGTH)
    ] = None
    status: RecipeCategoryStatus | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class CreateRecipeCategoryRequest(BaseModel):
    # No company_id nor created_by: they come from the token
    model_config = ConfigDict(extra="forbid")

    name: RecipeCategoryName


class UpdateRecipeCategoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RecipeCategoryName


class UpdateRecipeCategoryStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool  # the screen always sends a boolean


class RecipeCategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    recipe_count: int  # active and inactive recipes (Tech-spec 02 §6.8)
    created_at: datetime
    updated_at: datetime


class RecipeCategoryOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class SuggestedRecipeCategoriesOut(BaseModel):
    created: list[RecipeCategoryOut]
    skipped: list[str]
