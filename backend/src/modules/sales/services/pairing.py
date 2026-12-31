"""Pairing of the report's products with their destinations (Sales 03 §6.5; decisions 12, 20 and
25 to 27). Nothing here writes: links are saved by services/links.py."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    ItemListOut,
    ListItemsQuery,
    StockItemInfo,
    get_stock_items,
    list_items,
    normalize_name,
)
from src.modules.recipes.public import (
    ListRecipesQuery,
    ProductionRecipe,
    RecipeListOut,
    get_production_recipes,
    list_recipes,
)
from src.modules.sales import constants, errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget, SaleProductLink
from src.modules.sales.schemas.links import (
    CoverageOut,
    CoverageShare,
    ItemTargetOut,
    LinkOut,
    ProductOut,
    ProductRowIn,
    RecipeTargetOut,
    ResolveCountsOut,
    ResolveOut,
    SuggestionOut,
)
from src.modules.sales.services.codes import normalize_product_code
from src.modules.sales.services.similarity import Candidate, best_match, trigrams

_PERCENT = Decimal("0.1")


# --- link output ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Targets:
    """The recipes and items of a set of links, read once through the public contracts."""

    recipes: dict[uuid.UUID, ProductionRecipe]
    items: dict[uuid.UUID, StockItemInfo]


async def read_targets(session: AsyncSession, ctx: TenantContext, links: Sequence[SaleProductLink]) -> Targets:
    recipe_ids = {link.recipe_id for link in links if link.recipe_id is not None}
    item_ids = {link.item_id for link in links if link.item_id is not None}
    return Targets(
        recipes=await get_production_recipes(session, ctx, recipe_ids) if recipe_ids else {},
        items=await get_stock_items(session, ctx, item_ids) if item_ids else {},
    )


def recipe_target(recipe: ProductionRecipe | RecipeListOut) -> RecipeTargetOut:
    return RecipeTargetOut(id=recipe.id, code=recipe.code, name=recipe.name, is_active=recipe.is_active)


def item_target(item: StockItemInfo | ItemListOut) -> ItemTargetOut:
    return ItemTargetOut(id=item.id, name=item.name, unit=item.unit, is_active=item.is_active)


def link_out(link: SaleProductLink, targets: Targets) -> LinkOut:
    """The link as the screen shows it. A target made inactive (or no longer resale) keeps the link
    working, with a warning (decision 12; D3)."""
    recipe = targets.recipes.get(link.recipe_id) if link.recipe_id else None
    item = targets.items.get(link.item_id) if link.item_id else None
    warning = None
    if recipe is not None and not recipe.is_active:
        warning = "RECIPE_INACTIVE"
    elif item is not None and not item.is_active:
        warning = "ITEM_INACTIVE"
    elif item is not None and not item.is_resale:
        warning = "ITEM_NOT_RESALE"
    return LinkOut(
        id=link.id,
        code=link.product_code,
        key=link.product_key,
        name=link.product_name,
        target_kind=LinkTarget(link.target_kind),
        recipe=recipe_target(recipe) if recipe else None,
        item=item_target(item) if item else None,
        warning=warning,
    )


# --- rules (pure) --------------------------------------------------------------------------------


def check_keys(rows: Sequence[ProductRowIn]) -> list[str]:
    """The link keys, refusing a list that repeats one (decision 20)."""
    keys = [normalize_product_code(row.code) for row in rows]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise errors.import_duplicated_codes(repeated[: constants.IMPORT_DUPLICATED_CODES_SHOWN])
    return keys


def is_no_value(row: ProductRowIn) -> bool:
    return row.unit_price is None and row.revenue is None


def ignore_suggestion(row: ProductRowIn) -> SuggestionOut | None:
    """Markers of the report: "R$ 0,01" and a name between parentheses (decision 25; D2)."""
    reason = None
    if row.unit_price == constants.PLACEHOLDER_PRICE:
        reason = "PLACEHOLDER_PRICE"
    elif row.name.startswith("(") and row.name.endswith(")"):
        reason = "PLACEHOLDER_NAME"
    if reason is None:
        return None
    return SuggestionOut(kind="ignore", recipe=None, item=None, similarity=None, confidence="high", reason=reason)


def recipe_candidates(recipes: Sequence[RecipeListOut]) -> list[Candidate[RecipeListOut]]:
    return [Candidate(r, r.name, trigrams(r.name), (0, len(r.code), r.code, str(r.id))) for r in recipes]


def item_candidates(items: Sequence[ItemListOut]) -> list[Candidate[ItemListOut]]:
    """Ranked after every dish on a tie: a dish may hold the resale item, never the opposite (Sales 34 D1)."""
    return [Candidate(i, i.name, trigrams(i.name), (1, len(i.name), i.name, str(i.id))) for i in items]


def name_suggestion(name: str, candidates: Sequence[Candidate]) -> SuggestionOut | None:
    """The closest active dish or resale item (Sales 34 §6.2)."""
    found = best_match(trigrams(name), candidates)
    if found is None:
        return None
    candidate, similarity = found
    same = normalize_name(name) == normalize_name(candidate.name)
    target = candidate.target
    is_recipe = isinstance(target, RecipeListOut)
    return SuggestionOut(
        kind="recipe" if is_recipe else "resale_item",
        recipe=recipe_target(target) if is_recipe else None,
        item=None if is_recipe else item_target(target),
        similarity=Decimal("1.000") if same else similarity,
        confidence="high" if same or similarity >= constants.SUGGESTION_HIGH else "review",
        reason="SAME_NAME" if same else "SIMILAR_NAME",
    )


def inactive_match(name: str, candidates: Sequence[Candidate[RecipeListOut]]) -> RecipeTargetOut | None:
    """The inactive dish that explains a product without a sure suggestion (decision 253)."""
    found = best_match(trigrams(name), candidates)
    if found is None or found[1] < constants.SUGGESTION_HIGH:
        return None
    return recipe_target(found[0].target)


def ordering_key(product: ProductOut) -> tuple:
    """No value first; then the larger revenue (or quantity, without value), the larger quantity,
    the normalized name and the key (§6.5 step 6)."""
    weight = product.quantity if product.no_value else (product.revenue or Decimal(0))
    return (not product.no_value, -weight, -product.quantity, normalize_name(product.name), product.key)


def share(covered: Decimal, total: Decimal) -> CoverageShare:
    percent = None
    if total > 0:
        percent = (covered / total * 100).quantize(_PERCENT, rounding=ROUND_HALF_UP)
    return CoverageShare(covered=covered, total=total, percent=percent)


def coverage_of(entries: Sequence[tuple[bool, Decimal, Decimal | None]]) -> CoverageOut:
    """(covered, quantity, revenue) per product. Revenue only over the rows that have it (D7)."""
    return CoverageOut(
        revenue=share(
            sum((revenue for covered, _, revenue in entries if covered and revenue is not None), Decimal("0.00")),
            sum((revenue for _, _, revenue in entries if revenue is not None), Decimal("0.00")),
        ),
        units=share(
            sum((quantity for covered, quantity, _ in entries if covered), Decimal("0.000")),
            sum((quantity for _, quantity, _ in entries), Decimal("0.000")),
        ),
    )


def coverage(products: Sequence[ProductOut]) -> CoverageOut:
    """What a recipe or a resale item covers; ignore, suggestion and pending do not (decision 25)."""
    return coverage_of([(p.status == "linked", p.quantity, p.revenue) for p in products])


def counts(products: Sequence[ProductOut]) -> ResolveCountsOut:
    by_status = {status: sum(1 for p in products if p.status == status) for status in ("linked", "ignored", "suggested", "pending")}
    return ResolveCountsOut(total=len(products), **by_status)


# --- use case ------------------------------------------------------------------------------------


async def final_dishes(session: AsyncSession, ctx: TenantContext, status: str = "active") -> list[RecipeListOut]:
    """The final dishes of the company in a status, page by page up to RECIPE_PAGES_MAX (D8)."""
    recipes: list[RecipeListOut] = []
    for page in range(1, constants.RECIPE_PAGES_MAX + 1):
        query = ListRecipesQuery(recipe_type="final_dish", status=status, page=page, page_size=constants.RECIPE_PAGE_SIZE)
        found, total = await list_recipes(session, ctx, query)
        recipes.extend(found)
        if len(recipes) >= total or not found:
            break
    return recipes


async def resale_items(session: AsyncSession, ctx: TenantContext) -> list[ItemListOut]:
    """The active resale items in units, the same query of the manual entry, up to RESALE_PAGES_MAX."""
    items: list[ItemListOut] = []
    for page in range(1, constants.RESALE_PAGES_MAX + 1):
        query = ListItemsQuery(
            kind=ItemKind.RAW,
            status="active",
            base_unit=BaseUnit.UN,
            is_resale=True,
            page=page,
            page_size=constants.RESALE_PAGE_SIZE,
        )
        found, total = await list_items(session, ctx, query)
        items.extend(found)
        if len(items) >= total or not found:
            break
    return items


async def resolve_products(session: AsyncSession, ctx: TenantContext, rows: Sequence[ProductRowIn]) -> ResolveOut:
    keys = check_keys(rows)
    links = await repository.links_by_keys(session, company_id=ctx.company_id, keys=keys)
    targets = await read_targets(session, ctx, list(links.values()))
    ignores = {key: ignore_suggestion(row) for key, row in zip(keys, rows, strict=True) if key not in links}
    # Dishes and items are read only when some row may get a suggestion (case 35)
    candidates: list[Candidate] = []
    if any(suggestion is None for suggestion in ignores.values()):
        candidates = recipe_candidates(await final_dishes(session, ctx)) + item_candidates(await resale_items(session, ctx))
    inactive: list[Candidate[RecipeListOut]] | None = None  # read once, and only if some row needs it
    products = []
    for key, row in zip(keys, rows, strict=True):
        link = links.get(key)
        suggestion = None
        inactive_recipe = None
        if link is not None:
            status = "ignored" if link.target_kind == LinkTarget.IGNORE else "linked"
        else:
            suggestion = ignores[key] or name_suggestion(row.name, candidates)
            status = "suggested" if suggestion else "pending"
            if suggestion is None or suggestion.confidence != "high":
                if inactive is None:
                    inactive = recipe_candidates(await final_dishes(session, ctx, "inactive"))
                inactive_recipe = inactive_match(row.name, inactive)
        products.append(
            ProductOut(
                code=row.code,
                key=key,
                name=row.name,
                quantity=row.quantity,
                unit_price=row.unit_price,
                revenue=row.revenue,
                no_value=is_no_value(row),
                status=status,
                link=link_out(link, targets) if link else None,
                suggestion=suggestion,
                inactive_recipe=inactive_recipe,
            )
        )
    products.sort(key=ordering_key)
    return ResolveOut(products=products, coverage=coverage(products), counts=counts(products))


def check_recipe_target(recipe: ProductionRecipe | None, *, field: str = "recipe_id") -> ProductionRecipe:
    """An active final dish of the company (decisions 12 and 25)."""
    if recipe is None or not recipe.is_active or recipe.recipe_type != "final_dish":
        raise errors.link_target_invalid(field, errors.RECIPE_TARGET_MESSAGE)
    return recipe


def check_item_target(item: StockItemInfo | None, *, may_mark: bool, field: str = "item_id") -> StockItemInfo:
    """An active raw item in units that is (or will be marked as) a resale item (decision 28;
    Sales 03 revision 1)."""
    if item is None or not item.is_active or item.kind != ItemKind.RAW:
        raise errors.link_target_invalid(field, errors.ITEM_TARGET_MESSAGE)
    if item.base_unit != BaseUnit.UN:
        raise errors.link_target_invalid(field, errors.ITEM_NOT_IN_UNITS_MESSAGE)
    if not item.is_resale and not may_mark:
        raise errors.link_target_invalid(field, errors.ITEM_NOT_RESALE_MESSAGE)
    return item
