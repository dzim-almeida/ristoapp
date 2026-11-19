"""Search of the manual entry and the resale mark at once (Sales 04 §6.4; decisions 28 and 29)."""

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    ItemListOut,
    ListItemsQuery,
    get_stock_items,
    list_items,
    mark_resale,
    normalize_name,
)
from src.modules.recipes.public import ListRecipesQuery, RecipeListOut, list_recipes
from src.modules.sales import errors
from src.modules.sales.constants import (
    OPTIONS_PER_GROUP,
    OPTIONS_RECIPE_PAGES_MAX,
    OPTIONS_SEARCH_MIN,
    RECIPE_PAGE_SIZE,
)
from src.modules.sales.schemas.options import ItemOptionOut, ProductOptionsOut, RecipeOptionOut

logger = logging.getLogger(__name__)


def _item_option(item: ItemListOut) -> ItemOptionOut:
    return ItemOptionOut(
        id=item.id, name=item.name, sku=item.sku, category=item.category.name, unit=item.unit, is_resale=item.is_resale
    )


async def _recipes(session: AsyncSession, ctx: TenantContext, text: str | None) -> list[RecipeOptionOut]:
    """Active final dishes whose normalized name or code contains the text. The recipe list also
    matches ingredients, so its result is filtered here (D1), over up to 3 pages (D2)."""
    wanted = normalize_name(text) if text else None
    found: list[RecipeListOut] = []
    for page in range(1, OPTIONS_RECIPE_PAGES_MAX + 1):
        query = ListRecipesQuery(
            recipe_type="final_dish", status="active", search=text, page=page, page_size=RECIPE_PAGE_SIZE
        )
        recipes, total = await list_recipes(session, ctx, query)
        found.extend(
            recipe
            for recipe in recipes
            if wanted is None or wanted in normalize_name(recipe.name) or wanted in normalize_name(recipe.code)
        )
        if len(found) >= OPTIONS_PER_GROUP or page * RECIPE_PAGE_SIZE >= total:
            break
    found.sort(key=lambda recipe: (normalize_name(recipe.name), str(recipe.id)))
    return [
        RecipeOptionOut(id=recipe.id, code=recipe.code, name=recipe.name, category=recipe.category.name)
        for recipe in found[:OPTIONS_PER_GROUP]
    ]


async def _items(session: AsyncSession, ctx: TenantContext, text: str | None, *, is_resale: bool) -> list[ItemOptionOut]:
    query = ListItemsQuery(
        search=text, kind=ItemKind.RAW, status="active", base_unit=BaseUnit.UN, is_resale=is_resale, page_size=OPTIONS_PER_GROUP
    )
    items, _ = await list_items(session, ctx, query)
    return [_item_option(item) for item in items]


async def search_products(session: AsyncSession, ctx: TenantContext, search: str | None) -> ProductOptionsOut:
    """Up to 20 per group, by name. Text shorter than 2 characters lists the first of each group."""
    text = (search or "").strip()
    text_or_none = text if len(text) >= OPTIONS_SEARCH_MIN else None
    return ProductOptionsOut(
        recipes=await _recipes(session, ctx, text_or_none),
        resale_items=await _items(session, ctx, text_or_none, is_resale=True),
        unmarked_items=await _items(session, ctx, text_or_none, is_resale=False),
    )


async def mark_item_as_resale(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> ItemOptionOut:
    """"Marcar como revenda e adicionar": persisted at once, even without confirming (decision 28; D3)."""
    item = (await get_stock_items(session, ctx, [item_id])).get(item_id)
    if item is None:
        raise errors.item_not_found()
    if item.kind != ItemKind.RAW or not item.is_active or item.base_unit != BaseUnit.UN:
        raise errors.item_not_markable()
    await mark_resale(session, ctx, item_id)  # idempotent, audited
    await session.commit()
    logger.info(
        "sales_item_marked_resale",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "item_id": str(item_id)},
    )
    [option] = [
        _item_option(listed)
        for listed in (await list_items(session, ctx, ListItemsQuery(search=item.name, status="all", page_size=100)))[0]
        if listed.id == item_id
    ]
    return option
