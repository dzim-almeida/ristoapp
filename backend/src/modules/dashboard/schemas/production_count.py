"""The production and count section of the dashboard: `GET /dashboard/production-count` (Dashboard 05 §4 and §5).
Both cards follow the last closed cycle, with no menu (decision 121)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from src.modules.dashboard.schemas.cycle import CycleRef


class YieldBlock(BaseModel):
    state: Literal["ready", "no_orders", "no_cycle"]  # no_orders: no completed order in the cycle; no_cycle: no closed cycle yet
    cycle: CycleRef | None  # the last closed cycle; its from_at and to_at feed the shortcut to the orders table
    total: int  # completed orders in the cycle (the M)
    below_planned: int  # the N: variance below zero
    low: int  # variance below -20.00 ("Rendimento baixo")
    slightly_below: int  # between -20.00 and zero, zero excluded
    on_target: int  # zero or more


class ClosingSummary(BaseModel):
    execution_id: uuid.UUID
    code: str  # "CT-0082"
    cut_at: datetime
    day: date  # "29/11"


class ReliabilityBlock(BaseModel):
    state: Literal["ready", "no_closing"]  # no_closing: no complete closing validated yet
    closing: ClosingSummary | None  # the newest complete, not reversed closing (decision 111)
    surplus_value: Decimal | None  # R$ "Sobras encontradas"; None when the closing ends no closed cycle
    counted_items: int  # "Insumos contados no fechamento"
    cost_missing_items: int  # "Insumos sem custo (valem zero)"


class ProductionCountOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    generated_at: datetime
    yield_: YieldBlock = Field(serialization_alias="yield")  # serialized as "yield"
    reliability: ReliabilityBlock
