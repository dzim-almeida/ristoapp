"""GET /dashboard/cmv (Dashboard 02): reads the cycles, the purchases, the losses and the sales of the period,
each from the module that owns the account, and puts the blocks of the screen together."""

import uuid
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.cmv import (
    CmvOut,
    GroupRefOut,
    LossCauseOut,
    LossesOut,
    PeriodSalesOut,
    PeriodSalesStatus,
    StockGroupOut,
    StockOut,
    SummaryOut,
)
from src.modules.dashboard.schemas.common import PeriodQuery
from src.modules.dashboard.schemas.periods import PeriodStage
from src.modules.dashboard.services import periods
from src.modules.dashboard.services.groups import build_groups, groups_of, item_flows, newest_records, outside_groups
from src.modules.dashboard.services.numbers import ZERO, money, percent, total
from src.modules.dashboard.services.results import Point, build_path, build_results, build_sales, previous_of, rows_of
from src.modules.dashboard.services.scope import Scope, scope_of
from src.modules.dashboard.services.timeline import Selection, TimelineCycle, count_ref
from src.modules.inventory.public import (
    LossReason,
    LossTotal,
    get_group_refs,
    get_item_groups,
    get_loss_totals,
    get_purchase_totals,
)
from src.modules.sales.public import get_dish_sales, get_posted_days
from src.modules.stock_count.public import (
    ClosingRef,
    CmvReading,
    CycleReading,
    get_closing_items,
    get_cmv_reading,
    sales_comparison_on,
    sales_window,
)


_ATTEMPTS = 3  # each new one takes another reversal in the same instant


class CountReversedError(Exception):
    """A count was reversed between the reading of the periods and the one of the cycles, in one request."""


async def read_again_if_reversed[T](read: Callable[[], Awaitable[T]]) -> T:
    """The periods and the cycles are separate queries. When a reversal falls between them, the whole reading is done
    again, and the count is already incomplete in the periods."""
    for _ in range(_ATTEMPTS - 1):
        try:
            return await read()
        except CountReversedError:
            continue
    return await read()


@dataclass(frozen=True, slots=True)
class Reading:
    """The cycles of a period and the group of each item in it."""

    cmv: CmvReading = field(default_factory=CmvReading)
    items: Mapping[uuid.UUID, Collection[uuid.UUID]] = field(default_factory=dict)  # {count: items it required}
    group_of: Mapping[uuid.UUID, GroupRefOut] = field(default_factory=dict)

    def of(self, cycle: TimelineCycle) -> CycleReading:
        return self.cmv.cycles[cycle.end.execution_id]


async def read_cycles(
    session: AsyncSession, ctx: SecurityContext, selection: Selection, *, also: Iterable[TimelineCycle] = (),
    stocks: Iterable[ClosingRef] = (), with_sales: bool = True,
) -> Reading:  # fmt: skip
    """The closed cycles of the period and of `also`, and the stock of the complete counts of `stocks`. The
    group of an item is the one of the newest count of the period that required it (§6.2). Raises
    CountReversedError when one of them is no longer complete: to be called inside `read_again_if_reversed`."""
    counts = [cycle.end.execution_id for cycle in selection.cycles]
    if selection.open_from is not None:
        counts.append(selection.open_from.execution_id)
    ends = {cycle.end.execution_id for cycle in (*selection.cycles, *also)}
    counted = {closing.execution_id for closing in stocks if closing.complete}
    reading = await get_cmv_reading(session, ctx, cycles=ends, stocks=counted, with_sales=with_sales)
    if ends - reading.cycles.keys() or counted - reading.stocks.keys():
        raise CountReversedError
    recorded = await get_closing_items(session, ctx, counts)
    records = newest_records(recorded, counts)
    current = await get_item_groups(session, ctx, [item_id for item_id, record in records.items() if record is None])
    refs = await get_group_refs(session, ctx, {record.id for record in records.values() if record is not None})
    return Reading(reading, recorded, groups_of(records, current, refs))


# --- the blocks -----------------------------------------------------------------------------------


def _stock(closing: ClosingRef, reading: Reading) -> StockOut:
    sums: dict[uuid.UUID, Decimal] = {}
    refs = {group.id: group for group in reading.group_of.values()}
    for item_id, value in reading.cmv.stocks[closing.execution_id].items():
        group_id = reading.group_of[item_id].id
        sums[group_id] = sums.get(group_id, ZERO) + value
    whole = total(sums.values())
    return StockOut(
        count=count_ref(closing), total=money(whole),
        groups=[
            StockGroupOut(group=refs[group_id], value=money(sums[group_id]), percent=percent(sums[group_id], whole))
            for group_id in sorted(sums, key=lambda group_id: (-sums[group_id], group_id))
        ],
    )  # fmt: skip


