"""The stock section of the dashboard: `GET /dashboard/stock` (Dashboard 03 §5). Today's position, no cycle."""

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class CategorySlice(BaseModel):
    category_id: uuid.UUID
    name: str
    value: Decimal  # R$, 2 places: the known part
    share_percent: Decimal | None  # value / total_value x 100, 1 place; None when total_value is zero
    items_with_balance: int
    items_without_cost: int  # balance above zero and no average cost


class LastCompleteCount(BaseModel):
    """The newest closing that is complete and not reversed (decision 111)."""

    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    day: date  # operational day of the cut: "última contagem completa em 29/11"


class StockValueBlock(BaseModel):
    as_of: datetime  # the instant of the position (UTC)
    total_value: Decimal
    items_with_balance: int
    items_without_cost: int  # the coverage warning (decision 10)
    last_complete_count: LastCompleteCount | None  # None without a complete closing
    categories: list[CategorySlice]  # highest value first; empty when there is no stock


class BelowMinimumBlock(BaseModel):
    total: int  # the pill "12 insumos"
    out_of_stock: int  # "Zerados": only the ones with a minimum (decision 77)
    below_minimum_with_balance: int  # "Com saldo, abaixo do mínimo"


class ExpiryBlock(BaseModel):
    as_of: datetime
    expired: int
    within_24h: int
    in_2_to_3_days: int
    expiring_total: int  # within_24h + in_2_to_3_days: the "2 lotes a vencer" pill (decision 44)


class StockOut(BaseModel):
    generated_at: datetime
    value: StockValueBlock
    below_minimum: BelowMinimumBlock
    expiry: ExpiryBlock
