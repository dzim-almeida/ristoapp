"""Queries and writes of the stock count module. Every function filters by company_id and none
of them commits: the transaction belongs to the use case."""

import uuid

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import CounterKind, StockCountCounter


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back transaction gives the
    number back (Stock-Count 01 §6.3)."""
    stmt = (
        insert(StockCountCounter)
        .values(company_id=company_id, kind=CounterKind.EXECUTION.value, last_number=1)
        .on_conflict_do_update(
            index_elements=[StockCountCounter.company_id, StockCountCounter.kind],
            set_={"last_number": StockCountCounter.last_number + 1},
        )
        .returning(StockCountCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()