def _losses(rows: Iterable[LossTotal], scope: Scope) -> LossesOut:
    sums: dict[LossReason, Decimal] = {}
    for row in rows:
        if scope.has(row):
            sums[row.reason] = sums.get(row.reason, ZERO) + row.value
    order = sorted((cause for cause in sums if sums[cause] != 0), key=lambda cause: (-sums[cause], cause))
    return LossesOut(
        total=money(total(sums.values())), causes=[LossCauseOut(cause=cause, value=money(sums[cause])) for cause in order]
    )


async def _sales(
    session: AsyncSession, ctx: SecurityContext, selection: Selection, reading: Reading
) -> tuple[PeriodSalesOut, bool]:
    """The sales of the period, and whether the screen uses them at all: without any posting in the company,
    it is the form without sales, with no warning (§6.7)."""
    cycles = selection.cycles
    if not sales_comparison_on():
        return build_sales(len(cycles), unused=PeriodSalesStatus.OFF), False
    if await get_posted_days(session, ctx) is None:
        return build_sales(len(cycles), unused=PeriodSalesStatus.NEVER_POSTED), False
    windows = {
        cycle.segment: window for cycle in cycles if (window := sales_window(cycle.start, cycle.end)) is not None
    }
    sold = await get_dish_sales(session, ctx, windows)
    readings = [reading.of(cycle).sales for cycle in cycles]
    return build_sales(len(cycles), readings, sold.values()), True


def _points(selection: Selection, reading: Reading, *, with_sales: bool) -> list[Point]:
    previous = previous_of(selection)

    def point(cycle: TimelineCycle) -> Point:
        stock = reading.cmv.stocks.get(cycle.end.execution_id)
        found = reading.of(cycle) if cycle.closed else None
        return Point(
            cycle, stock=total(stock.values()) if stock is not None else None, cmv=found.path.total if found else None,
            sales=found.sales if found and with_sales else None, previous=cycle in previous,
        )  # fmt: skip

    return [point(cycle) for cycle in (*previous, *rows_of(selection))]


async def get_cmv(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> CmvOut:
    return await read_again_if_reversed(lambda: _get_cmv(session, ctx, query))


async def _get_cmv(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> CmvOut:
    period = await periods.resolve(session, ctx, query)
    selection, breaks = period.selection, period.timeline.breaks
    if selection.stage is PeriodStage.EMPTY:
        nothing = SummaryOut(cmv=None, stock_value=None, purchases_value=None, losses_value=None)
        return CmvOut(summary=nothing, stock=None, path=None, losses=None, groups=None, sales=None, results=None)

    previous, rows = previous_of(selection), rows_of(selection)
    counted = selection.cycles[-1].end if selection.cycles else selection.open_from
    ends = [cycle.end for cycle in (*previous, *rows)] if selection.cycles else []
    reading = await read_cycles(session, ctx, selection, also=previous, stocks=[*ends, *([counted] if counted else [])])
    inside = set(selection.segments)
    bought = [row for row in await get_purchase_totals(session, ctx, breaks=breaks) if row.segment in inside]
    lost = [row for row in await get_loss_totals(session, ctx, breaks=breaks) if row.segment in inside]
    current = await get_item_groups(session, ctx, {row.item_id for row in (*bought, *lost)})
    scope = scope_of(selection, reading.items, current)

    stock = _stock(counted, reading) if counted else None
    losses = _losses(lost, scope)
    purchases = total(row.received_value for row in bought if scope.has(row))
    summary = SummaryOut(
        cmv=None, stock_value=stock.total if stock else None, purchases_value=money(purchases), losses_value=losses.total
    )
    if not selection.cycles:
        return CmvOut(summary=summary, stock=stock, path=None, losses=losses, groups=None, sales=None, results=None)

    cycles = [reading.of(cycle) for cycle in selection.cycles]
    sales, with_sales = await _sales(session, ctx, selection, reading)
    path = build_path([cycle.path for cycle in cycles], [cycle.sales if with_sales else None for cycle in cycles])
    outside = outside_groups(((row.item_id, row.received_value) for row in bought if not scope.has(row)), current)
    return CmvOut(
        summary=summary.model_copy(update={"cmv": path.total}), stock=stock, path=path, losses=losses,
        groups=build_groups(item_flows(cycles), reading.group_of, outside), sales=sales,
        results=build_results(_points(selection, reading, with_sales=with_sales)),
    )  # fmt: skip
