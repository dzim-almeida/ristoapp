"""GET /dashboard/purchases, /dashboard/prices and /dashboard/suppliers: what was bought, at which price and from whom
(Dashboard 05 §5)."""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from src.core.schemas import PaginationParams
from src.modules.dashboard.schemas.common import PeriodQuery, RefOut, SearchText
from src.modules.inventory.public import Unit


class ComparisonOut(BaseModel):
    """What "Antes" is, for "Comparado com ..."."""

    kind: Literal["previous_period", "last_cycle", "last_purchase", "previous_purchase"]
    cycles: int  # previous_period of cycles; 0 otherwise
    first_month: str | None
    last_month: str | None
    year: int | None
    before_day: date | None  # last_purchase: "a última compra antes de 03/12"


class PriceRowOut(BaseModel):
    item: RefOut
    unit: Unit  # display unit: "por kg"
    previous_price: Decimal  # R$ per unit, 4 places
    price: Decimal
    change_percent: Decimal  # 1 place, signed
    quantity: Decimal  # bought in the period, in the unit, 3 places
    difference: Decimal  # R$, signed: above zero = "a mais"
    previous_date: date | None  # filled when "Antes" is the last purchase and not the previous period


class PricesOut(BaseModel):
    comparison: ComparisonOut
    rows: list[PriceRowOut]  # up to 5
    total_items: int


class OverpaidItemOut(BaseModel):
    item: RefOut
    unit: Unit
    supplier: RefOut
    price: Decimal
    quantity: Decimal
    purchases: int  # "em 3 compras"
    reference_supplier: RefOut
    reference_price: Decimal
    reference_date: date | None  # filled when the other one sold only before the period
    overpaid_value: Decimal


class SupplierRowOut(BaseModel):
    supplier: RefOut | None  # None: "Sem fornecedor"
    purchases_value: Decimal
    percent: Decimal | None
    overpaid_value: Decimal | None  # None: "Sem comparação"
    overpaid_items: list[OverpaidItemOut]  # up to 5, largest first
    overpaid_items_total: int


class OtherSuppliersOut(BaseModel):
    suppliers: int
    purchases_value: Decimal
    percent: Decimal | None


class SuppliersOut(BaseModel):
    total: Decimal
    rows: list[SupplierRowOut]  # up to 5
    others: OtherSuppliersOut | None
    without_supplier: OtherSuppliersOut | None  # suppliers = 0
    overpaid_value: Decimal | None  # None: nothing to compare
    overpaid_items_total: int  # an item dearer at two suppliers counts once
    top_overpaid: OverpaidItemOut | None  # the sentence under the ring


class PurchasesOut(BaseModel):
    prices: PricesOut | None  # both None in an empty period
    suppliers: SuppliersOut | None


class PricesSort(StrEnum):
    DIFFERENCE_DESC = "-difference"  # by its size, up or down
    CHANGE_DESC = "-change_percent"
    CHANGE = "change_percent"
    NAME = "name"


class PricesQuery(PeriodQuery, PaginationParams):
    """Filters of GET /prices. FastAPI takes a single query model, so it carries the period and the page too."""

    search: SearchText = None
    direction: Literal["up", "down"] | None = None
    sort: PricesSort = PricesSort.DIFFERENCE_DESC


class SuppliersSort(StrEnum):
    PURCHASES_DESC = "-purchases_value"
    OVERPAID_DESC = "-overpaid_value"
    NAME = "name"


class SuppliersQuery(PeriodQuery, PaginationParams):
    """Filters of GET /suppliers, as in PricesQuery."""

    search: SearchText = None
    sort: SuppliersSort = SuppliersSort.PURCHASES_DESC
