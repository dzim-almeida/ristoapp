"""Readings built by hand, for the pure tests of the dashboard."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal as D

from src.modules.dashboard.schemas.cmv import GroupRefOut
from src.modules.stock_count.public import ClosingRef, CmvPath, CycleReading, CycleSalesOut, CycleSalesReading, ItemFigures


def closing(day: date, *, missing: int = 0, code: str = "CT-0001") -> ClosingRef:
    return ClosingRef(
        execution_id=uuid.uuid4(), code=code, cut_at=datetime(day.year, day.month, day.day, 15, tzinfo=UTC), day=day,
        complete=not missing, missing_items=missing, last_sales_day=None,
    )  # fmt: skip


def item(item_id: uuid.UUID, opening, closing_value, *, semi: bool = False, **parts) -> ItemFigures:
    names = ("purchases", "initial_balance", "cost_adjustments", "produced", "losses")
    return ItemFigures(
        item_id=item_id, name="Insumo", is_semi_prepared=semi, opening=D(opening), closing=D(closing_value),
        **{name: D(parts.get(name, 0)) for name in names},
    )  # fmt: skip


def cycle_of(*items: ItemFigures) -> CycleReading:
    """The path does not matter to the groups."""
    end = closing(date(2026, 11, 9))
    return CycleReading(start=end, end=end, items=items, path=CmvPath(D(0), D(0), D(0), D(0), D(0)), sales=None)


def group(name: str, kind: str = "regular") -> GroupRefOut:
    return GroupRefOut(id=uuid.uuid4(), name=name, kind=kind, color_position=1 if kind == "regular" else None)


def sales_of(revenue=None, forecast=None, *, expected=None, **detail) -> CycleSalesReading:
    lists = ("reasons", "unconfirmed_closings", "missing_days", "crossing_postings", "overlaps", "postings_without_value")
    out = CycleSalesOut(
        start=None, end=None, covered_percent=None, **{name: detail.get(name, []) for name in (*lists, "postings_incomplete_value")}
    )
    known = forecast if expected is None else expected
    return CycleSalesReading(
        out, D(revenue) if revenue is not None else None, D(known) if known is not None else None,
        D(forecast) if forecast is not None else None,
    )  # fmt: skip
