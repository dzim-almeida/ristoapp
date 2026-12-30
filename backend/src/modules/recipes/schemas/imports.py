"""Responses of the import of recipes (Tech-spec 26 §5). Decimals go as text, as in the rest of the API."""

import uuid
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from src.modules.inventory.public import ShelfLifeOut, Unit


class ImportStatus(StrEnum):
    READY = "ready"
    WARNING = "warning"  # enters, worth a look
    ERROR = "error"  # does not enter
    EXISTING = "existing"  # ignored


class ImportIssueOut(BaseModel):
    sheet: str  # "Ingredientes"
    lines: list[int]  # spreadsheet lines, ascending
    field: str | None  # column title; None = the whole line
    message: str


class ImportBlockOut(BaseModel):
    """A production of the file this recipe uses and that can't enter."""

    id: int
    name: str
    line: int  # line of Ingredientes
    error_count: int  # its own errors; 0 = it is blocked by another production


class ImportLineOut(BaseModel):
    name: str
    from_file: bool
    sheet_quantity: Decimal  # gross as in the spreadsheet, 3 places
    sheet_unit: Unit
    unit: Unit
    gross_quantity: Decimal  # as it will be saved
    net_quantity: Decimal
    correction_factor: Decimal  # 2 places


class ImportSplitMoneyOut(BaseModel):
    sheet: Decimal
    value: Decimal  # as it will be saved


class ImportShelfLifeOut(BaseModel):
    mode: str
    shelf_life: ShelfLifeOut
    is_mode_default: bool  # the period was empty


class ImportExistingOut(BaseModel):
    id: uuid.UUID
    is_active: bool


class ImportRecipeOut(BaseModel):
    """A value that couldn't be read is null, with the reason in `errors`."""

    id: int  # 1.. in the order of the file, productions first
    line: int
    name: str
    category: str | None  # name in the system when found, else as typed
    status: ImportStatus
    items_count: int
    items: list[ImportLineOut]  # only the lines that could be read
    uses: list[int]  # ids of the productions of the file, direct
    errors: list[ImportIssueOut]
    blocked_by: list[ImportBlockOut]
    warnings: list[ImportIssueOut]
    existing: ImportExistingOut | None


class ImportProductionOut(ImportRecipeOut):
    yield_quantity: Decimal | None
    control_unit: Unit | None
    portions: int | None
    shelf_lives: list[ImportShelfLifeOut]
    labor_cost: Decimal | None
    losses_cost: Decimal | None
    min_stock: Decimal | None
    max_stock: Decimal | None


class ImportDishOut(ImportRecipeOut):
    batch_dishes: int | None  # "Rende quantos pratos"
    menu_price: Decimal | None
    markup: Decimal | None
    is_default_markup: bool
    labor_cost: ImportSplitMoneyOut | None
    additional_costs: ImportSplitMoneyOut | None


class ImportMissingItemOut(BaseModel):
    name: str  # as first typed
    recipes: list[str]
    lines: list[int]


class ImportPreviewOut(BaseModel):
    file_hash: str
    productions: list[ImportProductionOut]
    dishes: list[ImportDishOut]
    missing_items: list[ImportMissingItemOut]
    unassigned: list[ImportIssueOut]  # lines that belong to no recipe of the file (Tech-spec 26 D4)


class ImportPendingLimitsOut(BaseModel):
    item_id: uuid.UUID
    name: str
    missing_min: bool
    missing_max: bool


class ImportPendingCostOut(BaseModel):
    """An item without average cost. The productions aren't here: their cost comes from their items."""

    item_id: uuid.UUID
    name: str
    recipes: list[str]  # created recipes that use it directly


class ImportConfirmOut(BaseModel):
    productions_created: int
    dishes_created: int
    pending_limits: list[ImportPendingLimitsOut]
    pending_costs: list[ImportPendingCostOut]
