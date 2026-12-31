"""The draft of the decisions of the review (Stock-Count 64): saved as the admin resolves the pendencies, so
a reload or another screen goes on from there. It never writes the stock: the validation receives its own body
and checks everything again."""

import logging
import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import ExecutionStatus, StockCountExecution, StockCountReviewDraft
from src.modules.stock_count.schemas.drafts import ReviewDraft, ReviewDraftOut, ReviewDraftRequest
from src.modules.stock_count.services.executions import get_or_404

logger = logging.getLogger(__name__)


async def _in_review(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, *, lock: bool = False
) -> StockCountExecution:
    execution = await get_or_404(session, ctx, execution_id, for_update=lock)
    if execution.status != ExecutionStatus.AWAITING_VALIDATION.value:
        raise errors.execution_status_invalid(execution.status)
    return execution


def _out(row: StockCountReviewDraft | None) -> ReviewDraftOut:
    if row is None:
        return ReviewDraftOut(version=0, draft=ReviewDraft(), updated_at=None, updated_by_name=None)
    return ReviewDraftOut(
        version=row.version, draft=ReviewDraft.model_validate(row.body), updated_at=row.updated_at,
        updated_by_name=row.updated_by_name,
    )  # fmt: skip


async def get_draft(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> ReviewDraftOut:
    execution = await _in_review(session, ctx, execution_id)
    return _out(await repository.get_review_draft(session, company_id=ctx.company_id, execution_id=execution.id))


async def save_draft(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: ReviewDraftRequest
) -> ReviewDraftOut:
    # The lock of the count: two first saves never cross, and neither does a validation or a cancel
    execution = await _in_review(session, ctx, execution_id, lock=True)
    row = await repository.get_review_draft(session, company_id=ctx.company_id, execution_id=execution.id)
    if body.version != (row.version if row else 0):
        raise errors.review_draft_version_conflict()
    if row is None:
        row = StockCountReviewDraft(company_id=ctx.company_id, execution_id=execution.id, version=0)
        session.add(row)
    row.version += 1
    row.body = body.draft.model_dump(mode="json")
    row.updated_by, row.updated_by_name = ctx.user_id, ctx.name
    await session.commit()
    await session.refresh(row)
    logger.info(
        "stock_count_review_draft_saved",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id)},
    )
    return _out(row)


async def drop_items(
    session: AsyncSession,
    ctx: SecurityContext,
    execution_id: uuid.UUID,
    count_item_ids: Collection[uuid.UUID],
    *,
    new_version: bool,
) -> None:
    """A recount or an exclusion starts the items again: their decisions leave the draft. With
    `new_version`, a screen that read it before cannot put them back. Never commits."""
    row = await repository.get_review_draft(session, company_id=ctx.company_id, execution_id=execution_id)
    if row is None:
        return
    items = {str(item_id) for item_id in count_item_ids}
    portions = {
        str(portion_id)
        for portion_id in await repository.portions_of_items(
            session, company_id=ctx.company_id, count_item_ids=count_item_ids
        )
    }
    row.body = {
        "surpluses": [s for s in row.body["surpluses"] if s["item_id"] not in items],
        "labels": [label for label in row.body["labels"] if label["portion_id"] not in portions],
        "pots": [pot for pot in row.body["pots"] if pot["portion_id"] not in portions],
        "recounts": [item_id for item_id in row.body["recounts"] if item_id not in items],
    }
    if new_version:
        row.version += 1
