"""The last day of sales a closing includes (Stock-Count 59 §6.2 to §6.4; sales decisions 205 to 211).

The system suggests it by the hour of the measurement and only the admin writes it: the suggestion
never enters a number on its own. Nothing reads the day here; the CMV does (Stock-Count 60).
"""

import logging
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.constants import DEFAULT_TIMEZONE, OPERATIONAL_DAY_START_HOUR, SALES_DAY_SPLIT_HOUR
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import EventType, ExecutionKind, ExecutionStatus, StockCountExecution
from src.modules.stock_count.schemas.executions import ExecutionOut, SalesDayOut, SalesDayRequest
from src.modules.stock_count.services.events import record_event

logger = logging.getLogger(__name__)

_ZONE = ZoneInfo(DEFAULT_TIMEZONE)  # decision 9
_SHIFT = timedelta(hours=OPERATIONAL_DAY_START_HOUR)
_ONE_DAY = timedelta(days=1)
# A day is confirmed or corrected only once the count was finalized (decision 210)
_FINALIZED = (ExecutionStatus.AWAITING_VALIDATION.value, ExecutionStatus.COMPLETED.value)


def operational_day(moment: datetime) -> date:
    """The day from 4 a.m. to 4 a.m., local (count decision 131)."""
    return (moment.astimezone(_ZONE) - _SHIFT).date()


def suggested_sales_day(moment: datetime) -> date:
    """Sales decision 207: counted from 4 a.m. to before noon, the last sales are the ones of the day before;
    at any other time, the ones of the operational day itself."""
    hour = moment.astimezone(_ZONE).hour
    day = operational_day(moment)
    return day - _ONE_DAY if OPERATIONAL_DAY_START_HOUR <= hour < SALES_DAY_SPLIT_HOUR else day


@dataclass(frozen=True, slots=True)
class SalesDayLimits:
    earliest: date  # a day before the operational day of the first measurement
    latest: date  # the operational day of the finalization


def limits(first_measured: datetime, finalized: datetime) -> SalesDayLimits:
    """Sales decision 208."""
    return SalesDayLimits(operational_day(first_measured) - _ONE_DAY, operational_day(finalized))


def spans_days(first_measured: datetime, last_measured: datetime) -> bool:
    """The suggestion never goes back with the hour, so the first and the last measurement are enough."""
    return suggested_sales_day(first_measured) != suggested_sales_day(last_measured)


def measured_span(marks: Iterable[datetime], *, fallback: datetime) -> tuple[datetime, datetime]:
    """First and last measurement; a closing from before the measurements were dated counts by its cut."""
    moments = list(marks)
    return (min(moments), max(moments)) if moments else (fallback, fallback)


def check(kind: str, day: date, first_measured: datetime, finalized: datetime) -> None:
    """Refuses a day of a count that is not a closing, or out of the limits of decision 208."""
    if kind != ExecutionKind.CLOSING.value:
        raise errors.sales_day_invalid("Só uma contagem completa tem dia de vendas.")
    allowed = limits(first_measured, finalized)
    if not allowed.earliest <= day <= allowed.latest:
        raise errors.sales_day_invalid(
            f"O último dia de vendas deve ficar entre {allowed.earliest:%d/%m/%Y} e {allowed.latest:%d/%m/%Y}."
        )


async def record(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, day: date, suggested: date | None
) -> bool:
    """Writes the day and its event. Same day: nothing. Never commits."""
    previous = execution.last_sales_day
    if previous == day:
        return False
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.SALES_DAY_SET,
        details={
            "from": previous.isoformat() if previous else None,
            "to": day.isoformat(),
            "suggested": suggested.isoformat() if suggested else None,
        },
    )  # fmt: skip
    execution.last_sales_day = day
    await session.flush()
    return True


async def set_sales_day(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: SalesDayRequest
) -> ExecutionOut:
    """Confirms or corrects the day of a finalized closing, also a validated or reversed one (decision 210).
    Locks the count, so two corrections chain."""
    from src.modules.stock_count.services.executions import execution_out  # its reading imports this module

    execution = await repository.get_execution(
        session, company_id=ctx.company_id, execution_id=execution_id, for_update=True
    )
    if execution is None:
        raise errors.execution_not_found()
    if execution.status not in _FINALIZED:
        raise errors.execution_status_invalid(execution.status)
    span = await repository.measurement_span(session, company_id=ctx.company_id, execution_id=execution.id)
    first, last = span or measured_span((), fallback=execution.cut)
    check(execution.kind, body.last_sales_day, first, execution.submitted_at)
    changed = await record(session, ctx, execution, body.last_sales_day, suggested_sales_day(last))
    await session.commit()
    if changed:
        logger.info(
            "stock_count_sales_day_set",
            extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id)},
        )
    return await execution_out(session, ctx, execution)


async def sales_day_out(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> SalesDayOut | None:
    """The day of a closing as the admin reads it; None for another kind, a draft or a cancelled one."""
    if execution.kind != ExecutionKind.CLOSING.value or execution.status in (
        ExecutionStatus.DRAFT.value,
        ExecutionStatus.CANCELLED.value,
    ):
        return None
    span = await repository.measurement_span(session, company_id=ctx.company_id, execution_id=execution.id)
    # While it is being counted the finalization is now; a recount keeps the measurements of the others
    finalized = execution.submitted_at if execution.status in _FINALIZED else datetime.now(UTC)
    if span is None and execution.status in _FINALIZED:
        span = measured_span((), fallback=execution.cut)
    first = span[0] if span else finalized
    allowed = limits(first, finalized)
    return SalesDayOut(
        suggested=suggested_sales_day(span[1]) if span else None,
        confirmed=execution.last_sales_day,
        earliest=allowed.earliest,
        latest=allowed.latest,
        spans_days=spans_days(*span) if span else False,
    )
