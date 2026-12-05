"""The report of a validated count and its week CMV (Stock-Count 18; count decisions 85 and 115 to
119, 128; write-off decisions 59 to 62, 72, 73 and 75). Admin only, computed on read (decision 135).

Each item is read from the marker of its previous count to the marker of this one, by the ledger
entries (D1): its real consumption against what the orders, the sales and the declared losses
explain. The week goes from the cut of the previous count to the cut of this one, by the date of the
fact, with every line of the company.
"""

import uuid
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    EntryWindow,
    ItemKind,
    DeclaredLossInfo,
    LedgerTotal,
    LossWindow,
    MovementType,
    Unit,
    get_declared_losses,
    get_item_ledger_totals,
    get_period_ledger_totals,
    get_stock_items,
    to_display,
)
from src.modules.production.public import EstimateWindow, get_item_estimates
from src.modules.recipes.public import get_item_recipe_use
from src.modules.sales.public import SalesWindow, get_expected_consumption, get_sales_period
from src.modules.stock_count import errors
from src.modules.stock_count.constants import UNEXPLAINED_AMBER_PERCENT, UNEXPLAINED_GREEN_PERCENT, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    Completeness,
    ExecutionStatus,
    ItemStatus,
    StockCountExecution,
    StockCountItem,
    StockCountRound,
)
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut
from src.modules.stock_count.schemas.report import (
    CountReportOut,
    ReportBand,
    ReportItemOut,
    ReturnNotFoundOut,
    SemiReportOut,
    WeekCmvOut,
)
from src.modules.stock_count.services.closing_day import closing_day_of
from src.modules.stock_count.services.divergence import CENTS, HUNDRED
from src.modules.stock_count.services.executions import get_or_404

_ZERO = Decimal(0)
# What enters the stock: never a consumption (count decision 85)
_ENTRIES = {MovementType.PURCHASE, MovementType.INITIAL_BALANCE, MovementType.PRODUCTION_OUTPUT}
_NO_PREVIOUS_COUNT = "no_previous_count"


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENTS, rounding=ROUND_HALF_UP)


def _sum(totals: Iterable[LedgerTotal], *types: MovementType) -> tuple[Decimal, Decimal]:
    rows = [total for total in totals if total.movement_type in types]
    return sum((row.quantity for row in rows), _ZERO), sum((row.value for row in rows), _ZERO)


def _band(percent: Decimal | None) -> ReportBand | None:
    if percent is None:
        return None
    if percent <= UNEXPLAINED_GREEN_PERCENT:
        return ReportBand.GREEN
    return ReportBand.AMBER if percent <= UNEXPLAINED_AMBER_PERCENT else ReportBand.RED


def _sales_window(previous_day: date, day: date) -> SalesWindow:
    """From the day after the one the previous count closes to the day this one closes (write-off
    decision 62; Stock-Count 31 D6). Both on one day give an inverted window: no comparison."""
    return SalesWindow(start=previous_day + timedelta(days=1), end=day)


@dataclass(frozen=True, slots=True)
class ItemWindow:
    start: datetime | None  # marked_at of the previous round; None = since ever
    end: datetime  # marked_at of this round
    ledger_after: int  # ledger_marker_end of the previous round, 0 without one
    ledger_until: int  # ledger_marker_end of this round
    previous_day: date | None = None  # the day the count of the previous round closes


async def _previous_complete(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution
) -> StockCountExecution | None:
    """A complete count compares since the previous complete one (Stock-Count 31 §6.6, D7)."""
    if execution.completeness != Completeness.COMPLETE.value:
        return None
    return await repository.previous_execution(
        session, company_id=ctx.company_id, execution_id=execution.id, cut=execution.cut, complete_only=True
    )


async def item_windows(
    session: AsyncSession,
    ctx: SecurityContext,
    execution: StockCountExecution,
    ends: Mapping[uuid.UUID, tuple[datetime, int]],
) -> dict[uuid.UUID, ItemWindow]:
    """The window of each item of a count, from (marked_at, ledger_marker_end) of its round: since
    the round of the previous count of the item; in a complete count, since its round in the
    previous complete count, when it has one (Stock-Count 31 §6.6). The report and the losses tab
    read the same rule."""
    markers = {item_id: marked_at for item_id, (marked_at, _) in ends.items()}
    previous = await repository.previous_rounds(session, company_id=ctx.company_id, execution_id=execution.id, markers=markers)
    prior = await _previous_complete(session, ctx, execution)
    if prior is not None:
        previous |= await repository.previous_rounds(
            session, company_id=ctx.company_id, execution_id=execution.id, markers=markers, execution_ids=[prior.id]
        )
    windows = {}
    for item_id, (marked_at, ledger_end) in ends.items():
        before = previous.get(item_id)
        windows[item_id] = ItemWindow(
            start=before.marked_at if before else None, end=marked_at,
            ledger_after=(before.ledger_marker_end or 0) if before else 0, ledger_until=ledger_end,
            previous_day=closing_day_of(before) if before else None,
        )  # fmt: skip
    return windows


