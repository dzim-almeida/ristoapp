"""Bodies of the routine routes (Stock-Count 03 §5)."""

import uuid
from datetime import date, datetime, time
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.schemas import PaginationParams
from src.modules.stock_count.constants import NAME_MAX_LENGTH, ROUTINE_GROUPS_MAX, TEXT_MAX_LENGTH
from src.modules.stock_count.database.model import Frequency, Modality
from src.modules.stock_count.schemas.common import RefOut, SearchText


def _blank_to_none(value: str | None) -> str | None:
    return value or None


RoutineName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=NAME_MAX_LENGTH)]
Instructions = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=TEXT_MAX_LENGTH)] | None,
    AfterValidator(_blank_to_none),
]
Weekday = Annotated[int, Field(ge=1, le=7)]  # ISO: 1 = Monday (Stock-Count 01 D9)
MonthDay = Annotated[int, Field(ge=1, le=31)]
GroupIds = Annotated[list[uuid.UUID], Field(max_length=ROUTINE_GROUPS_MAX)]


def calendar_problem(frequency: Frequency, weekdays: list[int] | None, month_day: int | None) -> str | None:
    """Why a calendar is incoherent (decision 19), or None. The field is the one to fix."""
    if frequency is Frequency.WEEKLY and not weekdays:
        return "weekdays"
    if frequency is not Frequency.WEEKLY and weekdays is not None:
        return "weekdays"
    if (frequency is Frequency.MONTHLY) != (month_day is not None):
        return "month_day"
    return None


def _no_repetition(values: list | None, field: str) -> None:
    if values is not None and len(set(values)) != len(values):
        raise ValueError(f"{field} has repeated values")


class RoutineBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: RoutineName
    instructions: Instructions = None
    default_responsible_id: uuid.UUID
    modality: Modality = Modality.BLIND
    frequency: Frequency
    weekdays: list[Weekday] | None = None  # weekly only, distinct
    month_day: MonthDay | None = None  # monthly only
    scheduled_time: time  # local
    all_items: bool = False  # in the place of the groups (decision 136)
    group_ids: GroupIds = []

    @model_validator(mode="after")
    def coherent(self) -> "RoutineBody":
        _no_repetition(self.weekdays, "weekdays")
        _no_repetition(self.group_ids, "group_ids")
        if self.all_items == bool(self.group_ids):
            raise ValueError("send the groups, or all_items without groups")
        problem = calendar_problem(self.frequency, self.weekdays, self.month_day)
        if problem:
            raise ValueError(f"{problem} does not match the frequency")
        return self


class CreateRoutineRequest(RoutineBody):
    starts_on: date | None = None  # default: today in the routine's time zone


class UpdateRoutineRequest(BaseModel):
    """PATCH: every field optional; the calendar is checked on the resulting routine (service)."""

    model_config = ConfigDict(extra="forbid")

    name: RoutineName | None = None
    instructions: Instructions = None
    default_responsible_id: uuid.UUID | None = None
    modality: Modality | None = None
    frequency: Frequency | None = None
    weekdays: list[Weekday] | None = None  # null clears
    month_day: MonthDay | None = None  # null clears
    scheduled_time: time | None = None
    starts_on: date | None = None
    all_items: bool | None = None  # true drops the groups; false needs them
    group_ids: GroupIds | None = None

    @model_validator(mode="after")
    def no_null_for_required(self) -> "UpdateRoutineRequest":
        required = ("name", "default_responsible_id", "modality", "frequency", "scheduled_time", "starts_on", "all_items", "group_ids")
        for field in required:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        _no_repetition(self.weekdays, "weekdays")
        _no_repetition(self.group_ids, "group_ids")
        if self.all_items is True and self.group_ids:
            raise ValueError("all_items goes without groups")
        if self.all_items is not True and self.group_ids == []:
            raise ValueError("group_ids cannot be empty")
        return self


class RoutinePreviewRequest(BaseModel):
    """Nothing is saved; the groups may be missing while the form is half filled."""

    model_config = ConfigDict(extra="forbid")

    frequency: Frequency
    weekdays: list[Weekday] | None = None
    month_day: MonthDay | None = None
    starts_on: date | None = None
    all_items: bool = False
    group_ids: GroupIds = []

    @model_validator(mode="after")
    def coherent(self) -> "RoutinePreviewRequest":
        _no_repetition(self.weekdays, "weekdays")
        problem = calendar_problem(self.frequency, self.weekdays, self.month_day)
        if problem:
            raise ValueError(f"{problem} does not match the frequency")
        return self


class RoutineStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["active", "paused"]


class ListRoutinesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    search: SearchText = None  # routine name, group name or item name
    group_id: uuid.UUID | None = None
    status: Literal["active", "paused", "all"] = "all"
    frequency: Frequency | None = None
    responsible_id: uuid.UUID | None = None


class RoutineGroupOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool


class ExecutionRefOut(BaseModel):
    id: uuid.UUID
    code: str
    status: str


class RoutineListOut(BaseModel):
    id: uuid.UUID
    name: str
    status: str
    modality: str
    frequency: str
    weekdays: list[int] | None
    month_day: int | None
    scheduled_time: time
    timezone: str
    default_responsible: RefOut
    all_items: bool
    groups: list[RoutineGroupOut]
    unique_item_count: int  # of all items: as many as a count started now would have
    next_date: date | None
    overdue_date: date | None
    startable_date: date | None
    can_start: bool
    not_performed_count: int
    open_execution: ExecutionRefOut | None
    last_changed_by_name: str


class RoutineOut(RoutineListOut):
    instructions: str | None
    starts_on: date
    modality_locked: bool
    created_at: datetime
    updated_at: datetime


class RoutinePreviewOut(BaseModel):
    next_dates: list[date]
    group_count: int
    unique_item_count: int
    shared_item_count: int
    too_large: bool


class ResponsibleOut(BaseModel):
    id: uuid.UUID  # the user's id: what responsible_id asks for
    name: str
    role: Literal["admin", "stockist"]
