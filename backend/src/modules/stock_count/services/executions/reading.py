"""Listing and reading executions (Stock-Count 04 §6.2)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import normalize_name, search_item_ids
from src.modules.stock_count import errors
from src.modules.stock_count.constants import SALES_COMPARISON_ENABLED, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import ExecutionKind, ExecutionStatus, StockCountExecution
from src.modules.stock_count.database.repository.common import COOK_VISIBLE_STATUSES
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut
from src.modules.stock_count.schemas.executions import (
    CardOut,
    CookExecutionListOut,
    CookExecutionOut,
    ExecutionListOut,
    ExecutionOrigin,
    ExecutionOut,
    GroupProgressOut,
    ListExecutionsQuery,
    OverlapOut,
    ProgressOut,
)
from src.modules.stock_count.services import access, sales_day
from src.modules.stock_count.services.divergence import accuracy
from src.modules.stock_count.services.executions.common import RESULT_STATUSES, _CODE_SEARCH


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
            "name": execution.name,
            "display_name": execution.display_name,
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


def _card_out(card, total: int, counted: int, excluded: int) -> CardOut:
    return CardOut(
        id=card.id, name=card.group_name, position=card.position, total=total, counted=counted, excluded=excluded,
        submitted_at=card.submitted_at, submitted_by_name=card.submitted_by_name,
    )  # fmt: skip


def _cook_list_fields(execution: StockCountExecution, cards: list[CardOut]) -> dict:
    return {
        "id": execution.id, "code": format_code(execution.code_number), "name": execution.name,
        "display_name": execution.display_name, "status": execution.status, "started_at": execution.started_at,
        "cards": cards,
    }  # fmt: skip


async def list_executions(
    session: AsyncSession, ctx: SecurityContext, query: ListExecutionsQuery
) -> tuple[list[ExecutionListOut | CookExecutionListOut], int]:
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
        cook_user_id=ctx.user_id if access.is_cook(ctx) else None,
    )
    if access.is_cook(ctx):
        by_execution = await repository.cards_of_user_in(
            session, company_id=ctx.company_id, execution_ids=[execution.id for execution in executions], user_id=ctx.user_id
        )
        return [
            CookExecutionListOut(
                **_cook_list_fields(execution, [_card_out(*row) for row in by_execution.get(execution.id, [])])
            )
            for execution in executions
        ], total
    fields = await _list_fields(session, ctx, executions)
    return [ExecutionListOut(**fields[execution.id]) for execution in executions], total


async def execution_out(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> ExecutionOut:
    await session.refresh(execution)  # server-side timestamps after a write
    fields = (await _list_fields(session, ctx, [execution]))[execution.id]
    groups = await repository.groups_progress(session, company_id=ctx.company_id, execution_id=execution.id)
    overlaps = await repository.overlaps(session, company_id=ctx.company_id, execution_id=execution.id)
    day = None
    if SALES_COMPARISON_ENABLED and access.is_admin(ctx):
        day = await sales_day.sales_day_out(session, ctx, execution)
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
            GroupProgressOut(
                id=group.id, name=group.group_name, position=group.position, total=total, counted=counted,
                excluded=excluded,
                responsible=RefOut(id=group.responsible_id, name=group.responsible_name) if group.responsible_id else None,
                submitted_at=group.submitted_at, submitted_by_name=group.submitted_by_name,
            )
            for group, total, counted, excluded in groups
        ],
        overlaps=[
            OverlapOut(execution=CodeRefOut(id=other_id, code=format_code(number)), item_count=count)
            for other_id, number, count in overlaps
        ],
        sales_day=day,
    )


async def get_or_404(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, *, for_update: bool = False
) -> StockCountExecution:
    execution = await repository.get_execution(
        session, company_id=ctx.company_id, execution_id=execution_id, for_update=for_update
    )
    if execution is None:
        raise errors.execution_not_found()
    if access.is_cook(ctx):
        await _require_visible_to_cook(session, ctx, execution)
    return execution


async def _require_visible_to_cook(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> None:
    """The cook reaches a count only while it is worked on and only with a card of his: anything else is
    "not found", so the count does not even show that it exists (Stock-Count 50 D1 and D2)."""
    cards = await repository.cards_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    if execution.status not in COOK_VISIBLE_STATUSES or not any(card.responsible_id == ctx.user_id for card in cards):
        raise errors.execution_not_found()


async def cook_execution_out(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> CookExecutionOut:
    """The cook's view of a count: only his cards, only their progress (decisions 190 and 192)."""
    await session.refresh(execution)
    rows = await repository.groups_progress(
        session, company_id=ctx.company_id, execution_id=execution.id, responsible_id=ctx.user_id
    )
    return CookExecutionOut(
        **_cook_list_fields(execution, [_card_out(*row) for row in rows]), instructions=execution.instructions
    )


async def execution_out_for(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution
) -> ExecutionOut | CookExecutionOut:
    """The schema of the caller's role (the cook never gets `ExecutionOut`)."""
    if access.is_cook(ctx):
        return await cook_execution_out(session, ctx, execution)
    return await execution_out(session, ctx, execution)


async def get_execution(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID
) -> ExecutionOut | CookExecutionOut:
    return await execution_out_for(session, ctx, await get_or_404(session, ctx, execution_id))
