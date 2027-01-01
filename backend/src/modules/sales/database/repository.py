"""Queries and writes of the sales module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid
from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from typing import NamedTuple, Protocol

from sqlalchemy import String, and_, cast, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.sales.database.model import (
    OVERLAP_UNIQUE_PAIR_CONSTRAINT,
    SaleClosedDay,
    SaleColumnProfile,
    SaleOverlapConfirmation,
    SalePosting,
    SalePostingCounter,
    SalePostingLine,
    SalePostingProduct,
    SaleProductLink,
    SaleSettings,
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
    session: AsyncSession, *, company_id: uuid.UUID, actor_id: uuid.UUID, mapping: Columns, value_confirmed: bool
) -> None:
    """One profile per company: insert or update (decision 19)."""
    columns = {
        "code_column": mapping.code,
        "name_column": mapping.name,
        "quantity_column": mapping.quantity,
        "price_column": mapping.price,
        "total_column": mapping.total,
        "value_confirmed": value_confirmed,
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


async def links_of_item(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> list[SaleProductLink]:
    """The products of the register sold as this item, by name (Sales 22)."""
    stmt = (
        select(SaleProductLink)
        .where(SaleProductLink.company_id == company_id, SaleProductLink.item_id == item_id)
        .order_by(SaleProductLink.product_name, SaleProductLink.id)
    )
    return list(await session.scalars(stmt))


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


async def mark_sold_without_value(session: AsyncSession, *, company_id: uuid.UUID, keys: Sequence[str]) -> None:
    """Only the mark: the destination of the link is not touched (Sales 31 §6.2)."""
    if not keys:
        return
    await session.execute(
        update(SaleProductLink)
        .where(SaleProductLink.company_id == company_id, SaleProductLink.product_key.in_(keys))
        .values(sold_without_value=True, updated_at=func.now())
    )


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


def _fold(column):
    """Lowercase and without accent, as the search term arrives."""
    return func.translate(func.lower(func.coalesce(column, "")), _ACCENTED, _PLAIN)


def _sales_range(sales_from: date | None, sales_to: date | None) -> list:
    """A posting with some day in [sales_from, sales_to] (decision 261)."""
    conditions = []
    if sales_from is not None:
        conditions.append(SalePosting.period_end >= sales_from)
    if sales_to is not None:
        conditions.append(SalePosting.period_start <= sales_to)
    return conditions


def _postings_filter(
    stmt, *, company_id: uuid.UUID, status, source, search: str | None, confirmed_from, confirmed_to,
    sales_from: date | None = None, sales_to: date | None = None,
):  # fmt: skip
    stmt = stmt.where(SalePosting.company_id == company_id, *_sales_range(sales_from, sales_to))
    if status is not None:
        stmt = stmt.where(SalePosting.status == status)
    if source is not None:
        stmt = stmt.where(SalePosting.source == source)
    if confirmed_from is not None:
        stmt = stmt.where(SalePosting.confirmed_at >= confirmed_from)
    if confirmed_to is not None:
        stmt = stmt.where(SalePosting.confirmed_at < confirmed_to)
    if search:
        # The term arrives normalized (no accent, lowercase); what it is compared with is folded the same way
        pattern = f"%{escape_like(search)}%"
        sold = (
            select(SalePostingProduct.id)
            .where(
                SalePostingProduct.company_id == company_id,
                SalePostingProduct.posting_id == SalePosting.id,
                _fold(SalePostingProduct.product_name).like(pattern, escape="\\")
                | _fold(SalePostingProduct.product_code).like(pattern, escape="\\"),
            )
            .exists()
        )
        stmt = stmt.where(
            or_(
                func.lower(_code_text()).like(pattern, escape="\\"),
                _fold(SalePosting.file_name).like(pattern, escape="\\"),
                _fold(SalePosting.created_by_name).like(pattern, escape="\\"),
                sold,
            )
        )
    return stmt


async def list_postings(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    status,
    source,
    search,
    confirmed_from,
    confirmed_to,
    sales_from: date | None,
    sales_to: date | None,
    offset: int,
    limit: int,
) -> tuple[list[SalePosting], int]:
    """By the period, newest first: a week posted late sits where its days are (Sales 39 D3)."""
    filters = {
        "status": status, "source": source, "search": search, "confirmed_from": confirmed_from, "confirmed_to": confirmed_to,
        "sales_from": sales_from, "sales_to": sales_to,
    }  # fmt: skip
    total = await session.scalar(_postings_filter(select(func.count()).select_from(SalePosting), company_id=company_id, **filters))
    stmt = (
        _postings_filter(select(SalePosting), company_id=company_id, **filters)
        .order_by(
            SalePosting.period_end.desc(),
            SalePosting.period_start.desc(),
            SalePosting.confirmed_at.desc(),
            SalePosting.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return list(await session.scalars(stmt)), total or 0


async def posting_aggregates(
    session: AsyncSession, *, company_id: uuid.UUID, posting_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, int]]:
    """(products, lines) per posting, in two queries for the whole page."""
    if not posting_ids:
        return {}
    counts = []
    for model in (SalePostingProduct, SalePostingLine):
        stmt = (
            select(model.posting_id, func.count())
            .where(model.company_id == company_id, model.posting_id.in_(posting_ids))
            .group_by(model.posting_id)
        )
        counts.append(dict((await session.execute(stmt)).tuples().all()))
    products, lines = counts
    return {posting_id: (products.get(posting_id, 0), lines.get(posting_id, 0)) for posting_id in posting_ids}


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


class PostingsFigures(NamedTuple):
    postings: int
    total_revenue: Decimal | None
    covered_revenue: Decimal | None
    without_value: int
    value_pending: int
    consumption_value: Decimal


async def postings_figures(
    session: AsyncSession, *, company_id: uuid.UUID, sales_from: date | None, sales_to: date | None
) -> PostingsFigures:
    """The cards of the confirmed postings of a range of sales days, in one query."""
    stmt = select(
        func.count(),
        func.sum(SalePosting.total_revenue),
        func.sum(SalePosting.covered_revenue),
        func.count().filter(SalePosting.total_revenue.is_(None)),
        # SalePosting.value_pending, in SQL
        func.count().filter(SalePosting.missing_value_products > 0, SalePosting.value_confirmed_at.is_(None)),
        func.coalesce(func.sum(SalePosting.consumption_value), 0),
    ).where(SalePosting.company_id == company_id, SalePosting.status == "confirmed", *_sales_range(sales_from, sales_to))
    return PostingsFigures(*(await session.execute(stmt)).one())


async def consumption_of_confirmed(
    session: AsyncSession, *, company_id: uuid.UUID, confirmed_from: datetime | None, confirmed_to: datetime | None
):
    """What the confirmed postings of the range expected, at the average cost of each confirmation."""
    filters = {"status": "confirmed", "source": None, "search": None, "confirmed_from": confirmed_from, "confirmed_to": confirmed_to}
    return await session.scalar(
        _postings_filter(select(func.coalesce(func.sum(SalePosting.consumption_value), 0)), company_id=company_id, **filters)
    )


async def get_posting(
    session: AsyncSession, *, company_id: uuid.UUID, posting_id: uuid.UUID, for_update: bool = False
) -> SalePosting | None:
    stmt = select(SalePosting).where(SalePosting.company_id == company_id, SalePosting.id == posting_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


# --- expected consumption for the stock count (Sales 20) -----------------------------------------


async def postings_in_window(
    session: AsyncSession, *, company_id: uuid.UUID, start: date, end: date
) -> list[SalePosting]:
    """Confirmed postings whose period touches [start, end], by period and id."""
    stmt = (
        select(SalePosting)
        .where(
            SalePosting.company_id == company_id,
            SalePosting.status == "confirmed",
            SalePosting.period_start <= end,
            SalePosting.period_end >= start,
        )
        .order_by(SalePosting.period_start, SalePosting.id)
    )
    return list(await session.scalars(stmt))


async def lines_of_postings(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    posting_ids: list[uuid.UUID],
    item_ids: list[uuid.UUID] | None = None,
) -> list[tuple[uuid.UUID, uuid.UUID, Decimal, Decimal]]:
    """(posting, item, expected quantity, value) of the postings; item_ids None = every item."""
    if not posting_ids:
        return []
    stmt = select(
        SalePostingLine.posting_id, SalePostingLine.item_id, SalePostingLine.requested, SalePostingLine.total_value
    ).where(SalePostingLine.company_id == company_id, SalePostingLine.posting_id.in_(posting_ids))
    if item_ids is not None:
        stmt = stmt.where(SalePostingLine.item_id.in_(item_ids))
    return list((await session.execute(stmt)).tuples().all())


async def products_of_postings(
    session: AsyncSession, *, company_id: uuid.UUID, posting_ids: list[uuid.UUID]
) -> list[SalePostingProduct]:
    """The products of the postings, with what each one recorded (Sales 44)."""
    if not posting_ids:
        return []
    stmt = select(SalePostingProduct).where(
        SalePostingProduct.company_id == company_id, SalePostingProduct.posting_id.in_(posting_ids)
    )
    return list(await session.scalars(stmt))


# --- status and settings (Sales 09) -------------------------------------------------------------


async def first_period_start(session: AsyncSession, *, company_id: uuid.UUID) -> date | None:
    """The first day ever posted, among the confirmed postings (Sales 40)."""
    stmt = select(func.min(SalePosting.period_start)).where(
        SalePosting.company_id == company_id, SalePosting.status == "confirmed"
    )
    return await session.scalar(stmt)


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


# --- postings with days in common (Sales 27) ------------------------------------------------------


def _overlapping_filter(company_id: uuid.UUID, period_start: date, period_end: date) -> tuple:
    return (
        SalePosting.company_id == company_id,
        SalePosting.status == "confirmed",
        SalePosting.period_start <= period_end,
        SalePosting.period_end >= period_start,
    )


async def count_overlapping(session: AsyncSession, *, company_id: uuid.UUID, period_start: date, period_end: date) -> int:
    stmt = select(func.count()).select_from(SalePosting).where(*_overlapping_filter(company_id, period_start, period_end))
    return await session.scalar(stmt) or 0


async def pending_overlaps(
    session: AsyncSession, *, company_id: uuid.UUID, posting: SalePosting, limit: int
) -> tuple[list[SalePosting], int]:
    """Confirmed postings with a day in common with `posting` and no confirmation of the pair, newest first,
    and how many they are."""
    pair = SaleOverlapConfirmation
    declared = (
        select(pair.id)
        .where(
            pair.company_id == company_id,
            or_(
                and_(pair.posting_a_id == posting.id, pair.posting_b_id == SalePosting.id),
                and_(pair.posting_b_id == posting.id, pair.posting_a_id == SalePosting.id),
            ),
        )
        .exists()
    )
    where = (
        *_overlapping_filter(company_id, posting.period_start, posting.period_end),
        SalePosting.id != posting.id,
        ~declared,
    )
    total = await session.scalar(select(func.count()).select_from(SalePosting).where(*where)) or 0
    stmt = select(SalePosting).where(*where).order_by(SalePosting.confirmed_at.desc(), SalePosting.id.desc()).limit(limit)
    return list(await session.scalars(stmt)), total


async def postings_by_ids(session: AsyncSession, *, company_id: uuid.UUID, posting_ids: list[uuid.UUID]) -> list[SalePosting]:
    stmt = (
        select(SalePosting)
        .where(SalePosting.company_id == company_id, SalePosting.id.in_(posting_ids))
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


async def confirm_overlaps(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    actor_id: uuid.UUID,
    actor_name: str,
    pairs: list[tuple[uuid.UUID, uuid.UUID]],
) -> None:
    """One row per pair, already ordered; a pair recorded before (or by a second click) stays as it was."""
    if not pairs:
        return
    rows = [
        {"company_id": company_id, "created_by": actor_id, "created_by_name": actor_name, "posting_a_id": a, "posting_b_id": b}
        for a, b in pairs
    ]
    stmt = insert(SaleOverlapConfirmation).values(rows)
    await session.execute(stmt.on_conflict_do_nothing(constraint=OVERLAP_UNIQUE_PAIR_CONSTRAINT))


async def confirmed_pairs(
    session: AsyncSession, *, company_id: uuid.UUID, posting_ids: list[uuid.UUID]
) -> set[tuple[uuid.UUID, uuid.UUID]]:
    """The declared pairs among these postings, as (lower id, higher id)."""
    pair = SaleOverlapConfirmation
    stmt = select(pair.posting_a_id, pair.posting_b_id).where(
        pair.company_id == company_id, pair.posting_a_id.in_(posting_ids), pair.posting_b_id.in_(posting_ids)
    )
    return set((await session.execute(stmt)).tuples().all())


# --- days without sales (Sales 26) ----------------------------------------------------------------


async def lock_sale_days(session: AsyncSession, *, company_id: uuid.UUID) -> None:
    """Serializes marking, unmarking and confirming of one company until the commit (decision 215)."""
    key = f"sale_days:{company_id}"
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))


async def closed_days_between(
    session: AsyncSession, *, company_id: uuid.UUID, start: date, end: date
) -> list[SaleClosedDay]:
    """The active marks of [start, end], by day."""
    stmt = (
        select(SaleClosedDay)
        .where(
            SaleClosedDay.company_id == company_id,
            SaleClosedDay.removed_at.is_(None),
            SaleClosedDay.day >= start,
            SaleClosedDay.day <= end,
        )
        .order_by(SaleClosedDay.day)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


async def add_closed_days(session: AsyncSession, rows: list[SaleClosedDay]) -> None:
    session.add_all(rows)
    await session.flush()


async def remove_closed_days(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    start: date,
    end: date,
    actor_id: uuid.UUID,
    actor_name: str,
) -> list[date]:
    """Undo the active marks of [start, end]; the rows stay. clock_timestamp: now() is the start of the
    transaction, and after waiting for the lock it could be earlier than the marking (D6)."""
    stmt = (
        update(SaleClosedDay)
        .where(
            SaleClosedDay.company_id == company_id,
            SaleClosedDay.removed_at.is_(None),
            SaleClosedDay.day >= start,
            SaleClosedDay.day <= end,
        )
        .values(removed_at=func.clock_timestamp(), removed_by=actor_id, removed_by_name=actor_name, updated_at=func.now())
        .returning(SaleClosedDay.day)
    )
    return list(await session.scalars(stmt))
