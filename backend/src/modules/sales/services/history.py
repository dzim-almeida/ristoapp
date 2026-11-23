"""History, cards and result of the sale postings (Sales 08 §6.3; decision 34)."""

import uuid
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import get_stock_items, normalize_name, to_display
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus, SalePosting
from src.modules.sales.schemas.history import (
    PostingDetailOut,
    PostingListOut,
    PostingReversalOut,
    PostingsQuery,
    PostingsSummaryOut,
    PostingsSummaryQuery,
    ResolutionLineOut,
)
from src.modules.sales.services import confirming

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


async def list_postings(session: AsyncSession, ctx: TenantContext, query: PostingsQuery) -> tuple[list[PostingListOut], int]:
    """Newest first; the aggregates of the page come in two queries, never one per posting."""
    postings, total = await repository.list_postings(
        session,
        company_id=ctx.company_id,
        status=query.status,
        source=query.source,
        search=normalize_name(query.search) if query.search else None,
        confirmed_from=query.confirmed_from,
        confirmed_to=query.confirmed_to,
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
            items_with_shortfall=aggregates[posting.id][2] if posting.status == PostingStatus.CONFIRMED else 0,
            reversed_at=posting.reversed_at,
            reversed_by_name=posting.reversed_by_name,
        )
        for posting in postings
    ], total


async def get_summary(session: AsyncSession, ctx: TenantContext, query: PostingsSummaryQuery) -> PostingsSummaryOut:
    """Reversed postings never count (Sales 08 case 12). The month is the UTC one (D6)."""
    now = datetime.now(UTC)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last = await repository.last_confirmed(session, company_id=ctx.company_id)
    pending = await repository.pending_lines(session, company_id=ctx.company_id)
    return PostingsSummaryOut(
        month_postings=await repository.confirmed_count_since(session, company_id=ctx.company_id, since=month_start),
        last_period_start=last.period_start if last else None,
        last_period_end=last.period_end if last else None,
        consumption_value=Decimal(
            await repository.consumption_of_confirmed(
                session, company_id=ctx.company_id, confirmed_from=query.confirmed_from, confirmed_to=query.confirmed_to
            )
        ).quantize(Decimal("0.01")),
        last_revenue_percent=_percent(last.covered_revenue, last.total_revenue) if last else None,
        open_shortfall_items=len({line.item_id for line, _ in pending}),
        open_shortfall_postings=len({posting.id for _, posting in pending}),
    )


async def detail_out(session: AsyncSession, ctx: TenantContext, posting: SalePosting) -> PostingDetailOut:
    """The posting as stored, its resolutions and the items' balances of now (D6 of Sales 06)."""
    base = await confirming.build_posting_out(session, ctx, posting)
    resolutions = await repository.resolutions_of(session, company_id=ctx.company_id, posting_id=posting.id)
    infos = await get_stock_items(session, ctx, {line.item_id for _, line in resolutions})
    reversal = None
    if posting.status == PostingStatus.REVERSED:
        assert posting.reversed_at and posting.reversed_by_name and posting.reversal_reason
        reversal = PostingReversalOut(
            reversed_at=posting.reversed_at, reversed_by_name=posting.reversed_by_name, reason=posting.reversal_reason
        )
    return PostingDetailOut(
        **base.model_dump(),
        reversal=reversal,
        resolutions=[
            ResolutionLineOut(
                item_id=line.item_id,
                name=line.item_name,
                quantity=to_display(resolution.quantity, infos[line.item_id].unit),
                total_value=resolution.total_value,
                resolved_by_name=resolution.resolved_by_name,
                created_at=resolution.created_at,
            )
            for resolution, line in resolutions
        ],
    )


async def get_posting(session: AsyncSession, ctx: TenantContext, posting_id: uuid.UUID) -> PostingDetailOut:
    posting = await repository.get_posting(session, company_id=ctx.company_id, posting_id=posting_id)
    if posting is None:
        raise errors.posting_not_found()
    return await detail_out(session, ctx, posting)
