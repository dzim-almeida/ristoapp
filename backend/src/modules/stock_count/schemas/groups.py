"""Bodies of the group routes (Stock-Count 02 §5)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictBool, StringConstraints, model_validator

from src.core.schemas import PaginationParams
from src.modules.stock_count.constants import GROUP_ITEMS_MAX, NAME_MAX_LENGTH, TEXT_MAX_LENGTH
from src.modules.stock_count.schemas.common import RefOut, SearchText


def _blank_to_none(value: str | None) -> str | None:
    return value or None


GroupName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=NAME_MAX_LENGTH)]
# Blank or null clears the description
GroupDescription = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] | None,
    AfterValidator(_blank_to_none),
]
GroupItemIds = Annotated[list[uuid.UUID], Field(min_length=1, max_length=GROUP_ITEMS_MAX)]


class ListGroupsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: SearchText = None  # name (no accents), description or an item's name
    category_id: uuid.UUID | None = None  # groups with at least one ACTIVE item of this category
    status: Literal["active", "inactive", "all"] = "all"


class CreateGroupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: GroupName
    description: GroupDescription = None
    item_ids: GroupItemIds  # the order is the group's order


class UpdateGroupRequest(BaseModel):
    """PATCH: only what changes. The name and the items cannot be cleared."""

    model_config = ConfigDict(extra="forbid")

    name: GroupName | None = None
    description: GroupDescription = None
    item_ids: GroupItemIds | None = None

    @model_validator(mode="after")
    def no_null_for_required(self) -> "UpdateGroupRequest":
        for field in ("name", "item_ids"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class GroupStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class GroupListOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    is_active: bool
    item_count: int  # every linked item, active or not (D2)
    routines: list[RefOut]  # up to 3 in the list; all of them in the detail
    routine_count: int
    last_changed_by_name: str
    created_at: datetime
    updated_at: datetime


class GroupItemOut(BaseModel):
    item_id: uuid.UUID
    position: int
    name: str
    sku: str | None
    category: str
    kind: str
    unit: str
    is_active: bool


class GroupOut(GroupListOut):
    active_item_count: int
    items: list[GroupItemOut]


class GroupOptionOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    item_count: int
