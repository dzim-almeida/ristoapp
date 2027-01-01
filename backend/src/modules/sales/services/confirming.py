"""Confirmation of a sale posting, all or nothing (Sales 06 §6.3; Sales 20; decisions 5, 9, 10, 23
and 32).

One session and one commit (D1): the counter (first write, D2), the posting, its products and the
expected consumption per item, with the recipes of the moment. Each product also keeps what one unit
of it cost and its menu price then (Sales 23). Nothing enters the stock ledger and no item is locked:
the sales only compare (count decision 118).
"""

import logging
import uuid
from collections.abc import Mapping
from datetime import datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    StockItemInfo,
    get_stock_items,
    hold_item_references,
    normalize_name,
    to_display,
)
from src.modules.recipes.public import DishFinancials, get_dish_financials
from src.modules.sales import errors
from src.modules.sales.constants import format_code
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
from src.modules.sales.services import clock, overlaps, pairing, periods, planning, review

logger = logging.getLogger(__name__)


def _constraint_name(exc: IntegrityError) -> str | None:
    """Each module reads the refused constraint for itself (the inventory's helper is not public)."""
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


# --- the result -------------------------------------------------------------------------------


def stored_coverage(posting: SalePosting) -> CoverageOut:
    return CoverageOut(
        revenue=pairing.share(posting.covered_revenue or Decimal("0.00"), posting.total_revenue or Decimal("0.00")),
        units=pairing.share(posting.covered_units, posting.total_units),
    )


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
        total_value=line.total_value,
    )


async def build_posting_out(session: AsyncSession, ctx: TenantContext, posting: SalePosting) -> PostingOut:
    """The posting as stored. Reused by the detail (Sales 08)."""
    products = await repository.products_of(session, company_id=ctx.company_id, posting_id=posting.id)
    lines = await repository.lines_of(session, company_id=ctx.company_id, posting_id=posting.id)
    infos = await get_stock_items(session, ctx, [line.item_id for line in lines])
    items = sorted(
        (_item_out(line, infos[line.item_id]) for line in lines), key=lambda item: (normalize_name(item.name), item.item_id)
    )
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
    )


# --- the use case -------------------------------------------------------------------------------


def _posting_row(ctx: SecurityContext, request: PostingRequest, plan: planning.Plan, *, code_year: int, code_number: int, confirmed_at: datetime) -> SalePosting:
    revenue = plan.coverage.revenue
    has_revenue = revenue.total > 0
    # Counted here again, never taken from the screen (Sales 31 D3)
    value_confirmed = request.value_confirmed and plan.missing.count > 0
    file = request.file
    return SalePosting(
        id=uuid.uuid4(),  # known before the flush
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
        missing_value_products=plan.missing.count,
        value_confirmed_at=confirmed_at if value_confirmed else None,
        value_confirmed_by=ctx.user_id if value_confirmed else None,
        value_confirmed_by_name=ctx.name if value_confirmed else None,
    )


def _cost_columns(
    product: planning.PlanProduct,
    dishes: Mapping[uuid.UUID, DishFinancials],
    infos: Mapping[uuid.UUID, StockItemInfo],
) -> dict[str, Decimal | bool | None]:
    """What one unit sold cost and its menu price at this moment (Sales 23 §6.1)."""
    if product.recipe_id is not None:
        dish = dishes[product.recipe_id]
        return {"unit_cost": dish.unit_cost, "menu_price": dish.menu_price, "missing_cost": dish.missing_cost}
    if product.item_id is not None:
        # In units (build_plan refuses any other): the cost per base unit is the cost of one sold
        cost = infos[product.item_id].average_cost
        return {"unit_cost": cost if cost is not None else Decimal(0), "menu_price": None, "missing_cost": cost is None}
    return {"unit_cost": None, "menu_price": None, "missing_cost": None}


def _product_rows(
    ctx: SecurityContext,
    posting: SalePosting,
    plan: planning.Plan,
    dishes: Mapping[uuid.UUID, DishFinancials],
    infos: Mapping[uuid.UUID, StockItemInfo],
) -> list[SalePostingProduct]:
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
            **_cost_columns(product, dishes, infos),
        )
        for product in plan.products
    ]


async def confirm_posting(session: AsyncSession, ctx: SecurityContext, request: PostingRequest) -> PostingOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    periods.validate_period(request.period)
    await review.reversed_notices(session, ctx, request)  # FILE_ALREADY_POSTED before any write
    plan = await planning.build_plan(session, ctx, request)
    confirmed_at = clock.now_utc()
    year = clock.operational_day(confirmed_at).year  # names the code (decision 250)
    async with session.begin_nested():  # any failure below undoes everything, the counter included (D1)
        # Against marking a day as without sales; taken before the counter, as every use case does
        await repository.lock_sale_days(session, company_id=ctx.company_id)
        number = await repository.next_code_number(session, company_id=ctx.company_id, year=year)
        code = format_code(year, number)
        posting = _posting_row(ctx, request, plan, code_year=year, code_number=number, confirmed_at=confirmed_at)
        try:
            async with session.begin_nested():
                await repository.add_posting(session, posting)
        except IntegrityError as exc:
            # The double click lost the race on the partial unique index (decision 23; D3)
            if _constraint_name(exc) == POSTING_UNIQUE_FILE_CONSTRAINT:
                raise errors.file_already_posted(posting.id, code, clock.local_date(confirmed_at)) from None
            raise
        # Only the ids sent: a pair that appeared after the review stays pending (decision 217)
        await overlaps.confirm_pairs(session, ctx, posting, request.overlap_confirmations)
        # The sale is the stronger fact: a day marked as without sales is undone (decision 214)
        reopened = await repository.remove_closed_days(
            session,
            company_id=ctx.company_id,
            start=request.period_start,
            end=request.period_end,
            actor_id=ctx.user_id,
            actor_name=ctx.name,
        )
        infos = await get_stock_items(session, ctx, [request.item_id for request in plan.requests])
        dishes = await get_dish_financials(session, ctx, {p.recipe_id for p in plan.products if p.recipe_id})
        await repository.add_products(session, _product_rows(ctx, posting, plan, dishes, infos))
        if posting.value_confirmed_at is not None:  # the blank ones ask nothing from now on (decision 236)
            await repository.mark_sold_without_value(session, company_id=ctx.company_id, keys=plan.missing.keys)
        lines = planning.expected_lines(plan.requests, infos)
        await repository.add_lines(
            session,
            [
                SalePostingLine(
                    company_id=ctx.company_id,
                    posting_id=posting.id,
                    item_id=line.item_id,
                    item_name=infos[line.item_id].name,
                    requested=line.requested,
                    total_value=line.total_value,
                )
                for line in lines
            ],
        )
        posting.consumption_value = sum((line.total_value for line in lines), Decimal("0.00"))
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
            "items": len(lines),
            "closed_days_undone": len(reopened),
            "missing_value_products": plan.missing.count,
        },
    )
    return await build_posting_out(session, ctx, posting)