def _consumed(lines: Iterable[LedgerTotal]) -> tuple[Decimal, Decimal]:
    """(quantity, value) the ledger took out of an item, entries left out (count decision 85)."""
    consumed = [total for total in lines if total.movement_type not in _ENTRIES]
    return -sum((total.quantity for total in consumed), _ZERO), -sum((total.value for total in consumed), _ZERO)


def _lost(losses: Iterable[DeclaredLossInfo]) -> Decimal:
    return sum((loss.quantity for loss in losses), _ZERO)


async def _ledger_and_losses(
    session: AsyncSession, ctx: SecurityContext, windows: Mapping[uuid.UUID, ItemWindow]
) -> tuple[dict[uuid.UUID, list[LedgerTotal]], dict[uuid.UUID, list[DeclaredLossInfo]]]:
    totals = await get_item_ledger_totals(
        session, ctx, {item_id: EntryWindow(after=w.ledger_after, until=w.ledger_until) for item_id, w in windows.items()}
    )
    losses = await get_declared_losses(
        session, ctx, {item_id: LossWindow(start=w.start, end=w.end) for item_id, w in windows.items()}
    )
    return totals, losses


async def consumption_and_losses(
    session: AsyncSession, ctx: SecurityContext, windows: Mapping[uuid.UUID, ItemWindow]
) -> dict[uuid.UUID, tuple[Decimal, Decimal]]:
    """(real, lost) by item, in the base unit: what the ledger took out of the item in the window,
    entries left out, and what was declared lost in it (count decisions 106 and 116; Stock-Count 27
    §6.3). The report and the losses tab read the same rule."""
    totals, losses = await _ledger_and_losses(session, ctx, windows)
    return {
        item_id: (_consumed(totals.get(item_id, []))[0], _lost(losses.get(item_id, []))) for item_id in windows
    }


async def _items(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> list[ReportItemOut]:
    counted = [
        item
        for item in await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
        if item.status == ItemStatus.COUNTED.value
    ]
    rounds = await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=[item.id for item in counted])
    # A round of a count validated before the markers has no window: it stays out (D6)
    pairs: list[tuple[StockCountItem, StockCountRound]] = [
        (item, rounds[item.id])
        for item in counted
        if rounds[item.id].marked_at is not None and rounds[item.id].ledger_marker_end is not None
    ]
    windows = await item_windows(
        session, ctx, execution, {item.item_id: (round_.marked_at, round_.ledger_marker_end) for item, round_ in pairs}
    )
    starts = {item_id: window.start for item_id, window in windows.items()}
    totals, losses = await _ledger_and_losses(session, ctx, windows)
    estimates = await get_item_estimates(
        session, ctx, {item.item_id: EstimateWindow(start=starts[item.item_id], end=round_.marked_at) for item, round_ in pairs}
    )
    day = closing_day_of(execution)
    expected = await get_expected_consumption(
        session, ctx,
        {
            item_id: _sales_window(window.previous_day, day)
            for item_id, window in windows.items()
            if window.previous_day is not None
        },
    )  # fmt: skip
    uses = await get_item_recipe_use(session, ctx, [item.item_id for item, _ in pairs])
    result = []
    for item, round_ in pairs:
        unit, cost = Unit(item.unit), round_.marker_average_cost
        lines = totals.get(item.item_id, [])
        real, real_value = _consumed(lines)
        estimated = estimates.get(item.item_id, _ZERO)
        lost = _lost(losses.get(item.item_id, []))
        sales = expected.get(item.item_id)
        gaps = [gap.value for gap in sales.gaps] if sales is not None else [_NO_PREVIOUS_COUNT]
        sold = sales.quantity if sales is not None else None
        use = uses.get(item.item_id)
        judged = sold is not None or use is None or use.value != "direct"
        unexplained = real - (estimated + lost + (sold or _ZERO)) if judged else None
        percent = None
        if unexplained is not None and real > 0:
            percent = (abs(unexplained) / real * HUNDRED).quantize(CENTS, rounding=ROUND_HALF_UP)

        def value(quantity: Decimal | None) -> Decimal | None:
            return None if quantity is None else _money(quantity * (cost or _ZERO))

        semi = None
        if item.kind == ItemKind.SEMI_PREPARED.value:
            read, _ = _sum(lines, MovementType.LABEL_USE, MovementType.LABEL_RETURN)
            without, _ = _sum(lines, MovementType.COUNT_CONSUMPTION)
            discarded, _ = _sum(lines, MovementType.WASTE)
            surplus, _ = _sum(lines, MovementType.COUNT_SURPLUS)
            semi = SemiReportOut(
                read=to_display(-read, unit), without_reading=to_display(-without, unit),
                discarded=to_display(-discarded, unit), surplus=to_display(surplus, unit),
            )  # fmt: skip
        result.append(
            ReportItemOut(
                item=RefOut(id=item.id, name=item.item_name), stock_item_id=item.item_id, kind=item.kind, unit=item.unit,
                use=use.value if use is not None else None,
                window_start=starts[item.item_id], window_end=round_.marked_at,
                real=to_display(real, unit), real_value=_money(real_value),
                estimated=to_display(estimated, unit), estimated_value=value(estimated),
                expected=to_display(sold, unit) if sold is not None else None, expected_value=value(sold), sales_gaps=gaps,
                losses=to_display(lost, unit), losses_value=value(lost),
                unexplained=to_display(unexplained, unit) if unexplained is not None else None,
                unexplained_value=value(unexplained), unexplained_percent=percent, band=_band(percent),
                judged=judged, semi=semi, cost_missing=cost is None,
            )  # fmt: skip
        )
    return result


