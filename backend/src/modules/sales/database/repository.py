"""Queries and writes of the sales module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid
from datetime import date
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.sales.database.model import (
    SaleColumnProfile,
    SalePosting,
    SalePostingCounter,
    SalePostingLine,
    SalePostingProduct,
    SaleProductLink,
    SaleShortfallResolution,
)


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


# --- product links (Sales 03) ------------------------------------------------------------------


async def links_by_keys(session: AsyncSession, *, company_id: uuid.UUID, keys: list[str]) -> dict[str, SaleProductLink]:
    if not keys:
        return {}
    stmt = select(SaleProductLink).where(SaleProductLink.company_id == company_id, SaleProductLink.product_key.in_(keys))
    return {link.product_key: link for link in await session.scalars(stmt)}


async def get_link(session: AsyncSession, *, company_id: uuid.UUID, link_id: uuid.UUID) -> SaleProductLink | None:
    stmt = select(SaleProductLink).where(SaleProductLink.company_id == company_id, SaleProductLink.id == link_id)
    return await session.scalar(stmt)


async def upsert_link(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    actor_id: uuid.UUID,
    key: str,
    code: str,
    name: str,
    kind: str,
    recipe_id: uuid.UUID | None,
    item_id: uuid.UUID | None,
) -> SaleProductLink:
    """One link per code of the company (decision 25): the last code and name seen win. The
    conflict clause makes two concurrent saves of the same code end with one row."""
    values = {"product_code": code, "product_name": name, "target_kind": kind, "recipe_id": recipe_id, "item_id": item_id}
    stmt = (
        insert(SaleProductLink)
        .values(company_id=company_id, created_by=actor_id, product_key=key, **values)
        .on_conflict_do_update(constraint="uq_sale_product_links_company_key", set_=values | {"updated_at": func.now()})
        .returning(SaleProductLink.id)
    )
    link_id = (await session.execute(stmt)).scalar_one()
    link = await session.scalar(
        select(SaleProductLink).where(SaleProductLink.id == link_id).execution_options(populate_existing=True)
    )
    assert link is not None
    return link


async def delete_link(session: AsyncSession, link: SaleProductLink) -> None:
    await session.delete(link)
    await session.flush()


# --- period (Sales 04) -------------------------------------------------------------------------


async def overlapping_postings(
    session: AsyncSession, *, company_id: uuid.UUID, period_start: date, period_end: date, limit: int
) -> list[SalePosting]:
    """Confirmed postings whose period crosses [period_start, period_end], newest first (decision 24)."""
    stmt = (
        select(SalePosting)
        .where(
            SalePosting.company_id == company_id,
            SalePosting.status == "confirmed",
            SalePosting.period_start <= period_end,
            SalePosting.period_end >= period_start,
        )
        .order_by(SalePosting.confirmed_at.desc(), SalePosting.id.desc())
        .limit(limit)
    )
    return list(await session.scalars(stmt))


# --- postings (Sales 06) -----------------------------------------------------------------------


async def add_posting(session: AsyncSession, posting: SalePosting) -> None:
    session.add(posting)
    await session.flush()


async def add_products(session: AsyncSession, rows: list[SalePostingProduct]) -> None:
    session.add_all(rows)
    await session.flush()


async def add_lines(session: AsyncSession, rows: list[SalePostingLine]) -> None:
    session.add_all(rows)
    await session.flush()


async def products_of(session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID) -> list[SalePostingProduct]:
    stmt = (
        select(SalePostingProduct)
        .where(SalePostingProduct.company_id == company_id, SalePostingProduct.posting_id == posting_id)
        .order_by(SalePostingProduct.position)
    )
    return list(await session.scalars(stmt))


async def lines_of(session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID) -> list[SalePostingLine]:
    stmt = (
        select(SalePostingLine)
        .where(SalePostingLine.company_id == company_id, SalePostingLine.posting_id == posting_id)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


# --- shortfalls (Sales 07) ---------------------------------------------------------------------


def _pending(company_id: uuid.UUID):
    """Lines still short in confirmed postings, oldest posting first (decision 17; D2)."""
    return (
        select(SalePostingLine, SalePosting)
        .join(SalePosting, SalePosting.id == SalePostingLine.posting_id)
        .where(
            SalePostingLine.company_id == company_id,
            SalePosting.company_id == company_id,
            SalePosting.status == "confirmed",
            SalePostingLine.cancelled_at.is_(None),
            SalePostingLine.shortfall - SalePostingLine.resolved_quantity > 0,
        )
        .order_by(SalePosting.confirmed_at, SalePosting.id)
    )


async def pending_lines(session: AsyncSession, *, company_id: uuid.UUID) -> list[tuple[SalePostingLine, SalePosting]]:
    return [(line, posting) for line, posting in (await session.execute(_pending(company_id))).tuples().all()]


async def lock_pending_lines(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[tuple[SalePostingLine, SalePosting]]:
    """The item's pending lines, locked: two resolutions of the same item take turns here."""
    stmt = (
        _pending(company_id)
        .where(SalePostingLine.item_id == item_id)
        .with_for_update(of=SalePostingLine)
        .execution_options(populate_existing=True)  # a line read before the lock is refreshed
    )
    return [(line, posting) for line, posting in (await session.execute(stmt)).tuples().all()]


async def add_resolution(session: AsyncSession, resolution: SaleShortfallResolution) -> None:
    session.add(resolution)
    await session.flush()
