"""Confirmation of a sale posting: the write-off, all or nothing (Sales 06 §6.3; decisions 5 to
10, 14, 15, 17, 23 and 32; ADR-001).

One session and one commit (D1): the counter (first write, D2), the posting and its products,
the ledger lines written through the inventory contract and the lines per item. The plan is
recalculated with the items locked (decision 15; D7); a lack of stock never refuses (D8).
"""

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    StockItemInfo,
    StockLevel,
    StockOrigin,
    StockReference,
    get_stock_items,
    normalize_name,
    post_sale_consumption,
    to_display,
)
from src.modules.sales import errors
from src.modules.sales.constants import POSTING_REASON, format_code
from src.modules.sales.database import repository
from src.modules.sales.database.model import (
    POSTING_UNIQUE_FILE_CONSTRAINT,
    LinkTarget,
    PostingSource,
    PostingStatus,
    SalePosting,
    SalePostingLine,
    SalePostingProduct,
)
from src.modules.sales.schemas.links import CoverageOut
from src.modules.sales.schemas.postings import (
    PostingFileOut,
    PostingItemOut,
    PostingOut,
    PostingProductOut,
    PostingRequest,
)
from src.modules.sales.services import pairing, periods, planning, review

logger = logging.getLogger(__name__)

_BELOW_MINIMUM = frozenset({StockLevel.OUT_OF_STOCK, StockLevel.CRITICAL, StockLevel.LOW})


def now_utc() -> datetime:
    """The confirmation instant; its UTC year names the code (D4)."""
    return datetime.now(UTC)


def _constraint_name(exc: IntegrityError) -> str | None:
    """Each module reads the refused constraint for itself (the inventory's helper is not public)."""
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


# --- the result -------------------------------------------------------------------------------


def stored_coverage(posting: SalePosting) -> CoverageOut:
    return CoverageOut(
        revenue=pairing.share(posting.covered_revenue or Decimal("0.00"), posting.total_revenue or Decimal("0.00")),
        units=pairing.share(posting.covered_units, posting.total_units),
    )


def pending_of(line: SalePostingLine) -> Decimal:
    """What is still missing of a line: zero once the posting was reversed (Sales 08)."""
    if line.cancelled_at is not None:
        return Decimal(0)
    return line.shortfall - line.resolved_quantity


def _item_out(line: SalePostingLine, info: StockItemInfo) -> PostingItemOut:
    unit = info.unit
    return PostingItemOut(
        item_id=line.item_id,
        name=line.item_name,
        category=info.category,
        kind=info.kind,
        is_resale=info.is_resale,
        unit=unit,
        requested=to_display(line.requested, unit),
        posted=to_display(line.posted, unit),
        shortfall=to_display(line.shortfall, unit),
        resolved=to_display(line.resolved_quantity, unit),
        min_stock=to_display(info.min_stock, unit) if info.min_stock is not None else None,
        balance_after=to_display(line.balance_after, unit),
        reason=line.shortfall_reason,
        total_value=line.total_value,
        balance_now=to_display(info.balance, unit),
        level_now=info.stock_level,
        below_minimum=info.stock_level in _BELOW_MINIMUM,
    )


def _items_order(item: PostingItemOut, pending: Decimal) -> tuple:
    group = 0 if pending > 0 else 1 if item.below_minimum else 2
    return (group, normalize_name(item.name), str(item.item_id))


async def build_posting_out(session: AsyncSession, ctx: TenantContext, posting: SalePosting) -> PostingOut:
    """The posting as stored, with the items' balances of now (D6). Reused by the detail (Sales 08)."""
    products = await repository.products_of(session, company_id=ctx.company_id, posting_id=posting.id)
    lines = await repository.lines_of(session, company_id=ctx.company_id, posting_id=posting.id)
    infos = await get_stock_items(session, ctx, [line.item_id for line in lines])
    pending = {line.item_id: pending_of(line) for line in lines}
    items = sorted((_item_out(line, infos[line.item_id]) for line in lines), key=lambda item: _items_order(item, pending[item.item_id]))
    file = None
    if posting.source == PostingSource.FILE:
        assert posting.file_name and posting.file_size and posting.file_hash and posting.uploaded_at
        file = PostingFileOut(name=posting.file_name, size=posting.file_size, sha256=posting.file_hash, uploaded_at=posting.uploaded_at)
    return PostingOut(
        id=posting.id,
        code=posting.code,
        status=posting.status,
        source=posting.source,
        period_start=posting.period_start,
        period_end=posting.period_end,
        file=file,
        confirmed_at=posting.confirmed_at,
        created_by_name=posting.created_by_name,
        coverage=stored_coverage(posting),
        consumption_value=posting.consumption_value,
        items=items,
        products=[
            PostingProductOut(
                position=product.position,
                code=product.product_code,
                name=product.product_name,
                quantity=product.quantity,
                unit_price=product.unit_price,
                revenue=product.revenue,
                target_kind=LinkTarget(product.target_kind),
                recipe_code=product.recipe_code,
                recipe_name=product.recipe_name,
                item_id=product.item_id,
            )
            for product in products
        ],
        below_minimum=[item.item_id for item in items if item.below_minimum],
        shortfalls_pending=sum(1 for value in pending.values() if value > 0),
    )


