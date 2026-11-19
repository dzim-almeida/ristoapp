"""Queries and writes of the sales module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.sales.database.model import SaleColumnProfile, SalePosting, SalePostingCounter


class Columns(Protocol):
    code: str | None
    name: str | None
    quantity: str | None
    price: str | None
    total: str | None


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID, year: int) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back confirmation gives the
    number back (decision 5)."""
    stmt = (
        insert(SalePostingCounter)
        .values(company_id=company_id, year=year, last_number=1)
        .on_conflict_do_update(
            index_elements=[SalePostingCounter.company_id, SalePostingCounter.year],
            set_={"last_number": SalePostingCounter.last_number + 1},
        )
        .returning(SalePostingCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()


# --- column profile (Sales 02) -----------------------------------------------------------------


async def get_column_profile(session: AsyncSession, *, company_id: uuid.UUID) -> SaleColumnProfile | None:
    return await session.scalar(select(SaleColumnProfile).where(SaleColumnProfile.company_id == company_id))


async def save_column_profile(
    session: AsyncSession, *, company_id: uuid.UUID, actor_id: uuid.UUID, mapping: Columns
) -> None:
    """One profile per company: insert or update (decision 19)."""
    columns = {
        "code_column": mapping.code,
        "name_column": mapping.name,
        "quantity_column": mapping.quantity,
        "price_column": mapping.price,
        "total_column": mapping.total,
    }
    stmt = (
        insert(SaleColumnProfile)
        .values(company_id=company_id, created_by=actor_id, **columns)
        .on_conflict_do_update(index_elements=[SaleColumnProfile.company_id], set_=columns | {"updated_at": func.now()})
    )
    await session.execute(stmt)


async def postings_by_hash(session: AsyncSession, *, company_id: uuid.UUID, file_hash: str) -> list[SalePosting]:
    """Postings of the same file, newest first (ix_sale_postings_company_hash; decision 23)."""
    stmt = (
        select(SalePosting)
        .where(SalePosting.company_id == company_id, SalePosting.file_hash == file_hash)
        .order_by(SalePosting.confirmed_at.desc(), SalePosting.id.desc())
    )
    return list(await session.scalars(stmt))
