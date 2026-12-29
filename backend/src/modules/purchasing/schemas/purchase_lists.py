"""Schemas of the purchase lists (Purchasing 10 §5). The helpers (strip, blank to None, field errors) come
from the schemas of the purchases of this module; the frequency and the status live in the model."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from src.core.schemas import PaginationParams
from src.modules.purchasing.constants import PURCHASE_LIST_ITEMS_MAX
from src.modules.purchasing.database.model import PurchaseListFrequency, PurchaseListStatus, ReferenceSource
from src.modules.purchasing.schemas.purchases import (
    ItemRefOut,
    OrderSupplierOut,
    PackageRefOut,
    PurchaseDescription,
    PurchaseDisplayStatus,
    PurchaseName,
    SearchText,
    SuggestionSource,
    blank_to_none,
    field_error,
)

Weekday = Annotated[int, Field(ge=1, le=7)]  # ISO: 1 = Monday
MonthDay = Annotated[int, Field(ge=1, le=31)]
PurchaseListName = PurchaseName  # 2 to 120 after strip, as the purchase (it becomes the draft's name)
ItemIds = Annotated[list[uuid.UUID], Field(min_length=1, max_length=PURCHASE_LIST_ITEMS_MAX)]


def calendar_problem(frequency: PurchaseListFrequency | str, weekdays: list[int] | None, month_day: int | None) -> str | None:
    """Why a calendar is incoherent, or None. The field is the one to fix (as the Contagem rule)."""
    frequency = PurchaseListFrequency(frequency)
    if frequency is PurchaseListFrequency.WEEKLY and not weekdays:
        return "weekdays"
    if frequency is not PurchaseListFrequency.WEEKLY and weekdays is not None:
        return "weekdays"
    if (frequency is PurchaseListFrequency.MONTHLY) != (month_day is not None):
        return "month_day"
    return None


def _no_repetition(title: str, field: str, values: list | None) -> None:
    if values is not None and len(set(values)) != len(values):
        raise field_error(title, (field,), "Há valores repetidos.", values)


class CreatePurchaseListRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PurchaseListName
    description: Annotated[PurchaseDescription | None, BeforeValidator(blank_to_none)] = None
    frequency: PurchaseListFrequency
    weekdays: list[Weekday] | None = None  # weekly only, distinct (stored ascending)
    month_day: MonthDay | None = None  # monthly only
    starts_on: date | None = None  # default: today in the list's time zone; never before today
    item_ids: ItemIds  # each item once; the order is the position

    @model_validator(mode="after")
    def coherent(self) -> Self:
        title = type(self).__name__
        _no_repetition(title, "weekdays", self.weekdays)
        _no_repetition(title, "item_ids", self.item_ids)
        problem = calendar_problem(self.frequency, self.weekdays, self.month_day)
        if problem:
            raise field_error(title, (problem,), "Não combina com a frequência.", getattr(self, problem))
        return self


class UpdatePurchaseListRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime
    name: PurchaseListName | None = None  # explicit null -> 422
    description: Annotated[PurchaseDescription | None, BeforeValidator(blank_to_none)] = None  # explicit null clears
    frequency: PurchaseListFrequency | None = None  # explicit null -> 422
    weekdays: list[Weekday] | None = None  # explicit null clears
    month_day: MonthDay | None = None  # explicit null clears
    starts_on: date | None = None  # explicit null -> 422
    status: PurchaseListStatus | None = None  # explicit null -> 422
    item_ids: ItemIds | None = None  # the full list; explicit null -> 422
    # When frequency, weekdays or month_day comes, the calendar that results (body over the stored one)
    # is checked in the service with `calendar_problem` -> 422 VALIDATION_ERROR with the field

    @model_validator(mode="after")
    def no_null_for_required(self) -> Self:
        title = type(self).__name__
        for name in ("name", "frequency", "starts_on", "status", "item_ids"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise field_error(title, (name,), "Este campo não pode ser nulo.", None)
        _no_repetition(title, "weekdays", self.weekdays)
        _no_repetition(title, "item_ids", self.item_ids)
        return self


class ListPurchaseListsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: PurchaseListStatus | None = None
    search: SearchText = None  # the name, without accents


# --- out ---------------------------------------------------------------------------------------


class PurchaseListLineProblem(StrEnum):
    """What "Fazer compra" will do with the item today (Purchasing 11 §6.2)."""

    ITEM_INACTIVE = "item_inactive"  # "Insumo inativo: não entra na compra"
    SUPPLIER_UNAVAILABLE = "supplier_unavailable"  # "Fornecedor inativo: entra sem fornecedor" (unlinked or inactive)


class PurchaseListLastPurchaseOut(BaseModel):
    """The last purchase of the item (the latest Entrada not reversed), in the display unit."""

    quantity_display: Decimal  # 3 places
    unit_price: Decimal  # R$ per display unit, 4 places
    date: datetime  # received_at of that Entrada


class PurchaseListItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemRefOut  # read now from the stock (the list is a template, not a frozen copy)
    category: str  # as PurchaseItemOptionOut
    balance: Decimal  # display unit, 3 places
    packages: list[PackageRefOut]  # active ones, by name
    supplier: OrderSupplierOut | None  # the one shown: the supplier of the last purchase, or the cheapest link (D6)
    supplier_source: SuggestionSource | None
    reference_price: Decimal | None  # now, per display unit, 4 places
    reference_source: ReferenceSource | None
    last_purchase: PurchaseListLastPurchaseOut | None  # None for an item never bought
    problem: PurchaseListLineProblem | None
    # The projection of LineStockOut, so "Fazer compra" shows the daily use and forecast before the draft is saved
    projected_balance: Decimal | None  # 3 places; None without a consumption base
    daily_consumption: Decimal | None  # display unit per day, 3 places; None without a consumption base
    coverage_days: Decimal | None  # 1 place; None without a consumption base or with no consumption


class PurchaseListLastOrderOut(BaseModel):
    """Revision 2: the last purchase made from the list (never a draft)."""

    id: uuid.UUID
    code: str  # "CP-0041"
    status: PurchaseDisplayStatus  # placed | completed | cancelled
    receiving: bool  # placed with an item received
    date: datetime  # placed_at


class PurchaseListDetailOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    frequency: PurchaseListFrequency
    weekdays: list[int] | None
    month_day: int | None
    starts_on: date
    timezone: str  # "America/Sao_Paulo" (D4)
    status: PurchaseListStatus
    next_dates: list[date]  # up to 2 upcoming dates, today included when it is one; [] when inactive (D5)
    due_today: bool  # active and today is a date of the list ("Para hoje")
    items_count: int
    items_with_problem: int
    last_purchase: PurchaseListLastOrderOut | None
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # the token of PATCH
    updated_by_name: str
    items: list[PurchaseListItemOut]  # by position


class PurchaseListRowOut(BaseModel):
    id: uuid.UUID
    name: str
    frequency: PurchaseListFrequency
    weekdays: list[int] | None
    month_day: int | None
    status: PurchaseListStatus
    next_dates: list[date]
    due_today: bool
    items_count: int
    last_purchase: PurchaseListLastOrderOut | None
    supplier_names: list[str]  # distinct, by name, at most 3; the suppliers of the items without problem
    suppliers_count: int
    updated_at: datetime
