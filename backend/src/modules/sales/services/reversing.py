"""The cancellation of a whole sale posting (Sales 08 §6.4; Sales 20; write-off decision 59).

It only takes the posting out of the readings: nothing was written to the stock, so there is no
password and nothing to undo there. The route and the status keep the name "reversal" (Sales 20 D6).
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus
from src.modules.sales.schemas.history import PostingDetailOut, ReversalIn
from src.modules.sales.services import history

logger = logging.getLogger(__name__)


async def reverse_posting(
    session: AsyncSession, ctx: SecurityContext, posting_id: uuid.UUID, payload: ReversalIn
) -> PostingDetailOut:
    posting = await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id, for_update=True)
    if posting is None:
        raise errors.posting_not_found()  # also a posting of another company
    if posting.status == PostingStatus.REVERSED:
        raise errors.posting_already_reversed()
    posting.status = PostingStatus.REVERSED
    posting.reversed_at = datetime.now(UTC)
    posting.reversed_by = ctx.user_id
    posting.reversed_by_name = ctx.name
    posting.reversal_reason = payload.reason
    await session.flush()
    await session.commit()
    # Never the justification: typed texts stay out of the log
    logger.info(
        "sales_posting_reversed",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "posting_id": str(posting.id)},
    )
    return await history.detail_out(session, ctx, posting)
