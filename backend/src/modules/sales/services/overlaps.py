"""Postings with days in common that the admin declares to be different sales (Sales 27 §6.3; decisions
216 and 217). Declaring never blocks a posting; a pair not declared stays pending.

No row lock: the foreign keys hold both postings. If one is cancelled at the same time, a declaration of a
pair that no longer counts is left, without effect.
"""

import logging
import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus, SalePosting
from src.modules.sales.schemas.history import OverlapConfirmationRequest, PostingDetailOut

logger = logging.getLogger(__name__)


async def confirm_pairs(
    session: AsyncSession, ctx: SecurityContext, posting: SalePosting, posting_ids: Collection[uuid.UUID]
) -> int:
    """Checks every id and records the pairs with `posting`. Never commits. Returns how many pairs count."""
    ids = set(posting_ids)
    if not ids:
        return 0
    if posting.id in ids:
        raise errors.overlap_invalid()
    others = await repository.postings_by_ids(session, company_id=ctx.company_id, posting_ids=list(ids))
    if len(others) < len(ids):
        raise errors.posting_not_found()  # unknown or of another company
    # A cancelled posting ended the pair by itself (D3)
    others = [other for other in others if other.status == PostingStatus.CONFIRMED]
    if any(o.period_start > posting.period_end or o.period_end < posting.period_start for o in others):
        raise errors.overlap_invalid()
    await repository.confirm_overlaps(
        session,
        company_id=ctx.company_id,
        actor_id=ctx.user_id,
        actor_name=ctx.name,
        pairs=[(min(posting.id, other.id), max(posting.id, other.id)) for other in others],
    )
    return len(others)


async def confirm_overlap(
    session: AsyncSession, ctx: SecurityContext, posting_id: uuid.UUID, payload: OverlapConfirmationRequest
) -> PostingDetailOut:
    """The declaration made after the posting, from its detail."""
    from src.modules.sales.services import history  # history reads through confirming, which imports this module

    posting = await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id)
    if posting is None:
        raise errors.posting_not_found()
    if posting.status == PostingStatus.REVERSED:
        raise errors.posting_already_reversed()
    pairs = await confirm_pairs(session, ctx, posting, payload.posting_ids)
    await session.commit()
    logger.info(
        "sales_overlap_confirmed",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "posting_id": str(posting.id),
            "pairs": pairs,
        },
    )
    return await history.detail_out(session, ctx, posting)
