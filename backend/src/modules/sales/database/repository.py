"""Queries and writes of the sales module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid
from datetime import date, datetime
from typing import Protocol

from sqlalchemy import Integer, String, case, cast, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.sales.database.model import (
    SaleColumnProfile,
    SalePosting,
    SalePostingCounter,
    SalePostingLine,
    SalePostingProduct,
    SaleProductLink,
    SaleSettings,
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
    """Refreshed: the upsert is plain SQL and never updates a row already in the session."""
    stmt = select(SaleColumnProfile).where(SaleColumnProfile.company_id == company_id).execution_options(populate_existing=True)
    return await session.scalar(stmt)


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


# --- history and reversal (Sales 08) -------------------------------------------------------------

def escape_like(value: str) -> str:
    """Make % and _ literal in a LIKE pattern (escape character: backslash), as the other modules."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


_ACCENTED = "áàâãäéèêëíìîïóòôõöúùûüç"
_PLAIN = "aaaaaeeeeiiiiooooouuuuc"


def _code_text():
    """"VD-2026-004", as format_code, for the search."""
    return func.concat(
        "VD-", cast(SalePosting.code_year, String), "-", func.lpad(cast(SalePosting.code_number, String), 3, "0")
    )


def _postings_filter(stmt, *, company_id: uuid.UUID, status, source, search: str | None, confirmed_from, confirmed_to):
    stmt = stmt.where(SalePosting.company_id == company_id)
    if status is not None:
        stmt = stmt.where(SalePosting.status == status)
    if source is not None:
        stmt = stmt.where(SalePosting.source == source)
    if confirmed_from is not None:
        stmt = stmt.where(SalePosting.confirmed_at >= confirmed_from)
    if confirmed_to is not None:
        stmt = stmt.where(SalePosting.confirmed_at < confirmed_to)
    if search:
        # The term arrives normalized (no accent, lowercase); the file name is folded the same way
        pattern = f"%{escape_like(search)}%"
        file_name = func.translate(func.lower(func.coalesce(SalePosting.file_name, "")), _ACCENTED, _PLAIN)
        stmt = stmt.where(func.lower(_code_text()).like(pattern, escape="\\") | file_name.like(pattern, escape="\\"))
    return stmt


