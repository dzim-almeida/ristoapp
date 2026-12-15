"""Virtual occurrences, overdue, not performed and the overview (Stock-Count 03 §6.2).

Everything here is computed on read and nothing is written (decision 10): an occurrence becomes a
row only when someone starts or cancels it (Stock-Count 04).
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.constants import (
    DEFAULT_TIMEZONE,
    SCHEDULE_RANGE_MAX_DAYS,
    SCHEDULE_WINDOW_FUTURE_DAYS,
    SCHEDULE_WINDOW_PAST_DAYS,
    format_code,
)
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import RoutineStatus, StockCountExecution, StockCountRoutine
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut
from src.modules.stock_count.schemas.routines import ExecutionRefOut
from src.modules.stock_count.schemas.schedule import OverviewOut, ScheduleItemOut, ScheduleQuery
from src.modules.stock_count.services.recurrence import local_today, occurrences

DEFAULT_PERIOD_DAYS = 6  # today to today + 6


@dataclass
class RoutineSchedule:
    """What the calendar of a routine says today (decisions 10, 11 and 20)."""

    routine: StockCountRoutine
    today: date
    expected: list[date] = field(default_factory=list)  # in the window
    recorded: dict[date, StockCountExecution] = field(default_factory=dict)  # 90 days back to 30 ahead
    overdue_date: date | None = None
    not_performed_count: int = 0
    next_date: date | None = None
    startable_date: date | None = None
    open_execution: StockCountExecution | None = None

    @property
    def is_active(self) -> bool:
        return self.routine.status == RoutineStatus.ACTIVE.value

    def may_start(self, ctx: SecurityContext) -> bool:
        """The caller may start an occurrence now: an active routine without an open execution,
        and an admin or the default responsible (decision 13)."""
        allowed = ctx.role == CompanyRole.ADMIN or self.routine.default_responsible_id == ctx.user_id
        return self.is_active and self.open_execution is None and allowed

    @property
    def can_start_now(self) -> bool:
        return self.startable_date is not None


def window_of(today: date, starts_on: date) -> tuple[date, date]:
    return max(starts_on, today - timedelta(days=SCHEDULE_WINDOW_PAST_DAYS)), today + timedelta(
        days=SCHEDULE_WINDOW_FUTURE_DAYS
    )


def compute(
    routine: StockCountRoutine,
    executions: Collection[StockCountExecution],
    open_execution: StockCountExecution | None,
    *,
    now: datetime | None = None,
) -> RoutineSchedule:
    """The schedule of one routine from its recorded executions (any status, the cancelled day
    included) and its open execution."""
    today = local_today(routine.timezone, now)
    state = RoutineSchedule(routine=routine, today=today, open_execution=open_execution)
    window_from, window_to = window_of(today, routine.starts_on)
    # What was recorded stays visible even before starts_on (a resumed routine moves it to today)
    recorded_from = today - timedelta(days=SCHEDULE_WINDOW_PAST_DAYS)
    state.recorded = {
        execution.scheduled_for: execution
        for execution in executions
        if execution.routine_id == routine.id and recorded_from <= execution.scheduled_for <= window_to
    }
    if not state.is_active:  # a paused routine has no virtual occurrence, not even past ones (D3)
        return state
    state.expected = occurrences(
        frequency=routine.frequency, starts_on=routine.starts_on, weekdays=routine.weekdays,
        month_day=routine.month_day, date_from=window_from, date_to=window_to,
    )  # fmt: skip
    last_recorded = max((day for day in state.recorded if day <= today), default=None)
    missed = [day for day in state.expected if day < today and day not in state.recorded]
    # Only the most recent missed date after the last recorded execution can still start (D1)
    state.overdue_date = max(
        (day for day in missed if last_recorded is None or day > last_recorded), default=None
    )
    state.not_performed_count = len(missed) - (1 if state.overdue_date else 0)
    state.next_date = next((day for day in state.expected if day >= today and day not in state.recorded), None)
    today_pending = today in state.expected and today not in state.recorded
    state.startable_date = today if today_pending else state.overdue_date
    return state


async def load_schedules(
    session: AsyncSession, ctx: SecurityContext, routines: Collection[StockCountRoutine]
) -> dict[uuid.UUID, RoutineSchedule]:
    """The schedules of many routines in two queries (RNF-10)."""
    if not routines:
        return {}
    now = datetime.now(UTC)
    todays = [local_today(routine.timezone, now) for routine in routines]
    date_from = min(todays) - timedelta(days=SCHEDULE_WINDOW_PAST_DAYS)
    date_to = max(todays) + timedelta(days=SCHEDULE_WINDOW_FUTURE_DAYS)
    ids = [routine.id for routine in routines]
    executions = await repository.list_executions_in_window(
        session, company_id=ctx.company_id, routine_ids=ids, date_from=date_from, date_to=date_to
    )
    open_ones = await repository.open_executions_by_routine(session, company_id=ctx.company_id, routine_ids=ids)
    return {
        routine.id: compute(routine, executions, open_ones.get(routine.id), now=now) for routine in routines
    }


def execution_ref(execution: StockCountExecution | None) -> ExecutionRefOut | None:
    if execution is None:
        return None
    return ExecutionRefOut(id=execution.id, code=format_code(execution.code_number), status=execution.status)


def _check_period(today: date, date_from: date, date_to: date) -> None:
    earliest = today - timedelta(days=SCHEDULE_WINDOW_PAST_DAYS)
    latest = today + timedelta(days=SCHEDULE_WINDOW_FUTURE_DAYS)
    if (
        date_from > date_to
        or (date_to - date_from).days + 1 > SCHEDULE_RANGE_MAX_DAYS
        or date_from < earliest
        or date_to > latest
    ):
        raise errors.schedule_range_invalid()


def _occurrence(state: RoutineSchedule, day: date, ctx: SecurityContext) -> ScheduleItemOut | None:
    routine = state.routine
    if day > state.today:
        condition = "planned"
    elif day == state.today:
        condition = "today"
    elif day == state.overdue_date:
        condition = "overdue"
    else:
        return None  # a not performed date is only counted
    startable = condition != "planned"
    blocked = state.open_execution if startable else None
    return ScheduleItemOut(
        routine=RefOut(id=routine.id, name=routine.name),
        scheduled_for=day,
        scheduled_time=routine.scheduled_time,
        kind="occurrence",
        condition=condition,
        execution=None,
        responsible=RefOut(id=routine.default_responsible_id, name=routine.default_responsible_name),
        modality=routine.modality,
        can_start=startable and state.may_start(ctx),
        blocked_by=CodeRefOut(id=blocked.id, code=format_code(blocked.code_number)) if blocked else None,
    )


def _recorded(routine: StockCountRoutine, execution: StockCountExecution) -> ScheduleItemOut:
    return ScheduleItemOut(
        routine=RefOut(id=routine.id, name=routine.name),
        scheduled_for=execution.scheduled_for,
        scheduled_time=routine.scheduled_time,
        kind="execution",
        condition=None,
        execution=execution_ref(execution),
        responsible=RefOut(id=execution.responsible_id, name=execution.responsible_name),
        modality=execution.modality,
        can_start=False,
        blocked_by=None,
    )


async def build_schedule(session: AsyncSession, ctx: SecurityContext, query: ScheduleQuery) -> list[ScheduleItemOut]:
    today = local_today(DEFAULT_TIMEZONE)
    date_from = query.date_from or today
    date_to = query.date_to or today + timedelta(days=DEFAULT_PERIOD_DAYS)
    _check_period(today, date_from, date_to)
    routines = await repository.list_all_routines(session, company_id=ctx.company_id, routine_id=query.routine_id)
    states = await load_schedules(session, ctx, routines)
    items: list[ScheduleItemOut] = []
    for state in states.values():
        for day, execution in state.recorded.items():
            if date_from <= day <= date_to:
                items.append(_recorded(state.routine, execution))
        for day in state.expected:
            if date_from <= day <= date_to and day not in state.recorded:
                item = _occurrence(state, day, ctx)
                if item is not None:
                    items.append(item)
    items.sort(key=lambda item: (item.scheduled_for, item.scheduled_time or time.min, item.routine.name))
    return items


async def build_overview(session: AsyncSession, ctx: SecurityContext) -> OverviewOut:
    """Indicators count executions (decision 32), in the module's time zone (D5)."""
    zone = ZoneInfo(DEFAULT_TIMEZONE)
    today = local_today(DEFAULT_TIMEZONE)
    month_start = datetime(today.year, today.month, 1, tzinfo=zone)
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    counts = await repository.overview_counts(
        session, company_id=ctx.company_id, today=today, month_start=month_start, month_end=next_month
    )
    routines = await repository.list_all_routines(session, company_id=ctx.company_id, active_only=True)
    states = (await load_schedules(session, ctx, routines)).values()
    virtual_today = sum(1 for state in states if today in state.expected and today not in state.recorded)
    return OverviewOut(
        today=today,
        scheduled_today=counts["scheduled_today"] + virtual_today,
        in_progress=counts["in_progress"],
        awaiting_validation=counts["awaiting_validation"],
        completed_this_month=counts["completed_this_month"],
        overdue=sum(1 for state in states if state.overdue_date is not None),
        last_complete_count_at=await repository.last_complete_cut(session, company_id=ctx.company_id),
    )