# --- the use case -------------------------------------------------------------------------------


def _posting_row(ctx: SecurityContext, request: PostingRequest, plan: planning.Plan, *, code_year: int, code_number: int, confirmed_at: datetime) -> SalePosting:
    revenue = plan.coverage.revenue
    has_revenue = revenue.total > 0
    file = request.file
    return SalePosting(
        id=uuid.uuid4(),  # the ledger reference, known before the flush
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        code_year=code_year,
        code_number=code_number,
        status=PostingStatus.CONFIRMED,
        source=request.source,
        period_start=request.period_start,
        period_end=request.period_end,
        file_name=file.name if file else None,
        file_size=file.size if file else None,
        file_hash=file.sha256 if file else None,
        uploaded_at=file.uploaded_at if file else None,
        confirmed_at=confirmed_at,
        created_by_name=ctx.name,
        total_revenue=revenue.total if has_revenue else None,
        covered_revenue=revenue.covered if has_revenue else None,
        total_units=plan.coverage.units.total,
        covered_units=plan.coverage.units.covered,
        consumption_value=Decimal("0.00"),
    )


def _product_rows(ctx: SecurityContext, posting: SalePosting, plan: planning.Plan) -> list[SalePostingProduct]:
    return [
        SalePostingProduct(
            company_id=ctx.company_id,
            posting_id=posting.id,
            position=product.position,
            product_code=product.code,
            product_key=product.key,
            product_name=product.name,
            quantity=product.quantity,
            unit_price=product.unit_price,
            revenue=product.revenue,
            target_kind=product.target_kind,
            recipe_id=product.recipe_id,
            item_id=product.item_id,
            recipe_code=product.recipe_code,
            recipe_name=product.recipe_name,
        )
        for product in plan.products
    ]


async def confirm_posting(session: AsyncSession, ctx: SecurityContext, request: PostingRequest) -> PostingOut:
    periods.validate_period(request.period)
    await review.reversed_notices(session, ctx, request)  # FILE_ALREADY_POSTED before any write
    plan = await planning.build_plan(session, ctx, request)
    confirmed_at = now_utc()
    async with session.begin_nested():  # any failure below undoes everything, the counter included (D1)
        number = await repository.next_code_number(session, company_id=ctx.company_id, year=confirmed_at.year)
        code = format_code(confirmed_at.year, number)
        posting = _posting_row(ctx, request, plan, code_year=confirmed_at.year, code_number=number, confirmed_at=confirmed_at)
        try:
            async with session.begin_nested():
                await repository.add_posting(session, posting)
        except IntegrityError as exc:
            # The double click lost the race on the partial unique index (decision 23; D3)
            if _constraint_name(exc) == POSTING_UNIQUE_FILE_CONSTRAINT:
                raise errors.file_already_posted(posting.id, code, confirmed_at) from None
            raise
        await repository.add_products(session, _product_rows(ctx, posting, plan))
        reason = POSTING_REASON.format(start=f"{request.period_start:%d/%m/%Y}", end=f"{request.period_end:%d/%m/%Y}")
        result = await post_sale_consumption(
            session, ctx, StockReference(origin=StockOrigin.SALES, id=posting.id, code=code), plan.requests, reason=reason
        )
        infos = await get_stock_items(session, ctx, [line.item_id for line in result.lines])
        await repository.add_lines(
            session,
            [
                SalePostingLine(
                    company_id=ctx.company_id,
                    posting_id=posting.id,
                    item_id=line.item_id,
                    item_name=infos[line.item_id].name,
                    requested=line.requested,
                    posted=line.posted,
                    shortfall=line.shortfall,
                    resolved_quantity=Decimal(0),
                    balance_after=line.balance_after,
                    shortfall_reason=line.reason.value if line.reason else None,
                    total_value=line.total_value,
                )
                for line in result.lines
                if line.requested > 0  # D5: rounded to zero is neither consumption nor shortfall
            ],
        )
        posting.consumption_value = result.total_value
        await session.flush()
    await session.commit()
    logger.info(
        "sales_posting_confirmed",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "posting_id": str(posting.id),
            "source": request.source,
            "products": len(plan.products),
            "items": len(result.lines),
            "items_with_shortfall": sum(1 for line in result.lines if line.shortfall > 0),
        },
    )
    return await build_posting_out(session, ctx, posting)
