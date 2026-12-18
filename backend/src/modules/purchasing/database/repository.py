"""Queries and writes of the purchasing module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.purchasing.database.model import PurchaseCounter


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back creation gives the number back."""
    stmt = (
        insert(PurchaseCounter)
        .values(company_id=company_id, last_number=1)
        .on_conflict_do_update(
            index_elements=[PurchaseCounter.company_id],
            set_={"last_number": PurchaseCounter.last_number + 1},
        )
        .returning(PurchaseCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()
