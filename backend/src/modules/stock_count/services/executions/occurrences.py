"""Routine occurrences: start one, or cancel the day."""

import uuid
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import hold_item_references
from src.modules.stock_count import errors
from src.modules.stock_count.constants import SCHEDULE_WINDOW_FUTURE_DAYS, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EXECUTION_OPEN_PER_ROUTINE_INDEX,
    EXECUTION_ROUTINE_DATE_INDEX,
    EventType,
    ExecutionScope,
    ExecutionStatus,
    RoutineStatus,
    StockCountExecution,
    StockCountRoutine,
)
from src.modules.stock_count.schemas.executions import (
    ExecutionOut,
    OccurrenceCancelRequest,
    OccurrenceRequest,
)
from src.modules.stock_count.services import access
from src.modules.stock_count.services.composition import check_size, compose_routine
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.schedule import load_schedules
from src.modules.stock_count.services.executions.common import _constraint, _log, _now
from src.modules.stock_count.services.executions.reading import execution_out
from src.modules.stock_count.services.executions.writing import _guarded, _start, freeze, responsible_name


async def _locked_routine(session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID) -> StockCountRoutine:
    routine = await repository.get_routine(session, company_id=ctx.company_id, routine_id=routine_id, for_update=True)
    if routine is None:
        raise errors.routine_not_found()
    if routine.status != RoutineStatus.ACTIVE.value:
        raise errors.routine_paused()
    return routine


async def start_occurrence(
    session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID, body: OccurrenceRequest
) -> tuple[ExecutionOut, bool]:
    """Start today's occurrence or the overdue one (decision 11). Returns (execution, created).
    The routine lock serializes two clicks; the unique indexes are the last guard."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    routine = await _locked_routine(session, ctx, routine_id)
    if not access.is_admin(ctx):
        if routine.default_responsible_id != ctx.user_id:
            raise errors.not_responsible()
        if body.responsible_id is not None and body.responsible_id != ctx.user_id:
            raise errors.execution_action_forbidden()
    existing = await repository.get_execution_by_routine_date(
        session, company_id=ctx.company_id, routine_id=routine.id, scheduled_for=body.scheduled_for
    )
    if existing is not None:
        if existing.status == ExecutionStatus.CANCELLED.value:
            raise errors.occurrence_cancelled()
        return await execution_out(session, ctx, existing), False
    state = (await load_schedules(session, ctx, [routine]))[routine.id]
    startable = (body.scheduled_for == state.today and state.today in state.expected) or (
        body.scheduled_for == state.overdue_date
    )
    if not startable:
        raise errors.occurrence_invalid_date()
    if state.open_execution is not None:
        raise errors.occurrence_blocked_by_open(format_code(state.open_execution.code_number))
    if body.responsible_id is not None:
        responsible_id = body.responsible_id
        name = await responsible_name(session, ctx, responsible_id)
    else:
        responsible_id = routine.default_responsible_id
        name = await responsible_name(session, ctx, responsible_id, invalid=errors.default_responsible_inactive)
    composition = await compose_routine(session, ctx, routine)
    check_size(composition)
    execution = StockCountExecution(
        id=uuid.uuid4(), company_id=ctx.company_id, created_by=ctx.user_id, scope=ExecutionScope.ROUTINE.value,
        routine_id=routine.id, routine_name=routine.name, scheduled_for=body.scheduled_for, timezone=routine.timezone,
        modality=routine.modality, instructions=routine.instructions, status=ExecutionStatus.DRAFT.value,
        default_responsible_id=routine.default_responsible_id, responsible_id=responsible_id, responsible_name=name,
        created_by_name=ctx.name,
    )  # fmt: skip

    async def write() -> None:
        execution.code_number = await repository.next_code_number(session, company_id=ctx.company_id)
        # Born in progress (Stock-Count 01 D2): the status is set with started_at in _start
        execution.status, execution.started_at = ExecutionStatus.IN_PROGRESS.value, _now()
        await repository.add_execution(session, execution)
        items = await freeze(session, ctx, execution, composition)
        await _start(session, ctx, execution, items)

    try:
        await _guarded(session, ctx, write)
    except IntegrityError as exc:
        constraint = _constraint(exc)
        if constraint == EXECUTION_ROUTINE_DATE_INDEX:
            raced = await repository.get_execution_by_routine_date(
                session, company_id=ctx.company_id, routine_id=routine.id, scheduled_for=body.scheduled_for
            )
            return await execution_out(session, ctx, raced), False
        if constraint == EXECUTION_OPEN_PER_ROUTINE_INDEX:
            open_ones = await repository.open_executions_by_routine(session, company_id=ctx.company_id, routine_ids=[routine.id])
            raise errors.occurrence_blocked_by_open(format_code(open_ones[routine.id].code_number)) from None
        raise
    await session.commit()
    _log("stock_count_occurrence_started", ctx, execution_id=str(execution.id), routine_id=str(routine.id))
    return await execution_out(session, ctx, execution), True


async def cancel_occurrence(
    session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID, body: OccurrenceCancelRequest
) -> tuple[ExecutionOut, bool]:
    """Cancel a day with a reason (decision 10): today, the overdue or a future date up to 30 days
    that the rule expects (D5). Returns (execution, created)."""
    routine = await _locked_routine(session, ctx, routine_id)
    existing = await repository.get_execution_by_routine_date(
        session, company_id=ctx.company_id, routine_id=routine.id, scheduled_for=body.scheduled_for
    )
    if existing is not None:
        if existing.status == ExecutionStatus.CANCELLED.value:
            return await execution_out(session, ctx, existing), False
        raise errors.occurrence_already_started()
    state = (await load_schedules(session, ctx, [routine]))[routine.id]
    day = body.scheduled_for
    allowed = day == state.overdue_date or (
        day in state.expected and state.today <= day <= state.today + timedelta(days=SCHEDULE_WINDOW_FUTURE_DAYS)
    )
    if not allowed:
        raise errors.occurrence_invalid_date()
    now = _now()
    execution = StockCountExecution(
        id=uuid.uuid4(), company_id=ctx.company_id, created_by=ctx.user_id, scope=ExecutionScope.ROUTINE.value,
        routine_id=routine.id, routine_name=routine.name, scheduled_for=day, timezone=routine.timezone,
        modality=routine.modality, instructions=routine.instructions, status=ExecutionStatus.CANCELLED.value,
        default_responsible_id=routine.default_responsible_id, responsible_id=routine.default_responsible_id,
        responsible_name=routine.default_responsible_name, created_by_name=ctx.name, cancelled_at=now,
        cancelled_by=ctx.user_id, cancelled_by_name=ctx.name, cancel_reason=body.reason,
    )  # fmt: skip

    async def write() -> None:
        execution.code_number = await repository.next_code_number(session, company_id=ctx.company_id)
        await repository.add_execution(session, execution)
        await record_event(
            session, ctx, execution_id=execution.id, event_type=EventType.DAY_CANCELLED, reason=body.reason,
            details={"scheduled_for": day.isoformat()},
        )  # fmt: skip

    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if _constraint(exc) == EXECUTION_ROUTINE_DATE_INDEX:
            raise errors.occurrence_already_started() from None
        raise
    await session.commit()
    _log("stock_count_day_cancelled", ctx, execution_id=str(execution.id), routine_id=str(routine.id))
    return await execution_out(session, ctx, execution), True
