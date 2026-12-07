"""What the dashboard reads of the stock count (Stock-Count 33): the last closed cycles, the closings,
the report of a count and its pendings. Reads only: no commit, no role check (the caller decided the
access, Stock-Count 33 D5). The calculation is the one of `cmv.py`; nothing here recomputes it."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count.constants import RECENT_CYCLES_MAX, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.schemas.cmv import CycleOut
from src.modules.stock_count.services import cmv, schedule


@dataclass(frozen=True, slots=True)
class CycleSummary:
    cycle: CycleOut  # the same object GET /stock-count/cmv returns for this cycle
    purchases_value: Decimal  # R$ of the purchase lines of the cycle; a reversal carries the type of its original
    initial_balances_value: Decimal  # cycle.entries_value - purchases_value


@dataclass(frozen=True, slots=True)
class ClosingRef:
    execution_id: uuid.UUID
    code: str  # "CT-0042"
    cut_at: datetime
    day: date  # operational day of the cut (4 a.m.)
    complete: bool  # no item required by the closing is left without a measurement
    missing_items: int  # 0 when complete
    reversed: bool


@dataclass(frozen=True, slots=True)
class CountPendings:
    awaiting_validation: int  # counts submitted and not yet validated
    overdue: int  # routines with an occurrence overdue


def _check_limit(limit: int) -> None:
    if not 1 <= limit <= RECENT_CYCLES_MAX:
        raise ValueError(f"limit must be between 1 and {RECENT_CYCLES_MAX}")


async def get_recent_cycles(session: AsyncSession, ctx: SecurityContext, *, limit: int) -> list[CycleSummary]:
    """The `limit` newest closed cycles, newest first (dashboard decisions 12, 20 and 83). An incomplete
    cycle is not a period and stays out; two neighbours in the list are contiguous only when the start
    closing of the newer one is the end closing of the older one."""
    _check_limit(limit)
    built = await cmv._build(session, ctx)
    newest = [cycle for cycle in built.cycles if cycle.closed][-limit:]
    outs = await cmv._cycle_outs(session, ctx, built, newest)
    summaries = []
    for cycle, out in zip(newest, outs, strict=True):
        purchases = cycle.purchases_value
        summaries.append(CycleSummary(out, purchases, out.entries_value - purchases))
    return summaries[::-1]


async def get_closings(session: AsyncSession, ctx: SecurityContext, *, limit: int) -> list[ClosingRef]:
    """The `limit` newest closings validated, complete or not, reversed ones too, newest first (D4)."""
    _check_limit(limit)
    rows = await repository.completed_closings(session, company_id=ctx.company_id)
    newest = sorted(rows, key=lambda row: (row.cut, row.code_number), reverse=True)[:limit]
    missing = await repository.unmeasured_items(
        session, company_id=ctx.company_id, closing_ids={row.execution_id for row in newest}
    )
    return [
        ClosingRef(
            execution_id=row.execution_id,
            code=format_code(row.code_number),
            cut_at=row.cut,
            day=cmv.operational_day(row.cut),
            complete=row.complete,
            missing_items=len(missing.get(row.execution_id, ())),
            reversed=row.reversed_at is not None,
        )
        for row in newest
    ]


async def get_count_pendings(session: AsyncSession, ctx: SecurityContext) -> CountPendings:
    """The pendings of the overview, and only them (Stock-Count 33 §6.3)."""
    overview = await schedule.build_overview(session, ctx)
    return CountPendings(awaiting_validation=overview.awaiting_validation, overdue=overview.overdue)
