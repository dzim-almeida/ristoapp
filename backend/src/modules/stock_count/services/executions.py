"""Executions: ad hoc counts, routine occurrences, the frozen composition, the first round and the
life cycle (start, assign, cancel) (Stock-Count 04 §6.2).

The stock reference of a round is read only when the execution starts (D1); nothing here writes
the ledger (decision 1).
"""

import logging
import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext, get_active_member_by_user
from src.modules.inventory.public import get_stock_markers, normalize_name, search_item_ids
from src.modules.stock_count import errors
from src.modules.stock_count.constants import DEFAULT_TIMEZONE, SCHEDULE_WINDOW_FUTURE_DAYS, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EXECUTION_OPEN_PER_ROUTINE_INDEX,
    EXECUTION_ROUTINE_DATE_INDEX,
    EXECUTION_OPEN_CLOSING_INDEX,
    EventType,
    ExecutionKind,
    ExecutionScope,
    ExecutionStatus,
    Modality,
    RoundKind,
    RoundStatus,
    RoutineStatus,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountItem,
    StockCountRound,
    StockCountRoutine,
)
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut
from src.modules.stock_count.schemas.executions import (
    AssignRequest,
    CancelRequest,
    CreateExecutionRequest,
    ExecutionListOut,
    ExecutionOrigin,
    ExecutionOut,
    GroupProgressOut,
    ListExecutionsQuery,
    OccurrenceCancelRequest,
    OccurrenceRequest,
    OverlapOut,
    PreviewGroupOut,
    PreviewOut,
    ProgressOut,
    SelectionBody,
)
from src.modules.stock_count.services import access
from src.modules.stock_count.services.divergence import accuracy
from src.modules.stock_count.services.composition import (
    Composition,
    check_size,
    compose,
    compose_routine,
    covers_all,
    covers_all_ids,
)
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.schedule import load_schedules

logger = logging.getLogger(__name__)

