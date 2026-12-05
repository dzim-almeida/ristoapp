"""Reads of the stock count for other modules (Stock-Count 29): the dashboard. No role check (D4):
the caller decided the access. Nothing here commits."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count.constants import RECENT_COUNTS_MAX, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import Completeness
from src.modules.stock_count.services.closing_day import closing_day_of
from src.modules.stock_count.services.schedule import build_overview


@dataclass(frozen=True, slots=True)
class CountRef:
    execution_id: uuid.UUID
    code: str  # "CT-0042"
    cut_at: datetime  # coalesce(cut_at, submitted_at)
    closing_day: date  # declared day the count closes, or the operational day of the cut (Stock-Count 31)
    completeness: str  # "complete" | "partial"
    missing_items: int  # 0 when complete


@dataclass(frozen=True, slots=True)
class CountPendings:
    awaiting_validation: int  # counts submitted and not yet validated
    overdue: int  # routines with an occurrence overdue
    last_complete_count_at: datetime | None


async def get_recent_counts(
    session: AsyncSession, ctx: SecurityContext, *, limit: int, complete_only: bool = False
) -> list[CountRef]:
    """Completed counts not reversed, the newest first (cut, then code); only the complete ones with
    `complete_only` (D3). A count validated before the series reads as partial."""
    if not 1 <= limit <= RECENT_COUNTS_MAX:
        raise ValueError(f"limit must be between 1 and {RECENT_COUNTS_MAX}")
    executions = await repository.recent_validated_executions(
        session, company_id=ctx.company_id, limit=limit, complete_only=complete_only
    )
    return [
        CountRef(
            execution_id=execution.id,
            code=format_code(execution.code_number),
            cut_at=execution.cut,
            closing_day=closing_day_of(execution),
            completeness=execution.completeness or Completeness.PARTIAL.value,
            missing_items=execution.missing_items or 0,
        )
        for execution in executions
    ]


async def get_count_pendings(session: AsyncSession, ctx: SecurityContext) -> CountPendings:
    """The three numbers of the overview the dashboard uses (D2)."""
    overview = await build_overview(session, ctx)
    return CountPendings(
        awaiting_validation=overview.awaiting_validation,
        overdue=overview.overdue,
        last_complete_count_at=overview.last_complete_count_at,
    )
