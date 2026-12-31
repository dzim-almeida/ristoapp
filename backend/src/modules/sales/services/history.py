"""History, cards and result of the sale postings (Sales 08 §6.3; decision 34)."""

import uuid
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import normalize_name
from src.modules.sales import errors
from src.modules.sales.constants import PERIOD_OVERLAPS_SHOWN
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus, SalePosting
from src.modules.sales.schemas.history import (
    PostingDetailOut,
    PostingListOut,
    PostingReversalOut,
    PostingsQuery,
    PostingsSummaryOut,
    PostingsSummaryQuery,
)
from src.modules.sales.services import clock, confirming, periods

_PERCENT = Decimal("0.1")


def _percent(covered: Decimal | None, total: Decimal | None) -> Decimal | None:
    if covered is None or total is None or total <= 0:
        return None
    return (covered / total * 100).quantize(_PERCENT, rounding=ROUND_HALF_UP)


def _file_format(posting: SalePosting) -> str | None:
    """From the file name's extension (D5)."""
    if posting.file_name is None:
        return None
    extension = Path(posting.file_name).suffix.lower()
    return {".csv": "csv", ".xlsx": "xlsx"}.get(extension)


def _validate_sales_range(sales_from: date | None, sales_to: date | None) -> None:
    if sales_from is not None and sales_to is not None and sales_from > sales_to:
        raise errors.period_invalid("sales_to", errors.PERIOD_END_BEFORE_START)


async def list_postings(session: AsyncSession, ctx: TenantContext, query: PostingsQuery) -> tuple[list[PostingListOut], int]:
    """By the period, newest first; the aggregates of the page come in two queries, never one per posting."""
    _validate_sales_range(query.sales_from, query.sales_to)
    postings, total = await repository.list_postings(
        session,
        company_id=ctx.company_id,
        status=query.status,
        source=query.source,
        search=normalize_name(query.search) if query.search else None,
        confirmed_from=query.confirmed_from,
        confirmed_to=query.confirmed_to,
        sales_from=query.sales_from,
        sales_to=query.sales_to,
        offset=query.offset,
        limit=query.page_size,
    )
    aggregates = await repository.posting_aggregates(session, company_id=ctx.company_id, posting_ids=[p.id for p in postings])
    return [
        PostingListOut(
            id=posting.id,
            code=posting.code,
            status=posting.status,
            source=posting.source,
            file_format=_file_format(posting),
            products_count=aggregates[posting.id][0],
            period_start=posting.period_start,
            period_end=posting.period_end,
            confirmed_at=posting.confirmed_at,
            created_by_name=posting.created_by_name,
            revenue_percent=_percent(posting.covered_revenue, posting.total_revenue),
            units_percent=_percent(posting.covered_units, posting.total_units),
            items_count=aggregates[posting.id][1],
            reversed_at=posting.reversed_at,
            reversed_by_name=posting.reversed_by_name,
            total_revenue=posting.total_revenue,
            value_pending=posting.value_pending,
        )
        for posting in postings
    ], total


async def get_summary(session: AsyncSession, ctx: TenantContext, query: PostingsSummaryQuery) -> PostingsSummaryOut:
    """Reversed postings never count (Sales 08 case 12). The month starts with its first operational day.
    The cards follow only the range of sales days: status, source and search never change them (Sales 39 D4)."""
    _validate_sales_range(query.sales_from, query.sales_to)
    month_start = clock.day_start(clock.operational_today().replace(day=1))
    last = await repository.last_confirmed(session, company_id=ctx.company_id)
    figures = await repository.postings_figures(
        session, company_id=ctx.company_id, sales_from=query.sales_from, sales_to=query.sales_to
    )
    consumption_value = figures.consumption_value
    old_range = query.confirmed_from is not None or query.confirmed_to is not None
    if query.sales_from is None and query.sales_to is None and old_range:  # the screen of before Sales 41
        consumption_value = await repository.consumption_of_confirmed(
            session, company_id=ctx.company_id, confirmed_from=query.confirmed_from, confirmed_to=query.confirmed_to
        )
    return PostingsSummaryOut(
        month_postings=await repository.confirmed_count_since(session, company_id=ctx.company_id, since=month_start),
        last_period_start=last.period_start if last else None,
        last_period_end=last.period_end if last else None,
        consumption_value=Decimal(consumption_value).quantize(Decimal("0.01")),
        last_revenue_percent=_percent(last.covered_revenue, last.total_revenue) if last else None,
        postings=figures.postings,
        total_revenue=figures.total_revenue,
        covered_percent=_percent(figures.covered_revenue, figures.total_revenue),
        postings_without_value=figures.without_value,
        postings_value_pending=figures.value_pending,
    )


async def detail_out(session: AsyncSession, ctx: TenantContext, posting: SalePosting) -> PostingDetailOut:
    base = await confirming.build_posting_out(session, ctx, posting)
    reversal = None
    if posting.status == PostingStatus.REVERSED:
        assert posting.reversed_at and posting.reversed_by_name and posting.reversal_reason
        reversal = PostingReversalOut(
            reversed_at=posting.reversed_at, reversed_by_name=posting.reversed_by_name, reason=posting.reversal_reason
        )
    pending: list[SalePosting] = []
    pending_total = 0
    if posting.status == PostingStatus.CONFIRMED:  # a cancelled posting counts nowhere, so no pair is left
        pending, pending_total = await repository.pending_overlaps(
            session, company_id=ctx.company_id, posting=posting, limit=PERIOD_OVERLAPS_SHOWN
        )
    return PostingDetailOut(
        **base.model_dump(),
        reversal=reversal,
        pending_overlaps=[periods.overlap_out(other) for other in pending],
        pending_overlaps_total=pending_total,
        missing_value_products=posting.missing_value_products,
        value_pending=posting.value_pending,
        value_confirmed_at=posting.value_confirmed_at,
        value_confirmed_by_name=posting.value_confirmed_by_name,
    )


async def get_posting(session: AsyncSession, ctx: TenantContext, posting_id: uuid.UUID) -> PostingDetailOut:
    posting = await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id)
    if posting is None:
        raise errors.posting_not_found()
    return await detail_out(session, ctx, posting)
