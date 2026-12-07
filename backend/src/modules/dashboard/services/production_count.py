"""`GET /dashboard/production-count`: the yield of the orders completed in the last closed cycle and the
reliability of the stock, read from the newest complete closing (Dashboard 05 §6). Nothing commits."""

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.constants import CLOSINGS_LOOKUP
from src.modules.dashboard.schemas.production_count import ClosingSummary, ProductionCountOut, ReliabilityBlock, YieldBlock
from src.modules.dashboard.services.cycles import cycle_ref, pick_cycle
from src.modules.dashboard.services.reads import LoadedCycles, load_cycles
from src.modules.production.public import get_yield_summary
from src.modules.stock_count.public import get_closings, get_count_report


async def _yield(session: AsyncSession, ctx: SecurityContext, loaded: LoadedCycles) -> YieldBlock:
    last = pick_cycle(loaded.summaries, None)
    if last is None:
        return YieldBlock(state="no_cycle", cycle=None, total=0, below_planned=0, low=0, slightly_below=0, on_target=0)
    ref = cycle_ref(last.summary)
    # [from_at, to_at) is (previous cut, cut]: the cuts plus a microsecond (Dashboard 01 D6)
    summary = await get_yield_summary(session, ctx, start=ref.from_at, end=ref.to_at)
    return YieldBlock(
        state="ready" if summary.total else "no_orders", cycle=ref, total=summary.total, below_planned=summary.below_planned,
        low=summary.low, slightly_below=summary.slightly_below, on_target=summary.on_target,
    )  # fmt: skip


async def _reliability(session: AsyncSession, ctx: SecurityContext) -> ReliabilityBlock:
    closings = await get_closings(session, ctx, limit=CLOSINGS_LOOKUP)
    closing = next((c for c in closings if c.complete and not c.reversed), None)
    if closing is None:
        return ReliabilityBlock(state="no_closing", closing=None, surplus_value=None, counted_items=0, cost_missing_items=0)
    report = await get_count_report(session, ctx, closing.execution_id)  # COUNT_REVERSED here fails the section (D3)
    return ReliabilityBlock(
        state="ready",
        closing=ClosingSummary(execution_id=closing.execution_id, code=closing.code, cut_at=closing.cut_at, day=closing.day),
        surplus_value=report.cycle.parts.surpluses if report.cycle is not None else None,
        counted_items=len(report.items),
        cost_missing_items=sum(1 for item in report.items if item.cost_missing),
    )


async def get_production_count(session: AsyncSession, ctx: SecurityContext) -> ProductionCountOut:
    loaded = await load_cycles(session, ctx)
    return ProductionCountOut(
        generated_at=loaded.now, yield_=await _yield(session, ctx, loaded), reliability=await _reliability(session, ctx)
    )
