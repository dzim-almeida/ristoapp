"""The review of a sale posting: what it would write off, without writing (Sales 05 §6.4;
decisions 15, 23, 24 and 34)."""

import logging
import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import (
    SaleConsumption,
    SaleConsumptionLine,
    StockItemInfo,
    factor_to_base,
    get_stock_items,
    normalize_name,
    preview_sale_consumption,
    to_display,
)
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget, PostingStatus
from src.modules.sales.schemas.imports import PostingNoticeOut
from src.modules.sales.schemas.postings import (
    PostingRequest,
    PreviewItemOut,
    PreviewLotOut,
    PreviewOut,
    PreviewPeriodOut,
    PreviewSummaryOut,
)
from src.modules.sales.services import periods, planning

logger = logging.getLogger(__name__)

_DISPLAY_COST = Decimal("0.0001")


async def reversed_notices(session: AsyncSession, ctx: TenantContext, request: PostingRequest) -> list[PostingNoticeOut]:
    """The same file: refused if confirmed and not reversed, a notice if reversed (decision 23)."""
    if request.file is None:
        return []
    notices = []
    for posting in await repository.postings_by_hash(session, company_id=ctx.company_id, file_hash=request.file.sha256):
        if posting.status == PostingStatus.CONFIRMED:
            raise errors.file_already_posted(posting.id, posting.code, posting.confirmed_at)
        notices.append(
            PostingNoticeOut(
                posting_id=posting.id, code=posting.code, confirmed_at=posting.confirmed_at, reversed_at=posting.reversed_at
            )
        )
    return notices


def item_out(line: SaleConsumptionLine, info: StockItemInfo) -> PreviewItemOut:
    """Quantities in the item's display unit (D5); the unit cost per display unit, 4 places."""
    unit = info.unit
    return PreviewItemOut(
        item_id=line.item_id,
        name=info.name,
        category=info.category,
        unit=unit,
        kind=info.kind,
        min_stock=to_display(info.min_stock, unit) if info.min_stock is not None else None,
        requested=to_display(line.requested, unit),
        posted=to_display(line.posted, unit),
        shortfall=to_display(line.shortfall, unit),
        reason=line.reason.value if line.reason else None,
        total_value=line.total_value,
        unit_cost=(line.unit_cost * factor_to_base(unit)).quantize(_DISPLAY_COST, rounding=ROUND_HALF_UP)
        if line.unit_cost is not None
        else None,
        balance_after=to_display(line.balance_after, unit),
        level_after=line.level_after,
        below_minimum_after=line.below_minimum_after,
        lots=[
            PreviewLotOut(lot_id=a.lot_id, code=a.code, expires_at=a.expires_at, quantity=to_display(a.quantity, unit))
            for a in line.allocations
        ],
    )


def problems_first(lines: list[SaleConsumptionLine], infos: dict[uuid.UUID, StockItemInfo]) -> list[SaleConsumptionLine]:
    """Shortfalls (largest first), then below the minimum, then the rest; by name, then id (§6.4 step 7)."""

    def key(line: SaleConsumptionLine) -> tuple:
        group = 0 if line.shortfall > 0 else 1 if line.below_minimum_after else 2
        return (group, -line.shortfall if group == 0 else Decimal(0), normalize_name(infos[line.item_id].name), str(line.item_id))

    return sorted(lines, key=key)


def summary_out(plan: planning.Plan, consumption: SaleConsumption) -> PreviewSummaryOut:
    return PreviewSummaryOut(
        products=len(plan.products),
        posted_products=sum(1 for p in plan.products if p.target_kind != LinkTarget.IGNORE),
        ignored_products=sum(1 for p in plan.products if p.target_kind == LinkTarget.IGNORE),
        items=len(consumption.lines),
        consumption_value=consumption.total_value,
        items_with_shortfall=sum(1 for line in consumption.lines if line.shortfall > 0),
        items_below_minimum=sum(1 for line in consumption.lines if line.below_minimum_after),
    )


async def preview_posting(session: AsyncSession, ctx: TenantContext, request: PostingRequest) -> PreviewOut:
    """Never adds, flushes nor commits (§6.4 step 9)."""
    periods.validate_period(request.period)
    notices = await reversed_notices(session, ctx, request)
    plan = await planning.build_plan(session, ctx, request)
    consumption = await preview_sale_consumption(session, ctx, plan.requests)
    overlaps = await periods.find_overlaps(session, company_id=ctx.company_id, period=request.period)
    infos = await get_stock_items(session, ctx, [line.item_id for line in consumption.lines])
    logger.info(
        "sales_preview",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "source": request.source,
            "products": len(plan.products),
            "items": len(consumption.lines),
            "items_with_shortfall": sum(1 for line in consumption.lines if line.shortfall > 0),
        },
    )
    return PreviewOut(
        period=PreviewPeriodOut(
            start=request.period_start, end=request.period_end, days=(request.period_end - request.period_start).days + 1
        ),
        overlaps=overlaps,
        reversed_postings=notices,
        coverage=plan.coverage,
        summary=summary_out(plan, consumption),
        warnings=plan.warnings,
        items=[item_out(line, infos[line.item_id]) for line in problems_first(consumption.lines, infos)],
    )
