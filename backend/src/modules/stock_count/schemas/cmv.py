"""The CMV by closed cycle (Stock-Count 30 §5; count decisions 85, 146 to 148). Admin only: it has money."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.modules.stock_count.schemas.common import CodeRefOut, RefOut


class CmvQuery(BaseModel):
    """Operational days, both ends included."""

    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class CycleEndOut(BaseModel):
    execution: CodeRefOut  # the closing
    cut_at: datetime
    day: date  # operational day of the cut (4 a.m., count decision 131)


class CyclePartsOut(BaseModel):
    """R$ that left the stock, by part (count decision 85); total = raw_counted − semi_produced +
    semi_out + losses − surpluses + adjustments + others."""

    raw_counted: Decimal
    semi_produced: Decimal
    semi_out: Decimal  # labels read and semi written off by a count
    losses: Decimal  # every waste line: cook, lot, discard and manual
    surpluses: Decimal
    adjustments: Decimal  # stock_adjustment (Inventory 40)
    others: Decimal  # production_use by hand, sale_consumption of the history


class CycleCompositionOut(BaseModel):
    """The CMV of a closed cycle as the report card shows it (Stock-Count 33):
    unexplained + production + adjustments + losses + others − surpluses = total."""

    unexplained: Decimal  # raw_counted − semi_produced: raw that left and did not become semi
    production: Decimal  # semi_out: the semi that left (read and without reading)
    adjustments: Decimal  # stock_adjustment (Inventory 40)
    losses: Decimal  # every waste line
    others: Decimal  # production_use by hand, sale_consumption of the history
    surpluses: Decimal  # count surpluses: they lower the CMV


class CycleRevisionOut(BaseModel):
    kind: Literal["reversal", "closing_reversed", "changed_since_validation"]
    at: datetime
    reason: str | None
    item: RefOut | None  # reversal and changed_since_validation: the stock item
    movement_type: str | None  # reversal: the type of the original line; changed: of the latest line
    value: Decimal | None  # reversal: R$ of the reversal line; changed: CMV now − CMV at the validation


class CycleOut(BaseModel):
    start: CycleEndOut
    end: CycleEndOut
    total: Decimal  # "CMV fechado" (146)
    parts: CyclePartsOut
    opening_value: Decimal  # S0, every item
    entries_value: Decimal  # C: purchases and initial balances
    closing_value: Decimal  # S1
    cost_adjustments_value: Decimal  # A: cost adjustment lines (Inventory 60), signed; out of the CMV (Stock-Count 42)
    stock_value: Decimal  # opening_value + entries_value + cost_adjustments_value: the stock of the cycle
    stock_cmv_percent: Decimal | None  # total / stock_value × 100, one place; None when stock_value <= 0
    composition: CycleCompositionOut
    partial_counts: int  # partial counts validated inside it: the screen explains the average cost (ADR-003 §3)
    revisions: list[CycleRevisionOut]  # oldest first; empty = never revised
    revenue: Decimal | None  # always None while SALES_COMPARISON_ENABLED is off (147)
    cmv_percent: Decimal | None  # idem


class IncompleteCycleOut(BaseModel):
    start: CycleEndOut
    end: CycleEndOut
    missing_items: int  # items without a measurement at either closing; never a value (146)


class CmvCyclesOut(BaseModel):
    start: date
    end: date
    total: Decimal | None  # sum of the closed cycles inside; None without any
    cycles: list[CycleOut]  # closed and whole inside the period, oldest first
    incomplete: list[IncompleteCycleOut]


class CycleItemOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: str
    kind: str
    opening_value: Decimal
    entries_value: Decimal
    cost_adjustments_value: Decimal  # out of the CMV, signed (Stock-Count 42)
    closing_value: Decimal
    cmv: Decimal  # opening + entries + cost adjustments − closing
    parts: CyclePartsOut
    negative: bool  # cmv < 0: a surplus, shown as an alert, never blocking (T8)


class CycleDetailOut(CycleOut):
    items: list[CycleItemOut]  # every item with a line or a balance in the cycle, by name
