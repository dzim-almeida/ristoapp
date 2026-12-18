"""Schemas of the "Insumos importantes" of the new purchase (Purchasing 03 §5). No quantity and no value
are suggested (Revision 1): the person types the quantity of the line."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from src.modules.purchasing.schemas.purchases import ItemRefOut, SuggestionSource, SupplierRefOut


class ConsumptionBase(StrEnum):
    READY = "ready"  # at least one raw active item has a consumption base
    NONE = "none"  # no raw active item was counted in two validated counts yet: "sem base" on the screen


class RecommendationReason(StrEnum):
    COVERAGE = "coverage"  # projected coverage under the target days
    BELOW_MIN = "below_min"  # projected balance under the minimum stock


class RecommendationWindowOut(BaseModel):
    start: datetime
    end: datetime  # the last cut of the item
    days: Decimal  # 4 places
    cycles: int
    last_count_code: str  # "CT-0042"


class RecommendationOut(BaseModel):
    item: ItemRefOut
    category: str
    balance: Decimal  # display unit, 3 places: the raw balance of the ledger
    projected_balance: Decimal  # display unit, 3 places
    daily_consumption: Decimal  # display unit per day, 3 places
    coverage_days: Decimal  # 1 place
    min_stock: Decimal | None  # display unit, 3 places
    max_stock: Decimal | None
    reasons: list[RecommendationReason]  # why it entered, in this order
    suggested_supplier: SupplierRefOut | None  # pre-fills the supplier of the line the screen adds
    suggested_supplier_source: SuggestionSource | None
    window: RecommendationWindowOut


class RecommendationsOut(BaseModel):
    generated_at: datetime
    window_min_days: int  # 14
    target_days: int  # 7
    consumption_base: ConsumptionBase
    total: int  # items that enter, before the limit
    items: list[RecommendationOut]  # at most 50, lowest coverage first