RESPONSIBLE_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
RESULT_STATUSES = (ExecutionStatus.AWAITING_VALIDATION.value, ExecutionStatus.COMPLETED.value)
WORKING_STATUSES = (
    ExecutionStatus.DRAFT.value,
    ExecutionStatus.IN_PROGRESS.value,
    ExecutionStatus.AWAITING_VALIDATION.value,
)
_ITEM_FK = "fk_stock_count_items_item_id_inventory_items"
_CODE_SEARCH = re.compile(r"^(?:ct-?)?0*(\d{1,9})$", re.IGNORECASE)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _constraint(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


def _now() -> datetime:
    return datetime.now(UTC)


# --- reading ----------------------------------------------------------------------------------


def _origin(execution: StockCountExecution) -> ExecutionOrigin:
    if execution.routine_id is not None:
        return ExecutionOrigin.ROUTINE
    if execution.corrects_execution_id is not None:
        return ExecutionOrigin.CORRECTION
    return ExecutionOrigin.AD_HOC


def _code_ref(ref: tuple[uuid.UUID, int] | None) -> CodeRefOut | None:
    return CodeRefOut(id=ref[0], code=format_code(ref[1])) if ref else None


async def _list_fields(
    session: AsyncSession, ctx: SecurityContext, executions: list[StockCountExecution]
) -> dict[uuid.UUID, dict]:
    """The list fields of many executions in a fixed number of queries."""
    ids = [execution.id for execution in executions]
    progress = await repository.executions_progress(session, company_id=ctx.company_id, execution_ids=ids)
    moved = await repository.moved_counts(session, company_id=ctx.company_id, execution_ids=ids)
    corrects, corrected_by = await repository.correction_links(session, company_id=ctx.company_id, executions=executions)
    closing_of = await repository.closing_refs(session, company_id=ctx.company_id, executions=executions)
    validated_closings = [
        execution.id
        for execution in executions
        if execution.kind == ExecutionKind.CLOSING.value and execution.status == ExecutionStatus.COMPLETED.value
    ]
    missing_at = await repository.missing_counts(session, company_id=ctx.company_id, closing_ids=validated_closings)
    reviewable = [execution.id for execution in executions if execution.status in RESULT_STATUSES]
    accuracies = await repository.accuracy_counts(session, company_id=ctx.company_id, execution_ids=reviewable)
    result = {}
    for execution in executions:
        total, counted, excluded = progress.get(execution.id, (0, 0, 0))
        result[execution.id] = {
            "id": execution.id,
            "code": format_code(execution.code_number),
            "scope": execution.scope,
            "kind": execution.kind,
            "origin": _origin(execution),
            "status": execution.status,
            "modality": execution.modality,
            "routine": RefOut(id=execution.routine_id, name=execution.routine_name) if execution.routine_id else None,
            "scheduled_for": execution.scheduled_for,
            "responsible": RefOut(id=execution.responsible_id, name=execution.responsible_name),
            "progress": ProgressOut(total=total, counted=counted, pending=total - counted - excluded, excluded=excluded),
            "moved_count": moved.get(execution.id, 0),
            "day_cancelled": execution.status == ExecutionStatus.CANCELLED.value
            and execution.routine_id is not None
            and execution.started_at is None,
            "created_at": execution.created_at,
            "started_at": execution.started_at,
            "submitted_at": execution.submitted_at,
            "cut_at": execution.cut,
            "validated_at": execution.validated_at,
            "cancelled_at": execution.cancelled_at,
            "completeness": execution.completeness,
            "missing_items": execution.missing_items,
            "reversed_at": execution.reversed_at,
            "corrects": _code_ref(corrects.get(execution.id)),
            "corrected_by": _code_ref(corrected_by.get(execution.id)),
            # Same count as the result summary (Stock-Count 06); None before the submission
            "accuracy": accuracy(*accuracies[execution.id]) if execution.id in accuracies else None,
            "closing": _code_ref(closing_of.get(execution.id)),
            "closing_missing_items": missing_at.get(execution.id, 0) if execution.id in validated_closings else None,
        }
    return result


async def list_executions(
    session: AsyncSession, ctx: SecurityContext, query: ListExecutionsQuery
) -> tuple[list[ExecutionListOut], int]:
    code_match = _CODE_SEARCH.match(query.search) if query.search else None
    item_ids = await search_item_ids(session, ctx, query.search) if query.search else set()
    executions, total = await repository.list_executions(
        session,
        company_id=ctx.company_id,
        status=query.status.value if query.status else None,
        scope=query.scope.value if query.scope else None,
        kind=query.kind.value if query.kind else None,
        routine_id=query.routine_id,
        responsible_id=query.responsible_id,
        date_from=query.date_from,
        date_to=query.date_to,
        origin=query.origin.value if query.origin else None,
        code_number=int(code_match.group(1)) if code_match else None,
        normalized_search=normalize_name(query.search) if query.search else None,
        search_item_ids=item_ids,
        sort=query.sort.value,
        offset=query.offset,
        limit=query.page_size,
    )
    fields = await _list_fields(session, ctx, executions)
    return [ExecutionListOut(**fields[execution.id]) for execution in executions], total


async def execution_out(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> ExecutionOut:
    await session.refresh(execution)  # server-side timestamps after a write
    fields = (await _list_fields(session, ctx, [execution]))[execution.id]
    groups = await repository.groups_progress(session, company_id=ctx.company_id, execution_id=execution.id)
    overlaps = await repository.overlaps(session, company_id=ctx.company_id, execution_id=execution.id)
    return ExecutionOut(
        **fields,
        timezone=execution.timezone,
        instructions=execution.instructions,
        created_by_name=execution.created_by_name,
        validated_by_name=execution.validated_by_name,
        cancelled_by_name=execution.cancelled_by_name,
        cancel_reason=execution.cancel_reason,
        reversed_by_name=execution.reversed_by_name,
        reversal_reason=execution.reversal_reason,
        last_saved_at=await repository.last_saved_at(session, company_id=ctx.company_id, execution_id=execution.id),
        groups=[
            GroupProgressOut(id=group.id, name=group.group_name, position=group.position, total=total, counted=counted, excluded=excluded)
            for group, total, counted, excluded in groups
        ],
        overlaps=[
            OverlapOut(execution=CodeRefOut(id=other_id, code=format_code(number)), item_count=count)
            for other_id, number, count in overlaps
        ],
    )


async def get_or_404(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, *, for_update: bool = False
) -> StockCountExecution:
    execution = await repository.get_execution(
        session, company_id=ctx.company_id, execution_id=execution_id, for_update=for_update
    )
    if execution is None:
        raise errors.execution_not_found()
    return execution


async def get_execution(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> ExecutionOut:
    return await execution_out(session, ctx, await get_or_404(session, ctx, execution_id))


# --- writing helpers --------------------------------------------------------------------------


async def responsible_name(
    session: AsyncSession, ctx: SecurityContext, user_id: uuid.UUID, *, invalid=errors.responsible_invalid
) -> str:
    """The name of an able admin or stockist of the company; anything else is refused alike."""
    member = await get_active_member_by_user(session, company_id=ctx.company_id, user_id=user_id)
    if member is None or member.role not in RESPONSIBLE_ROLES:
        raise invalid()
    return member.name


async def freeze(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, composition: Composition
) -> list[StockCountItem]:
    """Write the frozen composition: groups, one item per stock item with its copies (decision 23)
    and which items each group brings."""
    items = [
        StockCountItem(
            id=uuid.uuid4(), company_id=ctx.company_id, execution_id=execution.id, item_id=info.id, position=position,
            item_name=info.name, item_sku=info.sku, category_name=info.category, kind=info.kind.value,
            unit=info.unit.value, base_unit=info.base_unit.value, status="pending",
        )  # fmt: skip
        for position, info in enumerate(composition.items)
    ]
    by_item = {item.item_id: item.id for item in items}
    groups = [
        StockCountExecutionGroup(
            id=uuid.uuid4(), company_id=ctx.company_id, execution_id=execution.id, group_id=frozen.group_id,
            group_name=frozen.name, position=position,
        )  # fmt: skip
        for position, frozen in enumerate(composition.groups)
    ]
    links = [
        {"company_id": ctx.company_id, "execution_group_id": group.id, "count_item_id": by_item[item_id], "position": position}
        for group, frozen in zip(groups, composition.groups, strict=True)
        for position, item_id in enumerate(frozen.item_ids)
    ]
    await repository.add_frozen(session, groups=groups, items=items, links=links)
    return items


async def open_first_rounds(session: AsyncSession, ctx: SecurityContext, items: list[StockCountItem]) -> None:
    """Round 1 of each item with the stock reference and the ledger marker of now (decision 6), read
    in one statement."""
    markers = await get_stock_markers(session, ctx, [item.item_id for item in items])
    now = _now()
    rounds = []
    for item in items:
        marker = markers.get(item.item_id)
        rounds.append(
            StockCountRound(
                company_id=ctx.company_id, count_item_id=item.id, number=1, kind=RoundKind.INITIAL.value,
                status=RoundStatus.OPEN.value, reference_balance=marker.balance if marker else 0,
                reference_average_cost=marker.average_cost if marker else None,
                ledger_marker_start=marker.entry_number if marker else 0, reference_taken_at=now, started_at=now,
            )  # fmt: skip
        )
    await repository.add_rounds(session, rounds)


async def _classify(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, items: list[StockCountItem]
) -> None:
    """The kind is set when the count starts (D1): the frozen items against what is countable now.
    A late count keeps its kind. One closing is open per company (D4)."""
    if execution.kind == ExecutionKind.LATE.value:
        return
    if not await covers_all_ids(session, ctx, {item.item_id for item in items}):
        execution.kind = ExecutionKind.REGULAR.value
        return
    open_closing = await repository.get_open_closing(session, company_id=ctx.company_id)
    if open_closing is not None and open_closing.id != execution.id:
        raise errors.closing_already_open(format_code(open_closing.code_number))
    execution.kind = ExecutionKind.CLOSING.value


async def _start(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, items: list[StockCountItem]) -> None:
    await _classify(session, ctx, execution, items)
    await open_first_rounds(session, ctx, items)
    # Status and its columns together, after every read (autoflush learning of 2026-10-29)
    execution.status = ExecutionStatus.IN_PROGRESS.value
    execution.started_at = _now()
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.STARTED,
        details={"scope": execution.scope, "modality": execution.modality, "items": len(items), "responsible": execution.responsible_name},
    )  # fmt: skip


async def _guarded(session: AsyncSession, ctx: SecurityContext, write) -> None:
    """Run the writes in a savepoint: an item that vanished meanwhile becomes SELECTION_INVALID, a
    second closing started at the same time becomes CLOSING_ALREADY_OPEN, and the counter number
    goes back with everything else."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        constraint = _constraint(exc)
        if constraint == _ITEM_FK:
            raise errors.selection_invalid() from None
        if constraint == EXECUTION_OPEN_CLOSING_INDEX:
            raced = await repository.get_open_closing(session, company_id=ctx.company_id)
            if raced is not None:
                raise errors.closing_already_open(format_code(raced.code_number)) from None
        raise


# --- ad hoc -----------------------------------------------------------------------------------


async def preview(session: AsyncSession, ctx: SecurityContext, body: SelectionBody) -> PreviewOut:
    """The deduplicated summary before opening (decision 22). Writes nothing."""
    composition = await compose(session, ctx, body)
    return PreviewOut(
        item_count=len(composition.items),
        skipped_inactive=composition.skipped_inactive,
        groups=[PreviewGroupOut(id=group.group_id, name=group.name, item_count=len(group.item_ids)) for group in composition.groups],
        too_large=composition.too_large,
        closing=await covers_all(session, ctx, composition),
    )


async def create_ad_hoc(
    session: AsyncSession, ctx: SecurityContext, body: CreateExecutionRequest, *, corrects: StockCountExecution | None = None,
    late_of: StockCountExecution | None = None,
) -> ExecutionOut:
    """A draft with the frozen composition, or in progress with `start` (D1 and D2). The stockist
    only creates for himself and blind (decisions 13 and 17)."""
    if not access.is_admin(ctx):
        if body.modality is Modality.OPEN or (body.responsible_id is not None and body.responsible_id != ctx.user_id):
            raise errors.execution_action_forbidden()
    responsible_id = body.responsible_id or ctx.user_id
    name = await responsible_name(session, ctx, responsible_id)
    composition = await compose(session, ctx, body)
    check_size(composition)
    execution = StockCountExecution(
        id=uuid.uuid4(), company_id=ctx.company_id, created_by=ctx.user_id, scope=body.scope,
        timezone=DEFAULT_TIMEZONE, modality=(body.modality or Modality.BLIND).value, instructions=body.instructions,
        status=ExecutionStatus.DRAFT.value, responsible_id=responsible_id, responsible_name=name,
        created_by_name=ctx.name, corrects_execution_id=corrects.id if corrects else None,
        kind=ExecutionKind.LATE.value if late_of else ExecutionKind.REGULAR.value,
        closing_execution_id=late_of.id if late_of else None,
    )  # fmt: skip

    async def write() -> None:
        execution.code_number = await repository.next_code_number(session, company_id=ctx.company_id)
        await repository.add_execution(session, execution)
        items = await freeze(session, ctx, execution, composition)
        if body.start:
            await _start(session, ctx, execution, items)

    await _guarded(session, ctx, write)
    await session.commit()
    _log("stock_count_execution_created", ctx, execution_id=str(execution.id), items=len(composition.items))
    return await execution_out(session, ctx, execution)


async def start(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> ExecutionOut:
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.IN_PROGRESS.value:
        return await execution_out(session, ctx, execution)  # a resend never duplicates (D3)
    if execution.status != ExecutionStatus.DRAFT.value:
        raise errors.execution_status_invalid(execution.status)
    access.require_responsible_or_admin(execution, ctx)
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    await _guarded(session, ctx, lambda: _start(session, ctx, execution, items))
    await session.commit()
    _log("stock_count_execution_started", ctx, execution_id=str(execution.id))
    return await execution_out(session, ctx, execution)


# --- routine occurrences ----------------------------------------------------------------------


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


# --- life cycle -------------------------------------------------------------------------------


async def assign(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: AssignRequest) -> ExecutionOut:
    """Reassign (the admin assumes with his own id). The authorship of earlier measurements never
    changes (decision 12)."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status not in WORKING_STATUSES:
        raise errors.execution_status_invalid(execution.status)
    await reassign(session, ctx, execution, body.responsible_id)
    await session.commit()
    return await execution_out(session, ctx, execution)


async def reassign(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, responsible_id: uuid.UUID, *, invalid=errors.responsible_invalid
) -> None:
    """Change the responsible with the `assigned` event; the same responsible changes nothing."""
    name = await responsible_name(session, ctx, responsible_id, invalid=invalid)
    if responsible_id == execution.responsible_id:
        return
    previous = execution.responsible_name
    execution.responsible_id, execution.responsible_name = responsible_id, name
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.ASSIGNED, details={"from": previous, "to": name}
    )
    _log("stock_count_execution_assigned", ctx, execution_id=str(execution.id))


async def cancel(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: CancelRequest) -> ExecutionOut:
    """Cancel with a reason; items, rounds and measurements stay (decision 25)."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.CANCELLED.value:
        return await execution_out(session, ctx, execution)
    if execution.status not in WORKING_STATUSES:
        raise errors.execution_status_invalid(execution.status)
    access.require_can_cancel(execution, ctx)
    execution.status = ExecutionStatus.CANCELLED.value
    execution.cancelled_at, execution.cancelled_by, execution.cancelled_by_name = _now(), ctx.user_id, ctx.name
    execution.cancel_reason = body.reason
    await record_event(session, ctx, execution_id=execution.id, event_type=EventType.CANCELLED, reason=body.reason)
    await session.commit()
    _log("stock_count_execution_cancelled", ctx, execution_id=str(execution.id))
    return await execution_out(session, ctx, execution)

