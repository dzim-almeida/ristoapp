"""Which complete counts exist, what each one required and the days of sales of each cycle, for the
dashboard (Stock-Count 73). Light reads: nothing here touches the ledger. Exposed by public.py; no
lock and no commit."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import get_item_lineage
from src.modules.sales.public import SalesWindow
from src.modules.stock_count.constants import SALES_COMPARISON_ENABLED, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.services.cycle_sales import window_between
from src.modules.stock_count.services.lineage import merge_scope
from src.modules.stock_count.services.sales_day import operational_day


@dataclass(frozen=True, slots=True)
class ClosingRef:
    """A completed complete count, reversed ones too: an end of a cycle."""

    execution_id: uuid.UUID
    code: str  # "CT-0021"
    cut_at: datetime
    day: date  # operational day of the cut (4 a.m.)
    complete: bool  # every item it required was measured
    missing_items: int  # required and not measured; 0 when complete
    last_sales_day: date | None  # confirmed by the admin (sales decision 205)


@dataclass(frozen=True, slots=True)
class RecordedGroup:
    """The item group of an item as a complete count froze it."""

    id: uuid.UUID
    name: str  # the name at that time


async def get_closings(session: AsyncSession, ctx: TenantContext) -> list[ClosingRef]:
    """The completed complete counts, by cut. A reversed one is still the boundary of two cycles, so it
    stays here, incomplete (Stock-Count 30 D3). Up to three queries, whatever the counts."""
    rows = await repository.completed_closings(session, company_id=ctx.company_id)
    missing: dict[uuid.UUID, set[uuid.UUID]] = {}
    if incomplete := {row.execution_id for row in rows if not row.complete}:
        unmeasured = await repository.unmeasured_items(session, company_id=ctx.company_id, closing_ids=incomplete)
        missing = merge_scope(unmeasured, await get_item_lineage(session, ctx))
    return [
        ClosingRef(
            execution_id=row.execution_id, code=format_code(row.code_number), cut_at=row.cut, day=operational_day(row.cut),
            complete=row.complete, missing_items=len(missing.get(row.execution_id, ())), last_sales_day=row.last_sales_day,
        )
        for row in rows
    ]  # fmt: skip


async def get_closing_items(
    session: AsyncSession, ctx: TenantContext, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, dict[uuid.UUID, RecordedGroup | None]]:
    """{count: {item it required: its group at that time}}, each item by the newest id of its family.
    None: a count from before the item groups (Stock-Count 38). Counts of another company are absent.
    Two queries; none without ids."""
    if not closing_ids:
        return {}
    rows = await repository.closing_item_groups(session, company_id=ctx.company_id, closing_ids=closing_ids)
    lineage = await get_item_lineage(session, ctx)
    result: dict[uuid.UUID, dict[uuid.UUID, RecordedGroup | None]] = {}
    for closing_id, item_id, group_id, name in rows:
        group = RecordedGroup(group_id, name) if group_id is not None else None
        result.setdefault(closing_id, {})[lineage.newest(item_id)] = group
    return result


def sales_window(start: ClosingRef, end: ClosingRef) -> SalesWindow | None:
    """The days of sales of the cycle between two counts (sales decision 206); None without both days."""
    return window_between(start.last_sales_day, end.last_sales_day)


def open_sales_window(start: ClosingRef, until: date) -> SalesWindow | None:
    """The days of sales since a count, up to `until`; before the first one, a window without days."""
    return window_between(start.last_sales_day, until)


def sales_comparison_on() -> bool:
    """Whether the sales are read next to the CMV. Outside this module nobody reads the constant."""
    return SALES_COMPARISON_ENABLED