async def list_postings(
    session: AsyncSession, *, company_id: uuid.UUID, status, source, search, confirmed_from, confirmed_to, offset: int, limit: int
) -> tuple[list[SalePosting], int]:
    filters = {"status": status, "source": source, "search": search, "confirmed_from": confirmed_from, "confirmed_to": confirmed_to}
    total = await session.scalar(_postings_filter(select(func.count()).select_from(SalePosting), company_id=company_id, **filters))
    stmt = (
        _postings_filter(select(SalePosting), company_id=company_id, **filters)
        .order_by(SalePosting.confirmed_at.desc(), SalePosting.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(await session.scalars(stmt)), total or 0


async def posting_aggregates(
    session: AsyncSession, *, company_id: uuid.UUID, posting_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, int, int]]:
    """(products, lines, lines still short) per posting, in two queries for the whole page."""
    if not posting_ids:
        return {}
    products = dict(
        (
            await session.execute(
                select(SalePostingProduct.posting_id, func.count())
                .where(SalePostingProduct.company_id == company_id, SalePostingProduct.posting_id.in_(posting_ids))
                .group_by(SalePostingProduct.posting_id)
            )
        ).tuples().all()
    )
    short = case(
        (
            (SalePostingLine.cancelled_at.is_(None)) & (SalePostingLine.shortfall - SalePostingLine.resolved_quantity > 0),
            1,
        ),
        else_=0,
    )
    lines = {
        posting_id: (count, shortfalls or 0)
        for posting_id, count, shortfalls in (
            await session.execute(
                select(SalePostingLine.posting_id, func.count(), func.sum(cast(short, Integer)))
                .where(SalePostingLine.company_id == company_id, SalePostingLine.posting_id.in_(posting_ids))
                .group_by(SalePostingLine.posting_id)
            )
        ).tuples().all()
    }
    return {
        posting_id: (products.get(posting_id, 0), *lines.get(posting_id, (0, 0)))
        for posting_id in posting_ids
    }


async def last_confirmed(session: AsyncSession, *, company_id: uuid.UUID) -> SalePosting | None:
    stmt = (
        select(SalePosting)
        .where(SalePosting.company_id == company_id, SalePosting.status == "confirmed")
        .order_by(SalePosting.confirmed_at.desc(), SalePosting.id.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


async def confirmed_count_since(session: AsyncSession, *, company_id: uuid.UUID, since: datetime) -> int:
    stmt = select(func.count()).where(
        SalePosting.company_id == company_id, SalePosting.status == "confirmed", SalePosting.confirmed_at >= since
    )
    return await session.scalar(stmt) or 0


async def consumption_of_confirmed(
    session: AsyncSession, *, company_id: uuid.UUID, confirmed_from: datetime | None, confirmed_to: datetime | None
):
    """What the confirmed postings of the range wrote off: at the confirmation and by the resolutions."""
    filters = {"status": "confirmed", "source": None, "search": None, "confirmed_from": confirmed_from, "confirmed_to": confirmed_to}
    posted = await session.scalar(
        _postings_filter(select(func.coalesce(func.sum(SalePosting.consumption_value), 0)), company_id=company_id, **filters)
    )
    resolved = await session.scalar(
        _postings_filter(
            select(func.coalesce(func.sum(SaleShortfallResolution.total_value), 0))
            .select_from(SaleShortfallResolution)
            .join(SalePostingLine, SalePostingLine.id == SaleShortfallResolution.posting_line_id)
            .join(SalePosting, SalePosting.id == SalePostingLine.posting_id),
            company_id=company_id,
            **filters,
        )
    )
    return posted + resolved


async def get_posting(
    session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID, for_update: bool = False
) -> SalePosting | None:
    stmt = select(SalePosting).where(SalePosting.company_id == company_id, SalePosting.id == posting_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def lock_lines(session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID) -> list[SalePostingLine]:
    """Every line of the posting, by item: locked before the items, as the resolution (Sales 08 D9)."""
    stmt = (
        select(SalePostingLine)
        .where(SalePostingLine.company_id == company_id, SalePostingLine.posting_id == posting_id)
        .order_by(SalePostingLine.item_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


async def cancel_lines(session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID, at: datetime) -> None:
    await session.execute(
        update(SalePostingLine)
        .where(SalePostingLine.company_id == company_id, SalePostingLine.posting_id == posting_id)
        .values(cancelled_at=at)
        .execution_options(synchronize_session="fetch")
    )


async def resolutions_of(
    session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID
) -> list[tuple[SaleShortfallResolution, SalePostingLine]]:
    stmt = (
        select(SaleShortfallResolution, SalePostingLine)
        .join(SalePostingLine, SalePostingLine.id == SaleShortfallResolution.posting_line_id)
        .where(SaleShortfallResolution.company_id == company_id, SalePostingLine.posting_id == posting_id)
        .order_by(SaleShortfallResolution.created_at, SaleShortfallResolution.id)
    )
    return [(resolution, line) for resolution, line in (await session.execute(stmt)).tuples().all()]


# --- status and settings (Sales 09) -------------------------------------------------------------


async def posting_status_figures(session: AsyncSession, *, company_id: uuid.UUID) -> tuple[date | None, datetime | None]:
    """The latest period end and confirmation among the confirmed postings (reversed ones are out)."""
    stmt = select(func.max(SalePosting.period_end), func.max(SalePosting.confirmed_at)).where(
        SalePosting.company_id == company_id, SalePosting.status == "confirmed"
    )
    posted_until, last_confirmed_at = (await session.execute(stmt)).one()
    return posted_until, last_confirmed_at


async def get_settings(session: AsyncSession, *, company_id: uuid.UUID) -> SaleSettings | None:
    """Refreshed: the upsert is plain SQL and never updates a row already in the session."""
    stmt = select(SaleSettings).where(SaleSettings.company_id == company_id).execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def upsert_settings(session: AsyncSession, *, company_id: uuid.UUID, actor_id: uuid.UUID, rhythm: str) -> None:
    values = {"rhythm": rhythm, "updated_by": actor_id}
    stmt = (
        insert(SaleSettings)
        .values(company_id=company_id, **values)
        .on_conflict_do_update(constraint="uq_sales_settings_company", set_=values | {"updated_at": func.now()})
    )
    await session.execute(stmt)
