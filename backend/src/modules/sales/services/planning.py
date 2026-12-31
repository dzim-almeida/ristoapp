"""The plan of a sale posting, shared by the review and the confirmation (Sales 05 §6.3; decisions
10 to 12, 15, 25 and 28; D2): the number the review shows is the number the confirmation writes.

The plan only reads: destinations, the recipe formula summed per item (unrounded; expected_lines
rounds once), the coverage and the warnings. The stock is never touched (Sales 20).
"""

import uuid
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import BaseUnit, StockItemInfo, get_stock_items, round_to_base
from src.modules.recipes.public import ProductionRecipe, get_production_recipes
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget
from src.modules.sales.schemas.links import CoverageOut, ProductRowIn
from src.modules.sales.schemas.postings import ManualLineIn, PostingRequest, PreviewWarningOut
from src.modules.sales.services import pairing
from src.modules.sales.services.missing_values import Missing, Unlinked, missing_products


@dataclass(frozen=True, slots=True)
class PlanProduct:
    position: int
    code: str | None  # None in the manual entry
    key: str | None
    name: str
    quantity: Decimal
    unit_price: Decimal | None
    revenue: Decimal | None
    target_kind: LinkTarget
    recipe_id: uuid.UUID | None
    item_id: uuid.UUID | None
    recipe_code: str | None  # copies for the history
    recipe_name: str | None
    value_unread: bool = False  # file only (Sales 31)


@dataclass(frozen=True, slots=True)
class ExpectedItem:
    """What the sold products need of one item by their recipes."""

    item_id: uuid.UUID
    quantity: Decimal  # base unit, summed over the posting, unrounded


@dataclass(frozen=True, slots=True)
class ExpectedLine:
    """The expected consumption of one item, as the review shows it and the confirmation stores it."""

    item_id: uuid.UUID
    requested: Decimal  # base unit, rounded once to what the stock accepts
    unit_cost: Decimal | None  # average cost of the moment per base unit; None without any
    total_value: Decimal  # 2 places; 0.00 without cost


@dataclass(frozen=True, slots=True)
class Plan:
    products: list[PlanProduct]
    requests: list[ExpectedItem]  # one per item, sorted by id, quantities unrounded
    coverage: CoverageOut
    warnings: list[PreviewWarningOut]
    missing: Missing  # products without value (Sales 31); empty in the manual entry
    pending: list[Unlinked]  # not linked yet, only in a partial plan: in no line, never written (Sales 35)


def compute_coverage(
    products: list[PlanProduct], revenue: Decimal | None = None, pending: Sequence[Unlinked] = ()
) -> CoverageOut:
    """Recipes and resale items cover; "Ignorar" and a pending product do not (Sales 03 §6.1; Sales 35),
    and the percentage is of the whole report. A manual entry has no value per product: its total, when
    given, is all covered, because every line has a destination (decision 219)."""
    coverage = pairing.coverage_of(
        [(p.target_kind != LinkTarget.IGNORE, p.quantity, p.revenue) for p in products]
        + [(False, p.quantity, p.revenue) for p in pending]
    )
    if revenue is None:
        return coverage
    return coverage.model_copy(update={"revenue": pairing.share(revenue, revenue)})


def _requirements(
    products: list[PlanProduct], recipes: dict[uuid.UUID, ProductionRecipe]
) -> list[ExpectedItem]:
    """Decision 11: sold × gross_base ÷ portions for each recipe line; a resale item is 1 sold =
    1 expected. Summed per item over the whole posting, never rounded here. One sold is one portion,
    the division behind the cost the recipe shows; the yield of a dish is in no math (Sales 24)."""
    needs: dict[uuid.UUID, Decimal] = defaultdict(Decimal)
    for product in products:
        if product.target_kind == LinkTarget.RECIPE:
            assert product.recipe_id is not None
            recipe = recipes[product.recipe_id]
            for line in recipe.lines:
                needs[line.item_id] += product.quantity * line.gross_base / recipe.portions
        elif product.target_kind == LinkTarget.RESALE_ITEM:
            assert product.item_id is not None
            needs[product.item_id] += product.quantity
    return [ExpectedItem(item_id=item_id, quantity=needs[item_id]) for item_id in sorted(needs) if needs[item_id] > 0]


_MONEY = Decimal("0.01")


def expected_lines(
    requests: Sequence[ExpectedItem], infos: Mapping[uuid.UUID, StockItemInfo]
) -> list[ExpectedLine]:
    """One line per item, by item id; an item that rounds to zero has none (Sales 06 D5)."""
    lines = []
    for request in sorted(requests, key=lambda request: request.item_id):
        info = infos[request.item_id]
        requested = round_to_base(request.quantity, info.base_unit)
        if requested == 0:
            continue
        cost = info.average_cost
        value = (requested * cost).quantize(_MONEY, rounding=ROUND_HALF_UP) if cost is not None else Decimal("0.00")
        lines.append(ExpectedLine(item_id=request.item_id, requested=requested, unit_cost=cost, total_value=value))
    return lines


