"""The report of a validated count and the cycle it closes (Stock-Count 18 and 30; count decisions 85,
115 to 119, 128, 146 and 147; write-off decisions 59 to 62, 72, 73 and 75). Admin only, computed on read.

Each item is read from the marker of its previous count to the marker of this one, by the ledger
entries (D1): its real consumption against what the orders and the losses of the ledger explain
(the sales only when SALES_COMPARISON_ENABLED is on). The cycle is the one the count closes (§6.7).
"""

import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    EntryWindow,
    ItemKind,
    ItemLineage,
    LedgerTotal,
    MovementType,
    Unit,
    get_item_ledger_totals,
    get_item_lineage,
    to_display,
)
from src.modules.production.public import EstimateWindow, get_item_estimates
from src.modules.recipes.public import get_item_recipe_use
from src.modules.sales.public import SalesWindow, get_sales_summaries
from src.modules.stock_count import errors
from src.modules.stock_count.constants import (
    SALES_COMPARISON_ENABLED,
    UNEXPLAINED_AMBER_PERCENT,
    UNEXPLAINED_GREEN_PERCENT,
    format_code,
)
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
)
from src.modules.stock_count.services import cmv
from src.modules.stock_count.services.consumption import consumed_quantity, consumed_value
from src.modules.stock_count.services.divergence import CENTS, HUNDRED
from src.modules.stock_count.services.executions import get_or_404
from src.modules.stock_count.services.lineage import latest, merge_quantities, spread, sum_quantities

_ZERO = Decimal(0)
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


def _sales_window(previous: datetime, marked_at: datetime, timezone: str) -> SalesWindow:
    """From the day after the previous count to the day of the marker, local (write-off decision 62)."""
    zone = ZoneInfo(timezone)
    return SalesWindow(start=previous.astimezone(zone).date() + timedelta(days=1), end=marked_at.astimezone(zone).date())


@dataclass(frozen=True, slots=True)
class ItemWindow:
    start: datetime | None  # marked_at of the previous round; None = since ever
    end: datetime  # marked_at of this round
    ledger_after: int  # ledger_marker_end of the previous round, 0 without one
    ledger_until: int  # ledger_marker_end of this round


def _lost(lines: Iterable[LedgerTotal]) -> Decimal:
    """Count decision 164 and Stock-Count 30 D7: what the item lost in the window is every `waste`
    line of the ledger (the cook's, the lot's, the discard and the manual one), reversals netted."""
    return -sum((total.quantity for total in lines if total.movement_type == MovementType.WASTE), _ZERO)


async def _ledger(
    session: AsyncSession, ctx: SecurityContext, windows: Mapping[uuid.UUID, ItemWindow], lineage: ItemLineage
) -> dict[uuid.UUID, list[LedgerTotal]]:
    entries = {item_id: EntryWindow(after=w.ledger_after, until=w.ledger_until) for item_id, w in windows.items()}
    return merge_quantities(await get_item_ledger_totals(session, ctx, spread(entries, lineage)), lineage, entries)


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
    # The first count of an item whose unit changed goes on from the last one of the item it came from; a
    # count of the older item reads nothing of the new one: its window ends before (Stock-Count 44 §6.7)
    lineage, item_ids = await get_item_lineage(session, ctx), [item.item_id for item, _ in pairs]
    rounds_before = await repository.previous_rounds(
        session, company_id=ctx.company_id, execution_id=execution.id,
        markers=spread({item.item_id: round_.marked_at for item, round_ in pairs}, lineage),
    )  # fmt: skip
    previous = latest(rounds_before, lineage, item_ids, key=lambda found: found[0])
    starts = {item.item_id: previous[item.item_id][0] if item.item_id in previous else None for item, _ in pairs}
    windows = {
        item.item_id: ItemWindow(
            start=starts[item.item_id], end=round_.marked_at,
            ledger_after=previous.get(item.item_id, (None, None))[1] or 0, ledger_until=round_.ledger_marker_end,
        )  # fmt: skip
        for item, round_ in pairs
    }
    totals = await _ledger(session, ctx, windows, lineage)
    spans = {item.item_id: EstimateWindow(start=starts[item.item_id], end=round_.marked_at) for item, round_ in pairs}
    estimates = sum_quantities(await get_item_estimates(session, ctx, spread(spans, lineage)), lineage, item_ids)
    windows_of_sales = {
        item.item_id: _sales_window(starts[item.item_id], round_.marked_at, execution.timezone)
        for item, round_ in pairs
        if starts[item.item_id] is not None
    }
    summaries = (
        await get_sales_summaries(session, ctx, windows_of_sales, item_ids=list(windows_of_sales))
        if SALES_COMPARISON_ENABLED
        else {}  # count decision 147: no sales to compare, "sem vendas para comparar" (118)
    )
    # The recipes hold only the newest item: how the older one is used is how it is used
    uses = await get_item_recipe_use(session, ctx, [lineage.newest(item_id) for item_id in item_ids])
    result = []
    for item, round_ in pairs:
        unit, cost = Unit(item.unit), round_.marker_average_cost
        lines = totals.get(item.item_id, [])
        real, real_value = consumed_quantity(lines), consumed_value(lines)
        estimated = estimates.get(item.item_id, _ZERO)
        lost = _lost(lines)
        summary = summaries.get(item.item_id)
        gaps = ([gap.value for gap in summary.gaps] if summary is not None else [_NO_PREVIOUS_COUNT]) if SALES_COMPARISON_ENABLED else []
        sold = None
        if summary is not None and summary.items is not None:
            sales = summary.items.get(item.item_id)
            sold = sales.quantity if sales is not None else _ZERO  # nobody sold it in the window
        use = uses.get(lineage.newest(item.item_id))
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


async def get_report(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> CountReportOut:
    execution = await get_or_404(session, ctx, execution_id)
    if execution.status != ExecutionStatus.COMPLETED.value:
        raise errors.execution_status_invalid(execution.status)
    if execution.reversed_at is not None:
        raise errors.count_reversed()  # D5
    reported = await cmv.cycle_for_report(
        session, ctx, kind=execution.kind, execution_id=execution.id, closing_id=execution.closing_execution_id
    )
    returns = await repository.returns_not_found(session, company_id=ctx.company_id, execution_id=execution.id)
    return CountReportOut(
        execution=CodeRefOut(id=execution.id, code=format_code(execution.code_number)),
        cut_at=execution.cut,
        completeness=execution.completeness or Completeness.PARTIAL.value,  # counts validated before the series
        missing_items=execution.missing_items or 0,
        cycle=reported.cycle,
        cycle_status=reported.status,
        items=await _items(session, ctx, execution),
        returns_not_found=[
            ReturnNotFoundOut(
                returned_by_name=name, item=RefOut(id=item_id, name=item_name), labels=labels,
                quantity=to_display(quantity, Unit(unit)),
            )  # fmt: skip
            for name, item_id, item_name, unit, labels, quantity in returns
        ],
    )
