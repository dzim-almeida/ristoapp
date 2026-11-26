"""Validate a count and open its correction (Stock-Count 06 §6.4 and §6.5).

Validating completes the count, which becomes immutable (decision 7), and never touches the
stock: the balance changes only through the manual adjustment of Movements (decision 1).
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EXECUTION_CORRECTION_INDEX,
    EventType,
    ExecutionStatus,
    ItemStatus,
)
from src.modules.stock_count.schemas.executions import CreateExecutionRequest, ExecutionOut
from src.modules.stock_count.schemas.results import CorrectionRequest, ValidateRequest
from src.modules.stock_count.services import movement_check
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions import create_ad_hoc, execution_out, get_or_404

logger = logging.getLogger(__name__)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def validate(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: ValidateRequest) -> ExecutionOut:
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.COMPLETED.value:
        return await execution_out(session, ctx, execution)  # a lost answer (T15)
    if execution.status != ExecutionStatus.AWAITING_VALIDATION.value:
        raise errors.execution_status_invalid(execution.status)
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    countable = [item for item in items if item.status != ItemStatus.EXCLUDED.value]
    if not countable:
        raise errors.all_items_excluded()
    pending = [item.item_name for item in countable if item.status == ItemStatus.PENDING.value]
    if pending:
        raise errors.items_pending(pending)
    by_id = {item.id: item for item in countable}
    causes = {}
    for cause in body.causes:
        if cause.item_id not in by_id:
            raise errors.cause_item_invalid()
        causes[cause.item_id] = cause.cause.value
    rounds = await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=list(by_id), for_update=True)
    # The marker is evaluated again against the stock of now (decision 6)
    checks = await movement_check.check(session, ctx, [(round_, by_id[item_id].item_id) for item_id, round_ in rounds.items()])
    accepted = set(body.accepted_moved_item_ids)
    moved = [item_id for item_id, round_ in rounds.items() if checks[round_.id].moved]
    refused = [by_id[item_id].item_name for item_id in moved if item_id not in accepted]
    if refused:
        raise errors.moved_items_not_acknowledged(refused)  # nothing written (D3)
    for item_id, round_ in rounds.items():
        round_.ledger_marker_end, round_.moved_during_count = checks[round_.id].marker_now, checks[round_.id].moved
        if item_id in causes:
            by_id[item_id].cause = causes[item_id]
    execution.status = ExecutionStatus.COMPLETED.value
    execution.validated_at, execution.validated_by, execution.validated_by_name = datetime.now(UTC), ctx.user_id, ctx.name
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.VALIDATED,
        details={"accepted_moved": len(moved), "items": len(countable)},
    )  # fmt: skip
    await session.commit()
    _log("stock_count_execution_validated", ctx, execution_id=str(execution.id))
    return await execution_out(session, ctx, execution)


async def create_correction(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: CorrectionRequest
) -> ExecutionOut:
    """A new ad hoc count linked to the original (decision 31), with its items preselected. The
    original never changes; it shows `corrected_by`."""
    original = await get_or_404(session, ctx, execution_id, for_update=True)  # one correction at a time
    if original.status != ExecutionStatus.COMPLETED.value:
        raise errors.correction_not_allowed()
    active = await repository.get_correction_of(session, company_id=ctx.company_id, execution_id=original.id)
    if active is not None:
        raise errors.already_corrected(format_code(active.code_number))
    items = [
        item
        for item in await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=original.id)
        if item.status != ItemStatus.EXCLUDED.value
    ]
    by_id = {item.id: item for item in items}
    if body.item_ids is not None:
        if any(item_id not in by_id for item_id in body.item_ids):
            raise errors.selection_invalid("item_ids")
        items = [by_id[item_id] for item_id in dict.fromkeys(body.item_ids)]
    request = CreateExecutionRequest(
        scope="items",
        item_ids=[item.item_id for item in items],
        responsible_id=body.responsible_id,
        modality=body.modality,
        instructions=body.instructions,
        start=body.start,
    )
    try:
        return await create_ad_hoc(session, ctx, request, corrects=original)
    except IntegrityError as exc:
        if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) == EXECUTION_CORRECTION_INDEX:
            active = await repository.get_correction_of(session, company_id=ctx.company_id, execution_id=original.id)
            raise errors.already_corrected(format_code(active.code_number)) from None
        raise