def _warnings(
    products: list[PlanProduct], recipes: dict[uuid.UUID, ProductionRecipe], items: dict[uuid.UUID, StockItemInfo]
) -> list[PreviewWarningOut]:
    """Decision 12: an inactive recipe (or an item made inactive or no longer resale) still counts.
    One warning per recipe or item."""
    warnings: list[PreviewWarningOut] = []
    seen: set[uuid.UUID] = set()
    for product in products:
        if product.recipe_id and product.recipe_id not in seen:
            seen.add(product.recipe_id)
            recipe = recipes[product.recipe_id]
            if not recipe.is_active:
                warnings.append(PreviewWarningOut(code="RECIPE_INACTIVE", name=recipe.name))
        if product.item_id and product.item_id not in seen:
            seen.add(product.item_id)
            item = items[product.item_id]
            if not item.is_active:
                warnings.append(PreviewWarningOut(code="ITEM_INACTIVE", name=item.name))
            elif not item.is_resale:
                warnings.append(PreviewWarningOut(code="ITEM_NOT_RESALE", name=item.name))
    return warnings


def _unlinked(row: ProductRowIn, key: str) -> Unlinked:
    return Unlinked(
        code=row.code, key=key, name=row.name, quantity=row.quantity, revenue=row.revenue, value_unread=row.value_unread
    )


async def _file_products(
    session: AsyncSession, ctx: TenantContext, request: PostingRequest, *, partial: bool
) -> tuple[list[PlanProduct], set[str], list[Unlinked]]:
    """The linked products, the keys already accepted without value (from the same links) and, in a
    partial plan, the rows without a link."""
    keys = pairing.check_keys(request.rows)
    links = await repository.links_by_keys(session, company_id=ctx.company_id, keys=keys)
    unlinked = [_unlinked(row, key) for row, key in zip(request.rows, keys, strict=True) if key not in links]
    if unlinked and not partial:
        raise errors.product_not_linked([row.code for row in unlinked])  # D3: the pairing screen solves it
    products = []
    for position, (row, key) in enumerate(zip(request.rows, keys, strict=True), start=1):
        link = links.get(key)
        if link is None:
            continue
        products.append(
            PlanProduct(
                position=position,
                code=row.code,
                key=key,
                name=row.name,
                quantity=row.quantity,
                unit_price=row.unit_price,
                revenue=row.revenue,
                target_kind=LinkTarget(link.target_kind),
                recipe_id=link.recipe_id,
                item_id=link.item_id,
                recipe_code=None,
                recipe_name=None,
                value_unread=row.value_unread,
            )
        )
    return products, {key for key, link in links.items() if link.sold_without_value}, unlinked


async def _manual_products(
    session: AsyncSession, ctx: TenantContext, lines: list[ManualLineIn]
) -> list[PlanProduct]:
    """Each line checked as a new link would be (Sales 04 D7): an active final dish, or an active raw
    resale item in units. The same destination twice is DUPLICATED_LINE (D7)."""
    recipes = await get_production_recipes(session, ctx, {line.recipe_id for line in lines if line.recipe_id})
    items = await get_stock_items(session, ctx, {line.item_id for line in lines if line.item_id})
    seen: set[uuid.UUID] = set()
    products = []
    for index, line in enumerate(lines):
        target = line.recipe_id or line.item_id
        assert target is not None
        if line.target_kind == "recipe":
            name = pairing.check_recipe_target(recipes.get(target), field=f"lines.{index}.recipe_id").name
        else:
            name = pairing.check_item_target(items.get(target), may_mark=False, field=f"lines.{index}.item_id").name
        if target in seen:
            raise errors.duplicated_line(index)
        seen.add(target)
        products.append(
            PlanProduct(
                position=index + 1,
                code=None,
                key=None,
                name=name,
                quantity=line.quantity,
                unit_price=None,
                revenue=None,
                target_kind=LinkTarget(line.target_kind),
                recipe_id=line.recipe_id,
                item_id=line.item_id,
                recipe_code=None,
                recipe_name=None,
            )
        )
    return products


async def build_plan(
    session: AsyncSession, ctx: TenantContext, request: PostingRequest, *, partial: bool = False
) -> Plan:
    """Destinations, formula, coverage and warnings of a posting (§6.3). `partial` is for the review
    only: products without a link are left out instead of refused (Sales 35 D1)."""
    accepted: set[str] = set()
    pending: list[Unlinked] = []
    if request.source == "file":
        products, accepted, pending = await _file_products(session, ctx, request, partial=partial)
    else:
        products = await _manual_products(session, ctx, request.lines)
    recipes = await get_production_recipes(session, ctx, {p.recipe_id for p in products if p.recipe_id})
    items = await get_stock_items(session, ctx, {p.item_id for p in products if p.item_id})
    for product in products:
        index = product.position - 1  # the row or line it came from, pending rows counted
        # A resale item whose base unit changed after the link cannot be 1 sold = 1 written off (D4)
        if product.item_id and items[product.item_id].base_unit != BaseUnit.UN:
            field = f"rows.{index}.code" if request.source == "file" else f"lines.{index}.item_id"
            raise errors.link_target_invalid(field, errors.ITEM_NOT_IN_UNITS_MESSAGE)
    products = [
        replace(
            product,
            recipe_code=recipes[product.recipe_id].code if product.recipe_id else None,
            recipe_name=recipes[product.recipe_id].name if product.recipe_id else None,
        )
        for product in products
    ]
    requests = _requirements(products, recipes)
    if not requests and not (partial and request.source == "file"):
        raise errors.nothing_to_post()
    return Plan(
        products=products,
        requests=requests,
        coverage=compute_coverage(products, request.revenue, pending),
        warnings=_warnings(products, recipes, items),
        missing=missing_products([*products, *pending], accepted),
        pending=pending,
    )
