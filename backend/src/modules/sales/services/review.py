"""The review of a sale posting: what it would expect of the stock, without writing (Sales 05 §6.4;
Sales 20; decisions 23, 24 and 34)."""

import logging
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import StockItemInfo, factor_to_base, get_stock_items, normalize_name, to_display
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget, PostingStatus
from src.modules.sales.schemas.imports import PostingNoticeOut
from src.modules.sales.schemas.postings import (
    MissingProductOut,
    MissingValueOut,
    PostingRequest,
    PreviewItemOut,
    PreviewOut,
    PreviewPeriodOut,
    PreviewSummaryOut,
)
from src.modules.sales.services import clock, closed_days, periods, planning
from src.modules.sales.services.missing_values import Missing

logger = logging.getLogger(__name__)

_DISPLAY_COST = Decimal("0.0001")


async def reversed_notices(session: AsyncSession, ctx: TenantContext, request: PostingRequest) -> list[PostingNoticeOut]:
    """The same file: refused if confirmed and not reversed, a notice if reversed (decision 23)."""
    if request.file is None:
        return []
    notices = []
    for posting in await repository.postings_by_hash(session, company_id=ctx.company_id, file_hash=request.file.sha256):
        if posting.status == PostingStatus.CONFIRMED:
            raise errors.file_already_posted(posting.id, posting.code, clock.local_date(posting.confirmed_at))
        notices.append(
            PostingNoticeOut(
                posting_id=posting.id, code=posting.code, confirmed_at=posting.confirmed_at, reversed_at=posting.reversed_at
            )
        )
    return notices


def item_out(line: planning.ExpectedLine, info: StockItemInfo) -> PreviewItemOut:
    """Quantities in the item's display unit (D5); the unit cost per display unit, 4 places."""
    unit = info.unit
    return PreviewItemOut(
        item_id=line.item_id,
        name=info.name,
        category=info.category,
        unit=unit,
        kind=info.kind,
        requested=to_display(line.requested, unit),
        total_value=line.total_value,
        unit_cost=(line.unit_cost * factor_to_base(unit)).quantize(_DISPLAY_COST, rounding=ROUND_HALF_UP)
        if line.unit_cost is not None
        else None,
    )


def summary_out(plan: planning.Plan, lines: list[planning.ExpectedLine]) -> PreviewSummaryOut:
    return PreviewSummaryOut(
        products=len(plan.products) + len(plan.pending),
        posted_products=sum(1 for p in plan.products if p.target_kind != LinkTarget.IGNORE),
        ignored_products=sum(1 for p in plan.products if p.target_kind == LinkTarget.IGNORE),
        items=len(lines),
        consumption_value=sum((line.total_value for line in lines), Decimal("0.00")),
    )


def missing_value_out(missing: Missing) -> MissingValueOut:
    return MissingValueOut(
        count=missing.count,
        accepted=missing.accepted,
        products=[
            MissingProductOut(code=p.code, name=p.name, quantity=p.quantity, unread=p.value_unread)
            for p in missing.products
        ],
    )


async def preview_posting(
    session: AsyncSession, ctx: TenantContext, request: PostingRequest, *, partial: bool = False
) -> PreviewOut:
    """Never adds, flushes nor commits (§6.4 step 9)."""
    periods.validate_period(request.period)
    notices = await reversed_notices(session, ctx, request)
    plan = await planning.build_plan(session, ctx, request, partial=partial)
    infos = await get_stock_items(session, ctx, [request.item_id for request in plan.requests])
    lines = planning.expected_lines(plan.requests, infos)
    overlaps = await periods.find_overlaps(session, company_id=ctx.company_id, period=request.period)
    overlaps_total = await repository.count_overlapping(
        session, company_id=ctx.company_id, period_start=request.period_start, period_end=request.period_end
    )
    marked = await closed_days.marked_days(
        session, company_id=ctx.company_id, start=request.period_start, end=request.period_end
    )
    logger.info(
        "sales_preview",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "source": request.source,
            "products": len(plan.products),
            "items": len(lines),
        },
    )
    return PreviewOut(
        period=PreviewPeriodOut(
            start=request.period_start, end=request.period_end, days=(request.period_end - request.period_start).days + 1
        ),
        overlaps=overlaps,
        overlaps_total=overlaps_total,
        reversed_postings=notices,
        coverage=plan.coverage,
        summary=summary_out(plan, lines),
        warnings=plan.warnings,
        closed_days=marked,
        missing_value=missing_value_out(plan.missing),
        pending_products=len(plan.pending),
        items=[
            item_out(line, infos[line.item_id])
            for line in sorted(lines, key=lambda line: (normalize_name(infos[line.item_id].name), line.item_id))
        ],
    )
