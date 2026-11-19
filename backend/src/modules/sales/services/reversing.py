"""The reversal of a whole sale posting (Sales 08 §6.4; decision 8; ADR-001).

Order: 404, password before any lock (Argon2 is slow, D1), the posting locked, its lines locked
before the items (the resolution's order, D9), the ledger reversed through the inventory contract
(skipped when nothing was written, D3), every line cancelled (D4), one commit.
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.public import SecurityContext, verify_user_password
from src.modules.inventory.public import SaleReversalConflictError, StockOrigin, StockReference, reverse_sale_posting
from src.modules.sales import errors
from src.modules.sales.constants import REVERSAL_REASON
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus
from src.modules.sales.schemas.history import PostingDetailOut, ReversalIn
from src.modules.sales.services import history

logger = logging.getLogger(__name__)


async def _check_password(session: AsyncSession, ctx: SecurityContext, posting_id: uuid.UUID, password: str) -> None:
    """The admin's own password. Empty or oversized answers as a wrong one, never reaching Argon2."""
    valid = 1 <= len(password) <= PASSWORD_MAX_LENGTH and await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=password
    )
    if not valid:
        logger.warning(
            "sales_reversal_password_rejected",
            extra={"company_id": str(ctx.company_id), "posting_id": str(posting_id), "actor_id": str(ctx.user_id)},
        )
        raise errors.invalid_password()


async def reverse_posting(
    session: AsyncSession, ctx: SecurityContext, posting_id: uuid.UUID, payload: ReversalIn
) -> PostingDetailOut:
    if await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id) is None:
        raise errors.posting_not_found()  # before the password: another company's posting is a 404
    await _check_password(session, ctx, posting_id, payload.password)
    posting = await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id, for_update=True)
    assert posting is not None
    if posting.status == PostingStatus.REVERSED:
        raise errors.posting_already_reversed()
    lines = await repository.lock_lines(session, company_id=ctx.company_id, posting_id=posting.id)
    reversed_lines = 0
    if any(line.posted > 0 or line.resolved_quantity > 0 for line in lines):
        try:
            result = await reverse_sale_posting(
                session,
                ctx,
                StockReference(origin=StockOrigin.SALES, id=posting.id, code=posting.code),
                reason=REVERSAL_REASON.format(code=posting.code, reason=payload.reason),
            )
        except SaleReversalConflictError:
            raise errors.posting_already_reversed() from None
        reversed_lines = result.reversed_lines
    now = datetime.now(UTC)
    posting.status = PostingStatus.REVERSED
    posting.reversed_at = now
    posting.reversed_by = ctx.user_id
    posting.reversed_by_name = ctx.name
    posting.reversal_reason = payload.reason
    await repository.cancel_lines(session, company_id=ctx.company_id, posting_id=posting.id, at=now)
    await session.flush()
    await session.commit()  # the transparent password rehash (Auth 16) goes in this commit too
    # No values, nor the justification
    logger.info(
        "sales_posting_reversed",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "posting_id": str(posting.id),
            "lines": reversed_lines,
        },
    )
    return await history.detail_out(session, ctx, posting)
