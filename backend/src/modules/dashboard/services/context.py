"""GET /dashboard/context: the header of the dashboard (Dashboard 01 §6.3). Read only."""

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.context import ContextOut, CountState
from src.modules.dashboard.schemas.period import PeriodQuery
from src.modules.dashboard.services.instants import period_out
from src.modules.dashboard.services.reads import load_period
from src.modules.sales.public import get_sales_status
from src.modules.stock_count.public import CmvQuery, get_period_cmv


async def get_context(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> ContextOut:
    loaded = await load_period(session, ctx, query)
    resolved = loaded.resolved
    period = resolved.period
    # The seal of the CMV of the same period, so the header and the card never disagree (D5)
    seal = (await get_period_cmv(session, ctx, CmvQuery(start=period.start, end=period.end))).seal
    state = CountState.NONE if not loaded.cut_days else CountState.SINGLE if len(loaded.cut_days) == 1 else CountState.INTERVAL
    return ContextOut(
        generated_at=loaded.now,
        today=loaded.today,
        requested_mode=resolved.requested_mode,
        mode=resolved.mode,
        fell_back=resolved.fell_back,
        period=period_out(period),
        comparison=period_out(resolved.comparison) if resolved.comparison else None,
        seal=seal,
        count_state=state,
        awaiting_day=resolved.awaiting_day,
        last_complete_count_at=loaded.counts[0].cut_at if loaded.counts else None,
        uses_sales=(await get_sales_status(session, ctx)).posted_until is not None,
    )
