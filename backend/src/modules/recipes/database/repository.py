"""Queries and writes of the recipes module. Every function filters by company_id and none
of them commits: the transaction belongs to the use case."""

import uuid
from collections import defaultdict
from collections.abc import Collection

from sqlalchemy import bindparam, case, func, select, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID, insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.inventory.public import normalize_name
from src.modules.recipes.constants import MAX_SUB_RECIPE_LEVELS
from src.modules.recipes.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    Recipe,
    RecipeCategory,
    RecipeCodeCounter,
    RecipeItem,
)


def escape_like(value: str) -> str:
    """Make % and _ literal in an ILIKE pattern (escape character: backslash)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# --- categories -------------------------------------------------------------------------------


async def count_categories(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Active and inactive categories of the company."""
    stmt = select(func.count()).select_from(RecipeCategory).where(RecipeCategory.company_id == company_id)
    return await session.scalar(stmt) or 0


async def get_category(
    session: AsyncSession, *, company_id: uuid.UUID, category_id: uuid.UUID, for_update: bool = False
) -> RecipeCategory | None:
    stmt = select(RecipeCategory).where(RecipeCategory.id == category_id, RecipeCategory.company_id == company_id)
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt)


async def find_category_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> RecipeCategory | None:
    stmt = select(RecipeCategory).where(
        RecipeCategory.company_id == company_id, RecipeCategory.normalized_name == normalized_name
    )
    return await session.scalar(stmt)


async def list_categories(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    is_active: bool | None,
    params: PaginationParams,
) -> tuple[list[RecipeCategory], int]:
    stmt = select(RecipeCategory).where(RecipeCategory.company_id == company_id)
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        stmt = stmt.where(RecipeCategory.normalized_name.ilike(pattern, escape="\\"))
    if is_active is not None:
        stmt = stmt.where(RecipeCategory.is_active.is_(is_active))

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(
        case((RecipeCategory.is_active, 0), else_=1),  # active first
        RecipeCategory.normalized_name,
        RecipeCategory.id,
    )
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


async def list_active_categories(session: AsyncSession, *, company_id: uuid.UUID) -> list[RecipeCategory]:
    stmt = (
        select(RecipeCategory)
        .where(RecipeCategory.company_id == company_id, RecipeCategory.is_active.is_(True))
        .order_by(RecipeCategory.normalized_name, RecipeCategory.id)
    )
    return list(await session.scalars(stmt))


async def add_category(session: AsyncSession, category: RecipeCategory) -> RecipeCategory:
    session.add(category)
    await session.flush()
    return category


async def insert_categories_skipping_existing(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, names: list[str]
) -> list[RecipeCategory]:
    """Safe under concurrency: a name inserted meanwhile is simply not returned."""
    if not names:
        return []
    stmt = (
        insert(RecipeCategory)
        .values(
            [
                {
                    "company_id": company_id,
                    "created_by": created_by,
                    "name": name,
                    "normalized_name": normalize_name(name),
                }
                for name in names
            ]
        )
        .on_conflict_do_nothing(constraint=CATEGORY_UNIQUE_NAME_CONSTRAINT)
        .returning(RecipeCategory)
    )
    result = await session.scalars(stmt, execution_options={"populate_existing": True})
    return list(result)


async def delete_category(session: AsyncSession, category: RecipeCategory) -> None:
    await session.delete(category)
    await session.flush()


