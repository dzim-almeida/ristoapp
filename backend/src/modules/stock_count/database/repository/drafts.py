"""Queries of the draft of the review (Stock-Count 64)."""

import uuid
from collections.abc import Collection

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import StockCountLabel, StockCountReviewDraft, StockCountRound


async def get_review_draft(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> StockCountReviewDraft | None:
    stmt = select(StockCountReviewDraft).where(
        StockCountReviewDraft.company_id == company_id, StockCountReviewDraft.execution_id == execution_id
    )
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def delete_review_draft(session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID) -> None:
    await session.execute(
        delete(StockCountReviewDraft).where(
            StockCountReviewDraft.company_id == company_id, StockCountReviewDraft.execution_id == execution_id
        )
    )


async def portions_of_items(
    session: AsyncSession, *, company_id: uuid.UUID, count_item_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """The portions of the labels of every round of the items."""
    stmt = (
        select(StockCountLabel.portion_id)
        .join(StockCountRound, StockCountRound.id == StockCountLabel.round_id)
        .where(StockCountLabel.company_id == company_id, StockCountRound.count_item_id.in_(count_item_ids))
    )
    return set(await session.scalars(stmt))
