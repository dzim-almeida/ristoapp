"""Item groups (Inventory 46 §5)."""

import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from src.core.schemas import PaginationParams
from src.modules.inventory.constants import GROUP_NAME_MAX_LENGTH
from src.modules.inventory.normalization import clean_name
from src.modules.inventory.schemas.categories import CategoryName

GroupName = Annotated[
    str,
    BeforeValidator(clean_name),
    StringConstraints(min_length=1, max_length=GROUP_NAME_MAX_LENGTH),
]


class ListGroupsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=GROUP_NAME_MAX_LENGTH)] = None
    counts_in_cmv: bool | None = None  # None: every group (Inventory 50, L2)

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class CreateGroupRequest(BaseModel):
    # No company_id, created_by nor is_system: the system group is never created by the API
    model_config = ConfigDict(extra="forbid")

    name: GroupName


class UpdateGroupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: GroupName


class GroupCmvRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    counts_in_cmv: StrictBool


class LinkGroupCategoryRequest(BaseModel):
    """Either creates the category and links it (name) or links an existing one (category_id)."""

    model_config = ConfigDict(extra="forbid")

    name: CategoryName | None = None
    category_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def exactly_one(self) -> Self:
        if (self.name is None) == (self.category_id is None):
            raise ValueError("send either name or category_id")
        return self


class GroupOut(BaseModel):
    id: uuid.UUID
    name: str
    is_system: bool
    counts_in_cmv: bool  # decision 179 of the CMV groups agreement
    category_count: int  # linked categories, active and inactive
    item_count: int  # items of the group, active and inactive
    created_at: datetime
    updated_at: datetime


class GroupOptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    is_system: bool


class GroupCategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    item_count: int  # items of THIS group with this category


class GroupDetailOut(GroupOut):
    categories: list[GroupCategoryOut]