async def _week_revenue(session: AsyncSession, ctx: SecurityContext, window: SalesWindow) -> Decimal | None:
    """The sales of the same window as the items (Stock-Count 28 D3); None without whole coverage (135).
    Both cuts on one day, or a window past the sales limit, have no revenue to compare."""
    if window.start > window.end:
        return None
    try:
        return (await get_sales_period(session, ctx, window)).revenue
    except ValueError:  # longer than the sales period limit
        return None


async def _week(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> WeekCmvOut | None:
    """Count decisions 85, 117 and 119: what left, by part, from one cut to the next; a complete count
    since the previous complete one, with the partial counts between them inside (Stock-Count 31)."""
    previous = await _previous_complete(session, ctx, execution) or await repository.previous_execution(
        session, company_id=ctx.company_id, execution_id=execution.id, cut=execution.cut
    )
    if previous is None:
        return None
    totals = await get_period_ledger_totals(session, ctx, start=previous.cut, end=execution.cut)
    kinds = {item_id: info.kind for item_id, info in (await get_stock_items(session, ctx, {t.item_id for t in totals})).items()}
    parts: dict[str, Decimal] = defaultdict(lambda: _ZERO)
    for total in totals:
        semi = kinds.get(total.item_id) == ItemKind.SEMI_PREPARED
        match total.movement_type:
            case MovementType.PURCHASE | MovementType.INITIAL_BALANCE:
                continue
            case MovementType.PRODUCTION_OUTPUT:
                parts["semi_produced"] += total.value
            case MovementType.COUNT_SURPLUS:
                parts["surpluses"] += total.value
            case MovementType.WASTE:
                parts["discards"] -= total.value
            case MovementType.COUNT_CONSUMPTION if not semi:
                parts["raw_counted"] -= total.value
            case MovementType.COUNT_CONSUMPTION | MovementType.LABEL_USE | MovementType.LABEL_RETURN:
                parts["semi_out"] -= total.value
            case _:
                parts["others"] -= total.value
    names = ("raw_counted", "semi_produced", "semi_out", "discards", "surpluses", "others")
    money = {name: _money(parts[name]) for name in names}
    total = (
        money["raw_counted"] - money["semi_produced"] + money["semi_out"] + money["discards"] - money["surpluses"] + money["others"]
    )
    complete = Completeness.COMPLETE.value
    closed = previous.completeness == complete and execution.completeness == complete
    previous_day = closing_day_of(previous)
    revenue = await _week_revenue(session, ctx, _sales_window(previous_day, closing_day_of(execution)))
    percent = None
    if closed and revenue is not None and revenue > 0:
        percent = (total / revenue * HUNDRED).quantize(CENTS, rounding=ROUND_HALF_UP)
    return WeekCmvOut(
        previous=CodeRefOut(id=previous.id, code=format_code(previous.code_number)),
        start=previous.cut, end=execution.cut, previous_closing_day=previous_day, closed=closed,
        **money, total=total, revenue=revenue, cmv_percent=percent,
    )  # fmt: skip


async def get_report(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> CountReportOut:
    execution = await get_or_404(session, ctx, execution_id)
    if execution.status != ExecutionStatus.COMPLETED.value:
        raise errors.execution_status_invalid(execution.status)
    if execution.reversed_at is not None:
        raise errors.count_reversed()  # D5
    returns = await repository.returns_not_found(session, company_id=ctx.company_id, execution_id=execution.id)
    day, prior = closing_day_of(execution), await _previous_complete(session, ctx, execution)
    period_start = None
    if prior is not None and closing_day_of(prior) < day:  # §6.6: not on an inverted window
        period_start = closing_day_of(prior) + timedelta(days=1)
    return CountReportOut(
        execution=CodeRefOut(id=execution.id, code=format_code(execution.code_number)),
        cut_at=execution.cut,
        closing_day=day,
        period_start=period_start,
        completeness=execution.completeness or Completeness.PARTIAL.value,  # counts validated before the series
        missing_items=execution.missing_items or 0,
        week=await _week(session, ctx, execution),
        items=await _items(session, ctx, execution),
        returns_not_found=[
            ReturnNotFoundOut(
                returned_by_name=name, item=RefOut(id=item_id, name=item_name), labels=labels,
                quantity=to_display(quantity, Unit(unit)),
            )  # fmt: skip
            for name, item_id, item_name, unit, labels, quantity in returns
        ],
    )
