"""Routines: register, edit, pause, list, preview and responsibles (Stock-Count 03 §6.3)."""

import logging
import uuid
from datetime import timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.public import CompanyRole, MemberFilters, SecurityContext, get_active_member_by_user, list_members
from src.modules.inventory.public import clean_name, normalize_name, search_item_ids
from src.modules.stock_count import errors
from src.modules.stock_count.constants import DEFAULT_TIMEZONE, EXECUTION_ITEMS_MAX
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    ROUTINE_UNIQUE_NAME_CONSTRAINT,
    Frequency,
    RoutineStatus,
    StockCountGroup,
    StockCountRoutine,
)
from src.modules.stock_count.schemas.common import RefOut
from src.modules.stock_count.schemas.routines import (
    CreateRoutineRequest,
    ListRoutinesQuery,
    ResponsibleOut,
    RoutineGroupOut,
    RoutineListOut,
    RoutineOut,
    RoutinePreviewOut,
    RoutinePreviewRequest,
    RoutineStatusRequest,
    UpdateRoutineRequest,
    calendar_problem,
)
from src.modules.stock_count.services.composition import count_all
from src.modules.stock_count.services.recurrence import local_today, occurrences
from src.modules.stock_count.services.schedule import RoutineSchedule, execution_ref, load_schedules

logger = logging.getLogger(__name__)