async def count_recipes_by_category(
    session: AsyncSession, *, company_id: uuid.UUID, category_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Active and inactive recipes per category; categories without recipes are absent."""
    if not category_ids:
        return {}
    stmt = (
        select(Recipe.category_id, func.count())
        .where(Recipe.company_id == company_id, Recipe.category_id.in_(category_ids))
        .group_by(Recipe.category_id)
    )
    return {category_id: count for category_id, count in (await session.execute(stmt)).all()}


# --- recipes (Tech-spec 02) -------------------------------------------------------------------


async def lock_company_recipes(session: AsyncSession, *, company_id: uuid.UUID) -> None:
    """Serializes every recipe write of a company until the commit (Tech-spec 03 D2): two
    edits can't build a cycle or pass the depth limit together."""
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"recipes:{company_id}", 0))))


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Never reused, even when the transaction of a lower number fails after the upsert
    (a gap is accepted, decision 14)."""
    stmt = (
        insert(RecipeCodeCounter)
        .values(company_id=company_id, last_number=1)
        .on_conflict_do_update(
            index_elements=[RecipeCodeCounter.company_id],
            set_={"last_number": RecipeCodeCounter.last_number + 1},
        )
        .returning(RecipeCodeCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()


_IDS = ARRAY(UUID(as_uuid=True))

# The depth guard stops even a cycle that a bug let in (PDF, "Modelagem BOM")
_CLOSURE_DOWN = text(
    """
    WITH RECURSIVE down(recipe_id, depth) AS (
        SELECT r.id, 0 FROM recipes r WHERE r.company_id = :company_id AND r.id = ANY(:roots)
        UNION
        SELECT child.id, down.depth + 1
        FROM down
        JOIN recipe_items ri ON ri.recipe_id = down.recipe_id
        JOIN recipes child ON child.inventory_item_id = ri.inventory_item_id AND child.company_id = :company_id
        WHERE down.depth <= :max_levels
    )
    SELECT DISTINCT recipe_id FROM down
    """
).bindparams(bindparam("roots", type_=_IDS))

# Every distance at which a recipe uses the items: UNION keeps one row per (recipe, depth)
_WHERE_USED = text(
    """
    WITH RECURSIVE up(recipe_id, depth) AS (
        SELECT ri.recipe_id, 1 FROM recipe_items ri
        WHERE ri.company_id = :company_id AND ri.inventory_item_id = ANY(:items)
        UNION
        SELECT ri.recipe_id, up.depth + 1
        FROM up
        JOIN recipes r ON r.id = up.recipe_id AND r.inventory_item_id IS NOT NULL
        JOIN recipe_items ri ON ri.inventory_item_id = r.inventory_item_id AND ri.company_id = :company_id
        WHERE up.depth <= :max_levels
    )
    SELECT recipe_id, min(depth), max(depth) FROM up GROUP BY recipe_id
    """
).bindparams(bindparam("items", type_=_IDS))


async def closure_down(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """The given recipes and every sub-recipe they use, at any level (explosion)."""
    if not recipe_ids:
        return set()
    params = {"company_id": company_id, "roots": list(recipe_ids), "max_levels": MAX_SUB_RECIPE_LEVELS}
    return set((await session.scalars(_CLOSURE_DOWN, params)).all())


async def _where_used_distances(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, int]]:
    if not item_ids:
        return {}
    params = {"company_id": company_id, "items": list(item_ids), "max_levels": MAX_SUB_RECIPE_LEVELS}
    rows = (await session.execute(_WHERE_USED, params)).all()
    return {recipe_id: (shortest, longest) for recipe_id, shortest, longest in rows}


async def where_used(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Recipes that use the items directly or through sub-recipes, with the shortest
    distance (1 = uses an item directly). Used for the ingredient search, the usages of a
    sub-recipe and the depth above a sub-recipe."""
    distances = await _where_used_distances(session, company_id=company_id, item_ids=item_ids)
    return {recipe_id: shortest for recipe_id, (shortest, _) in distances.items()}


async def where_used_longest(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """As where_used, with the longest distance: the levels above a sub-recipe follow the
    longest chain, even when a shorter one reaches the same recipe."""
    distances = await _where_used_distances(session, company_id=company_id, item_ids=item_ids)
    return {recipe_id: longest for recipe_id, (_, longest) in distances.items()}


async def load_recipes(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Recipe]:
    if not recipe_ids:
        return {}
    stmt = select(Recipe).where(Recipe.company_id == company_id, Recipe.id.in_(list(recipe_ids)))
    return {recipe.id: recipe for recipe in await session.scalars(stmt)}


async def load_lines(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[RecipeItem]]:
    """Lines by recipe, by position; recipes without lines are absent."""
    if not recipe_ids:
        return {}
    stmt = (
        select(RecipeItem)
        .where(RecipeItem.company_id == company_id, RecipeItem.recipe_id.in_(list(recipe_ids)))
        .order_by(RecipeItem.recipe_id, RecipeItem.position)
    )
    lines: dict[uuid.UUID, list[RecipeItem]] = defaultdict(list)
    for line in await session.scalars(stmt):
        lines[line.recipe_id].append(line)
    return dict(lines)


async def recipes_by_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, uuid.UUID]:
    """Item -> the sub-recipe it belongs to; raw items are absent."""
    if not item_ids:
        return {}
    stmt = select(Recipe.inventory_item_id, Recipe.id).where(
        Recipe.company_id == company_id, Recipe.inventory_item_id.in_(list(item_ids))
    )
    return {item_id: recipe_id for item_id, recipe_id in (await session.execute(stmt)).all()}
