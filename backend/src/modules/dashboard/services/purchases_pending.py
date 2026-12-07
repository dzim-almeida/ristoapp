"""`GET /dashboard/purchases-pending`: the largest purchases of a closed cycle and today's pendings
(Dashboard 06 §6). The reads run in sequence on one session; nothing commits."""

from collections import defaultdict
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.cycle import CycleQuery
from src.modules.dashboard.schemas.purchases_pending import (
    IncompleteClosing,
    PendingsBlock,
    PurchaseRow,
    PurchasesBlock,
    PurchasesPendingOut,
)
from src.modules.dashboard.services.cycles import cycle_ref, pick_cycle
from src.modules.dashboard.services.reads import LoadedCycles, load_cycles
from src.modules.inventory.public import (
    MovementType,
    get_cycle_ledger_totals,
    get_expiry_risks,
    get_level_counts,
    get_stock_items,
    get_stock_position,
)
from src.modules.stock_count.public import get_closings, get_count_pendings

_TOP = 5
_ZERO = Decimal("0.00")
_TENTH = Decimal("0.1")
_HUNDRED = Decimal(100)


async def _purchases(session: AsyncSession, ctx: SecurityContext, loaded: LoadedCycles, query: CycleQuery) -> PurchasesBlock:
    picked = pick_cycle(loaded.summaries, query.cycle)  # 404 for a cycle outside the menu
    if picked is None:
        return PurchasesBlock(state="no_cycle", cycle=None, is_last_cycle=False, total_value=_ZERO, items_with_purchases=0, top=[])
    ref = cycle_ref(picked.summary)
    rows = await get_cycle_ledger_totals(session, ctx, breaks=[ref.start_cut_at, ref.end_cut_at])
    net: dict = defaultdict(lambda: _ZERO)
    for row in rows:
        if row.segment == 1 and row.movement_type == MovementType.PURCHASE:  # the initial balances are another type (decision 98)
            net[row.item_id] += row.value
    total = sum(net.values(), _ZERO)
    positive = sorted(((item_id, value) for item_id, value in net.items() if value > 0), key=lambda pair: (-pair[1], pair[0]))
    names = await get_stock_items(session, ctx, [item_id for item_id, _ in positive[:_TOP]])
    top = []
    for item_id, value in positive[:_TOP]:
        if item_id not in names:  # an item gone between the reads leaves the list, the route stands
            continue
        share = (value / total * _HUNDRED).quantize(_TENTH, rounding=ROUND_HALF_UP) if total > 0 else None
        top.append(
            PurchaseRow(
                rank=len(top) + 1, stock_item_id=item_id, name=names[item_id].name, unit=names[item_id].unit.value,
                value=value.quantize(_ZERO), share_percent=share,
            )  # fmt: skip
        )
    return PurchasesBlock(
        state="ready" if positive else "no_purchases", cycle=ref, is_last_cycle=picked.summary is loaded.summaries[0],
        total_value=total.quantize(_ZERO), items_with_purchases=len(positive), top=top,
    )  # fmt: skip


async def _pendings(session: AsyncSession, ctx: SecurityContext) -> PendingsBlock:
    levels = await get_level_counts(session, ctx)
    risks = await get_expiry_risks(session, ctx)
    position = await get_stock_position(session, ctx)
    counts = await get_count_pendings(session, ctx)
    newest = (await get_closings(session, ctx, limit=1) or [None])[0]
    incomplete = (
        IncompleteClosing(execution_id=newest.execution_id, code=newest.code, missing_items=newest.missing_items)
        if newest is not None and not newest.complete and not newest.reversed
        else None
    )
    numbers = (levels.out_of_stock, risks.expired, counts.awaiting_validation, counts.overdue, position.items_without_cost)
    return PendingsBlock(
        as_of=datetime.now(UTC), items_out_of_stock=levels.out_of_stock, lots_expired=risks.expired,
        counts_awaiting_validation=counts.awaiting_validation, counts_overdue=counts.overdue,
        items_without_cost=position.items_without_cost, incomplete_closing=incomplete,
        total=sum(1 for number in numbers if number > 0) + (1 if incomplete else 0),
    )  # fmt: skip


async def get_purchases_pending(session: AsyncSession, ctx: SecurityContext, query: CycleQuery) -> PurchasesPendingOut:
    loaded = await load_cycles(session, ctx)
    purchases = await _purchases(session, ctx, loaded, query)
    return PurchasesPendingOut(generated_at=loaded.now, purchases=purchases, pendings=await _pendings(session, ctx))