RESPONSIBLE_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
RESPONSIBLES_PAGE = 100  # D9: the first page of the team is enough for a restaurant
PREVIEW_DATES = 3
PREVIEW_HORIZON_DAYS = 400
CALENDAR_FIELDS = ("frequency", "weekdays", "month_day", "scheduled_time", "starts_on")


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _constraint(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


def _list_fields(
    routine: StockCountRoutine, groups: list[StockCountGroup], unique_items: int, state: RoutineSchedule, ctx: SecurityContext
) -> dict:
    return {
        "id": routine.id,
        "name": routine.name,
        "status": routine.status,
        "modality": routine.modality,
        "frequency": routine.frequency,
        "weekdays": routine.weekdays,
        "month_day": routine.month_day,
        "scheduled_time": routine.scheduled_time,
        "timezone": routine.timezone,
        "default_responsible": RefOut(id=routine.default_responsible_id, name=routine.default_responsible_name),
        "all_items": routine.all_items,
        "groups": [RoutineGroupOut(id=group.id, name=group.name, is_active=group.is_active) for group in groups],
        "unique_item_count": unique_items,
        "next_date": state.next_date,
        "overdue_date": state.overdue_date,
        "startable_date": state.startable_date,
        "can_start": state.can_start_now and state.may_start(ctx),
        "not_performed_count": state.not_performed_count,
        "open_execution": execution_ref(state.open_execution),
        "last_changed_by_name": routine.last_changed_by_name,
    }


async def _item_counts(
    session: AsyncSession, ctx: SecurityContext, routines: list[StockCountRoutine]
) -> dict[uuid.UUID, int]:
    counts = await repository.count_routine_items(
        session, company_id=ctx.company_id, routine_ids=[routine.id for routine in routines]
    )
    everything = await count_all(session, ctx) if any(routine.all_items for routine in routines) else 0
    return {routine.id: everything if routine.all_items else counts.get(routine.id, 0) for routine in routines}


async def list_routines(
    session: AsyncSession, ctx: SecurityContext, query: ListRoutinesQuery
) -> tuple[list[RoutineListOut], int]:
    item_ids = await search_item_ids(session, ctx, query.search) if query.search else set()
    routines, total = await repository.list_routines(
        session,
        company_id=ctx.company_id,
        normalized_search=normalize_name(query.search) if query.search else None,
        search_item_ids=item_ids,
        group_id=query.group_id,
        status=query.status,
        frequency=query.frequency.value if query.frequency else None,
        responsible_id=query.responsible_id,
        offset=query.offset,
        limit=query.page_size,
    )
    ids = [routine.id for routine in routines]
    groups = await repository.get_routines_groups(session, company_id=ctx.company_id, routine_ids=ids)
    counts = await _item_counts(session, ctx, routines)
    states = await load_schedules(session, ctx, routines)
    items = [
        RoutineListOut(**_list_fields(routine, groups[routine.id], counts[routine.id], states[routine.id], ctx))
        for routine in routines
    ]
    return items, total


async def _routine_out(session: AsyncSession, ctx: SecurityContext, routine: StockCountRoutine) -> RoutineOut:
    await session.refresh(routine)  # server-side timestamps after a write
    groups = await repository.get_routines_groups(session, company_id=ctx.company_id, routine_ids=[routine.id])
    counts = await _item_counts(session, ctx, [routine])
    states = await load_schedules(session, ctx, [routine])
    return RoutineOut(
        **_list_fields(routine, groups[routine.id], counts[routine.id], states[routine.id], ctx),
        instructions=routine.instructions,
        starts_on=routine.starts_on,
        modality_locked=await repository.routine_has_started(session, company_id=ctx.company_id, routine_id=routine.id),
        created_at=routine.created_at,
        updated_at=routine.updated_at,
    )


async def _get_or_404(
    session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID, *, for_update: bool = False
) -> StockCountRoutine:
    routine = await repository.get_routine(session, company_id=ctx.company_id, routine_id=routine_id, for_update=for_update)
    if routine is None:
        raise errors.routine_not_found()
    return routine


async def get_routine(session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID) -> RoutineOut:
    return await _routine_out(session, ctx, await _get_or_404(session, ctx, routine_id))


async def _responsible_name(session: AsyncSession, ctx: SecurityContext, user_id: uuid.UUID) -> str:
    """The name of an able admin or stockist of the company (inactive, cook or another company:
    refused alike)."""
    member = await get_active_member_by_user(session, company_id=ctx.company_id, user_id=user_id)
    if member is None or member.role not in RESPONSIBLE_ROLES:
        raise errors.routine_responsible_invalid()
    return member.name


async def _check_groups(
    session: AsyncSession, ctx: SecurityContext, group_ids: list[uuid.UUID], already: set[uuid.UUID]
) -> None:
    """Unknown, another company's or a NEW inactive group is refused; an already linked group that
    was inactivated may stay; at least one must be active."""
    groups = {group.id: group for group in await repository.get_groups_by_ids(session, company_id=ctx.company_id, group_ids=group_ids)}
    for group_id in group_ids:
        group = groups.get(group_id)
        if group is None or (not group.is_active and group_id not in already):
            raise errors.routine_group_invalid()
    if not any(group.is_active for group in groups.values()):
        raise errors.routine_no_active_groups()


async def _write(session: AsyncSession, write) -> None:
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if _constraint(exc) == ROUTINE_UNIQUE_NAME_CONSTRAINT:
            raise errors.routine_name_taken() from None
        raise


async def create_routine(session: AsyncSession, ctx: SecurityContext, body: CreateRoutineRequest) -> RoutineOut:
    responsible_name = await _responsible_name(session, ctx, body.default_responsible_id)
    if not body.all_items:
        await _check_groups(session, ctx, body.group_ids, already=set())
    name = clean_name(body.name)
    routine = StockCountRoutine(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        name=name,
        normalized_name=normalize_name(name),
        instructions=body.instructions,
        default_responsible_id=body.default_responsible_id,
        default_responsible_name=responsible_name,
        modality=body.modality.value,
        frequency=body.frequency.value,
        weekdays=sorted(body.weekdays) if body.weekdays else None,
        month_day=body.month_day,
        starts_on=body.starts_on or local_today(DEFAULT_TIMEZONE),
        scheduled_time=body.scheduled_time,
        timezone=DEFAULT_TIMEZONE,
        status=RoutineStatus.ACTIVE.value,
        all_items=body.all_items,
        last_changed_by_name=ctx.name,
    )

    async def write() -> None:
        await repository.add_routine(session, routine)
        await repository.replace_routine_groups(
            session, company_id=ctx.company_id, routine_id=routine.id, group_ids=body.group_ids
        )

    await _write(session, write)
    await session.commit()
    _log("stock_count_routine_created", ctx, routine_id=str(routine.id))
    return await _routine_out(session, ctx, routine)


def _resulting_calendar(routine: StockCountRoutine, body: UpdateRoutineRequest) -> tuple[str, list[int] | None, int | None]:
    """The calendar after the PATCH. A new frequency drops the field of the old one that was not
    sent (daily after weekly loses the weekdays)."""
    sent = body.model_fields_set
    frequency = body.frequency.value if "frequency" in sent else routine.frequency
    weekdays = (sorted(body.weekdays) if body.weekdays else body.weekdays) if "weekdays" in sent else routine.weekdays
    month_day = body.month_day if "month_day" in sent else routine.month_day
    if "frequency" in sent and frequency != routine.frequency:
        if "weekdays" not in sent and frequency != Frequency.WEEKLY.value:
            weekdays = None
        if "month_day" not in sent and frequency != Frequency.MONTHLY.value:
            month_day = None
    problem = calendar_problem(Frequency(frequency), weekdays, month_day)
    if problem:
        raise errors.calendar_invalid(problem)
    return frequency, weekdays, month_day


async def update_routine(
    session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID, body: UpdateRoutineRequest
) -> RoutineOut:
    routine = await _get_or_404(session, ctx, routine_id, for_update=True)
    sent = body.model_fields_set
    frequency, weekdays, month_day = _resulting_calendar(routine, body)
    if "modality" in sent and body.modality.value != routine.modality:
        if await repository.routine_has_started(session, company_id=ctx.company_id, routine_id=routine.id):
            raise errors.routine_modality_locked()  # decision 35
    responsible_name = None
    if "default_responsible_id" in sent and body.default_responsible_id != routine.default_responsible_id:
        responsible_name = await _responsible_name(session, ctx, body.default_responsible_id)
    all_items = body.all_items if "all_items" in sent else routine.all_items
    group_ids = body.group_ids or []
    if (all_items and group_ids) or (routine.all_items and not all_items and not group_ids):
        raise errors.routine_scope_invalid()
    if group_ids:
        current = await repository.get_routines_groups(session, company_id=ctx.company_id, routine_ids=[routine.id])
        await _check_groups(session, ctx, group_ids, already={group.id for group in current[routine.id]})
    scheduled_time = body.scheduled_time if "scheduled_time" in sent else routine.scheduled_time
    calendar_changed = (frequency, weekdays, month_day, scheduled_time) != (
        routine.frequency, routine.weekdays, routine.month_day, routine.scheduled_time,
    )  # fmt: skip

    async def write() -> None:
        if "name" in sent:
            routine.name = clean_name(body.name)
            routine.normalized_name = normalize_name(routine.name)
        if "instructions" in sent:
            routine.instructions = body.instructions
        if "modality" in sent:
            routine.modality = body.modality.value
        routine.all_items = all_items
        if responsible_name is not None:
            routine.default_responsible_id = body.default_responsible_id
            routine.default_responsible_name = responsible_name
        routine.frequency, routine.weekdays, routine.month_day = frequency, weekdays, month_day
        routine.scheduled_time = scheduled_time
        # A new calendar holds from today on and never invents overdue dates behind (D2)
        if "starts_on" in sent:
            routine.starts_on = body.starts_on
        elif calendar_changed:
            routine.starts_on = local_today(routine.timezone)
        if sent:
            routine.last_changed_by_name = ctx.name
        await session.flush()
        if group_ids or all_items:
            await repository.replace_routine_groups(
                session, company_id=ctx.company_id, routine_id=routine.id, group_ids=group_ids
            )

    await _write(session, write)
    await session.commit()
    _log("stock_count_routine_updated", ctx, routine_id=str(routine.id), fields=sorted(sent))
    return await _routine_out(session, ctx, routine)


async def set_status(
    session: AsyncSession, ctx: SecurityContext, routine_id: uuid.UUID, body: RoutineStatusRequest
) -> RoutineOut:
    routine = await _get_or_404(session, ctx, routine_id, for_update=True)
    if routine.status != body.status:  # the same status changes nothing
        routine.status = body.status
        if body.status == RoutineStatus.ACTIVE.value:
            # The paused days do not become "not performed" (D2)
            routine.starts_on = local_today(routine.timezone)
        routine.last_changed_by_name = ctx.name
        await session.commit()
        _log("stock_count_routine_status_changed", ctx, routine_id=str(routine.id), status=body.status)
    return await _routine_out(session, ctx, routine)


async def preview_routine(session: AsyncSession, ctx: SecurityContext, body: RoutinePreviewRequest) -> RoutinePreviewOut:
    """The next dates and the item totals the form shows before saving (decision 37). Writes nothing."""
    today = local_today(DEFAULT_TIMEZONE)
    start = max(today, body.starts_on or today)
    dates = occurrences(
        frequency=body.frequency, starts_on=body.starts_on or today, weekdays=body.weekdays,
        month_day=body.month_day, date_from=start, date_to=start + timedelta(days=PREVIEW_HORIZON_DAYS),
    )  # fmt: skip
    if body.all_items:
        group_count, unique, shared = 0, await count_all(session, ctx), 0
    else:
        group_count, unique, shared = await repository.group_item_stats(
            session, company_id=ctx.company_id, group_ids=body.group_ids
        )
    return RoutinePreviewOut(
        next_dates=dates[:PREVIEW_DATES], group_count=group_count, unique_item_count=unique, shared_item_count=shared,
        too_large=unique > EXECUTION_ITEMS_MAX,
    )  # fmt: skip


async def list_responsibles(session: AsyncSession, ctx: SecurityContext) -> list[ResponsibleOut]:
    """Able admins and stockists, by name. The team lists active (pending included) members first,
    so the first page holds them (D9)."""
    members, _ = await list_members(
        session, company_id=ctx.company_id, filters=MemberFilters(), params=PaginationParams(page=1, page_size=RESPONSIBLES_PAGE)
    )
    able = [member for member in members if member.is_active and member.role in RESPONSIBLE_ROLES]
    return [
        ResponsibleOut(id=member.user_id, name=member.name, role=member.role.value)
        for member in sorted(able, key=lambda member: (normalize_name(member.name), str(member.user_id)))
    ]
