"""The financial section of the dashboard: `GET /dashboard/financial` (Dashboard 02 §4 and §5)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator

from src.modules.dashboard.schemas.common import NoComparison, RevisionNote, Variation
from src.modules.dashboard.schemas.cycle import CycleRef


class FinancialQuery(BaseModel):
    """`cmv_cycle` and `losses_cycle` are `CycleRef.execution_id`s: the filter of each card (decision 121)."""

    model_config = ConfigDict(extra="forbid")

    cmv_cycle: uuid.UUID | None = None
    losses_cycle: uuid.UUID | None = None


class _Compared(BaseModel):
    variation: Variation | None
    no_comparison: NoComparison | None  # set exactly when variation is None

    @model_validator(mode="after")
    def _one_of_them(self) -> Self:
        if (self.variation is None) == (self.no_comparison is None):
            raise ValueError("exactly one of variation and no_comparison is set")
        return self


class TopCard(_Compared):
    value: Decimal  # R$, 2 places


class LossesTopCard(TopCard):
    without_value_count: int  # old declarations without a cost, left out of the value (decision 104)


class TopCards(BaseModel):
    cycle: CycleRef  # the last closed cycle: every top card is about it
    cmv: TopCard
    stock_end: TopCard  # closing_value of the cycle
    purchases: TopCard  # purchases only, not the initial balances (decision 98)
    losses: LossesTopCard


class CmvCalculation(BaseModel):
    """"Como o CMV foi calculado": opening + purchases (+ initial balances) - closing = CMV."""

    opening_value: Decimal
    purchases_value: Decimal
    initial_balances_value: Decimal  # zero in nearly every cycle; the screen draws the term only when above zero
    closing_value: Decimal


class CmvBlock(_Compared):
    cycle: CycleRef  # the cycle shown: the chosen one or the last
    is_last_cycle: bool  # for the "Último ciclo" label
    value: Decimal  # CycleOut.total, may be negative (a surplus)
    previous_value: Decimal | None  # CMV of the adjacent previous cycle
    calculation: CmvCalculation
    revision: RevisionNote | None


class LossCategoryOut(BaseModel):
    category: str  # LossCategory value of the inventory (decision 106)
    value: Decimal
    lines: int
    without_value_count: int


class LossesBlock(BaseModel):
    cycle: CycleRef
    is_last_cycle: bool
    total_value: Decimal
    without_value_count: int  # old declarations without a cost, left out of the total
    by_category: list[LossCategoryOut]  # the inventory's order: highest value first


class OpenClosing(BaseModel):
    """The newest validated closing is incomplete (frame S3)."""

    execution_id: uuid.UUID
    missing_items: int


class FinancialOut(BaseModel):
    generated_at: datetime
    state: Literal["ready", "no_cycle"]
    top: TopCards | None  # None with no_cycle
    cmv: CmvBlock | None
    losses: LossesBlock | None
    incomplete_closing: OpenClosing | None  # "Faltam 12 insumos no fechamento" under the top CMV (S3)
