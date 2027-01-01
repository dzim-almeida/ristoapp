"""The CMV of the closed cycles for the dashboard, in one reading of the ledger (Stock-Count 74): each item,
the path of the CMV, what the sales and the recipes said, and the stock at each complete count. The numbers
are the ones of `cmv.py`; nothing here adds up cycles. Exposed by public.py; no lock and no commit."""

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import ItemKind, get_stock_items
from src.modules.production.public import get_nested_semi_use
from src.modules.sales.public import get_sales_summaries
from src.modules.stock_count.schemas.cmv import CycleSalesOut
from src.modules.stock_count.services.cmv import (
    ClosingInfo,
    Cycle,
    CycleBook,
    Parts,
    nested_of,
    read_book,
    sales_value,
    stock_at,
)
from src.modules.stock_count.services.cycle_reads import ClosingRef, sales_comparison_on
from src.modules.stock_count.services.cycle_sales import cycle_sales, cycle_window
from src.modules.stock_count.services.sales_day import operational_day


@dataclass(frozen=True, slots=True)
class ItemFigures:
    """An item inside one cycle, in R$: opening + purchases + initial_balance + cost_adjustments - closing = cmv."""

    item_id: uuid.UUID  # the newest item of the family
    name: str
    is_semi_prepared: bool
    opening: Decimal
    purchases: Decimal
    initial_balance: Decimal  # an item registered with stock in the middle of the cycle
    cost_adjustments: Decimal  # signed
    produced: Decimal  # semi-prepared only: what the orders put in the stock
    losses: Decimal
    closing: Decimal

    @property
    def cmv(self) -> Decimal:
        return self.opening + self.purchases + self.initial_balance + self.cost_adjustments - self.closing


@dataclass(frozen=True, slots=True)
class CmvPath:
    """The CMV of a cycle by where it left the stock: the four parts add up to the total."""

    production: Decimal  # semi-prepared items that left, without the ones used in other ones
    losses: Decimal
    adjustments: Decimal  # stock adjustments and other exits, less the count surpluses; signed
    unexplained: Decimal  # the sales still in it: the reader takes them out, when it can
    total: Decimal


@dataclass(frozen=True, slots=True)
class CycleSalesReading:
    detail: CycleSalesOut  # the same reasons, days and postings of the count screen
    revenue: Decimal | None  # None without a reliable revenue
    expected_raw: Decimal | None  # "Vendas" of the path; None when the days cannot be compared
    forecast: Decimal | None  # everything the recipes expected; None along with expected_raw


@dataclass(frozen=True, slots=True)
class CycleReading:
    start: ClosingRef
    end: ClosingRef
    items: tuple[ItemFigures, ...]
    path: CmvPath
    sales: CycleSalesReading | None  # None while the comparison is off, or when not asked


@dataclass(frozen=True, slots=True)
class CmvReading:
    cycles: Mapping[uuid.UUID, CycleReading] = field(default_factory=dict)  # by the count that ends the cycle
    stocks: Mapping[uuid.UUID, Mapping[uuid.UUID, Decimal]] = field(default_factory=dict)  # {count: {item: R$}}


def _ref(closing: ClosingInfo) -> ClosingRef:
    """Of a complete count: nothing is missing in it."""
    return ClosingRef(
        execution_id=closing.execution_id, code=closing.code, cut_at=closing.cut_at, day=operational_day(closing.cut_at),
        complete=True, missing_items=0, last_sales_day=closing.last_sales_day,
    )  # fmt: skip


def _items(book: CycleBook, cycle: Cycle) -> tuple[ItemFigures, ...]:
    return tuple(
        ItemFigures(
            item_id=item.item_id, name=book.names[item.item_id][0],
            is_semi_prepared=book.kinds[item.item_id] == ItemKind.SEMI_PREPARED,
            opening=item.opening, purchases=item.entries - item.initial_balance, initial_balance=item.initial_balance,
            cost_adjustments=item.cost_adjustments, produced=item.parts.semi_produced, losses=item.parts.losses,
            closing=item.closing,
        )
        for item in cycle.items.values()
    )  # fmt: skip


def _path(parts: Parts, nested: Decimal) -> CmvPath:
    """§6.3: what was used in another preparation leaves "Produção" and goes back to the unexplained part."""
    return CmvPath(
        production=parts.semi_out - nested,
        losses=parts.losses,
        adjustments=parts.adjustments + parts.others - parts.surpluses,
        unexplained=parts.unexplained + nested,
        total=parts.total,
    )


async def _sales_of(
    session: AsyncSession, ctx: SecurityContext, book: CycleBook, cycles: Sequence[Cycle]
) -> dict[uuid.UUID, CycleSalesReading]:
    """The sales next to each cycle, judged as the count screen judges them (sales decision 226). Every item
    sold is read, not only the raw ones: the forecast has the semi-prepared items as well."""
    windows = {cycle.end.execution_id: window for cycle in cycles if (window := cycle_window(cycle)) is not None}
    summaries = await get_sales_summaries(session, ctx, windows)
    sold = {book.lineage.newest(item_id) for summary in summaries.values() for item_id in summary.items or ()}
    others = await get_stock_items(session, ctx, sold - book.kinds.keys())
    kinds = book.kinds | {item_id: item.kind for item_id, item in others.items()}
    result = {}
    for cycle in cycles:
        summary = summaries.get(cycle.end.execution_id)
        judged = cycle_sales(cycle, summary)
        raw = sales_value(book, cycle, summary) if summary is not None else None
        forecast = None
        if raw is not None:
            # A preparation counts even when its group is out of the CMV: what it took of raw items is in it
            forecast = raw + sum(
                (each.value for item_id, each in summary.items.items() if kinds[book.lineage.newest(item_id)] == ItemKind.SEMI_PREPARED),
                Decimal(0),
            )
        result[cycle.end.execution_id] = CycleSalesReading(judged.out, judged.revenue, raw, forecast)
    return result


async def get_cmv_reading(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    cycles: Collection[uuid.UUID] = (),
    stocks: Collection[uuid.UUID] = (),
    with_sales: bool = True,
) -> CmvReading:
    """The cycles that end at the counts asked and the R$ in stock at the ones of `stocks`. Incomplete cycles
    and counts, unknown ids and the ones of another company are absent. One reading of the ledger; the
    number of queries does not depend on the cycles. `with_sales` False: who does not use the sales does not
    read them, and they come as with the comparison off."""
    book = await read_book(session, ctx, minimum=1)
    if not book.closings:
        return CmvReading()
    asked = [cycle for cycle in book.cycles if cycle.closed and cycle.end.execution_id in set(cycles)]
    uses = await get_nested_semi_use(session, ctx, breaks=[closing.cut_at for closing in book.closings]) if asked else []
    sales = await _sales_of(session, ctx, book, asked) if asked and with_sales and sales_comparison_on() else {}
    return CmvReading(
        cycles={
            cycle.end.execution_id: CycleReading(
                start=_ref(cycle.start), end=_ref(cycle.end), items=_items(book, cycle),
                path=_path(cycle.parts, nested_of(book, cycle, uses)), sales=sales.get(cycle.end.execution_id),
            )
            for cycle in asked
        },
        stocks={
            closing.execution_id: stock_at(book.totals, index, book.scope.get(closing.execution_id, ()))
            for index, closing in enumerate(book.closings)
            if closing.complete and closing.execution_id in set(stocks)
        },
    )  # fmt: skip
