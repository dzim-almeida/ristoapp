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
    hold_item_references,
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
        id=item.id, name=item.name, sku=item.sku, category=item.category.name if item.category else item.group.name, unit=item.unit, is_resale=item.is_resale
    )


async def _read_recipes(session: AsyncSession, ctx: TenantContext, search: str | None, wanted: str | None) -> list[RecipeListOut]:
    found: list[RecipeListOut] = []
    for page in range(1, OPTIONS_RECIPE_PAGES_MAX + 1):
        query = ListRecipesQuery(
            recipe_type="final_dish", status="active", search=search, page=page, page_size=RECIPE_PAGE_SIZE
        )
        recipes, total = await list_recipes(session, ctx, query)
        found.extend(
            recipe
            for recipe in recipes
            if wanted is None or wanted in normalize_name(recipe.name) or wanted in normalize_name(recipe.code)
        )
        if len(found) >= OPTIONS_PER_GROUP or page * RECIPE_PAGE_SIZE >= total:
            break
    return found


async def _recipes(session: AsyncSession, ctx: TenantContext, text: str | None) -> list[RecipeListOut]:
    """Active final dishes whose normalized name or code contains the text. The recipe list also
    matches ingredients, so its result is filtered here (D1), over up to 3 pages (D2). It never
    matches the code: a text with a digit ("REC-014", "14") is also read without the list's search."""
    wanted = normalize_name(text) if text else None
    found = {recipe.id: recipe for recipe in await _read_recipes(session, ctx, text, wanted)}
    if wanted is not None and any(char.isdigit() for char in wanted):
        found |= {recipe.id: recipe for recipe in await _read_recipes(session, ctx, None, wanted)}
    ordered = sorted(found.values(), key=lambda recipe: (normalize_name(recipe.name), str(recipe.id)))
    return [
        RecipeOptionOut(id=recipe.id, code=recipe.code, name=recipe.name, category=recipe.category.name)
        for recipe in ordered[:OPTIONS_PER_GROUP]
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
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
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
    return await _listed_option(session, ctx, item.name, item_id)


async def _listed_option(session: AsyncSession, ctx: TenantContext, name: str, item_id: uuid.UUID) -> ItemOptionOut:
    """The item as the list shows it (SKU and category are not in StockItemInfo), page by page:
    many items may contain its name and sort before it."""
    page = 1
    while True:
        listed, total = await list_items(session, ctx, ListItemsQuery(search=name, status="all", page=page, page_size=100))
        for row in listed:
            if row.id == item_id:
                return _item_option(row)
        if page * 100 >= total:
            raise errors.item_not_found()  # unreachable: the item contains its own name
        page += 1
