"""The revenue of part of the products confirmed after the posting (Sales 31 §4.2 and §6.4; decision
237). Apart from missing_values.py, which the plan imports, so the detail can be built here."""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus
from src.modules.sales.schemas.history import PostingDetailOut
from src.modules.sales.services import history

logger = logging.getLogger(__name__)


async def confirm_value(session: AsyncSession, ctx: SecurityContext, posting_id: uuid.UUID) -> PostingDetailOut:
    """Nothing to confirm (also already confirmed) answers the detail as it is (D4). The links are not
    marked: the posting does not keep which values were unreadable."""
    posting = await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id, for_update=True)
    if posting is None:
        raise errors.posting_not_found()  # also a posting of another company
    if posting.status == PostingStatus.REVERSED:
        raise errors.posting_already_reversed()
    pending = posting.value_pending
    if pending:
        posting.value_confirmed_at = datetime.now(UTC)
        posting.value_confirmed_by = ctx.user_id
        posting.value_confirmed_by_name = ctx.name
        await session.flush()
    await session.commit()  # also releases the lock
    if pending:
        logger.info(
            "sales_value_confirmed",
            extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "posting_id": str(posting.id)},
        )
    return await history.detail_out(session, ctx, posting)
