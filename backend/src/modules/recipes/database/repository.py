"""Queries and writes of the recipes module. Every function filters by company_id and none
of them commits: the transaction belongs to the use case."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence

from sqlalchemy import Row, and_, bindparam, case, delete, exists, func, or_, select, text, tuple_
from sqlalchemy.dialects.postgresql import ARRAY, UUID, insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.inventory.public import normalize_name
from src.modules.recipes.constants import MAX_SUB_RECIPE_LEVELS
from src.modules.recipes.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    Recipe,
    RecipeAuditLog,
    RecipeCategory,
    RecipeCategoryGroup,
    RecipeGroup,
    RecipeShelfLife,
    RecipeCodeCounter,
    RecipeItem,
    RecipeStep,
    RecipeType,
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
    group: RecipeGroup | None = None,
) -> tuple[list[RecipeCategory], int]:
    stmt = select(RecipeCategory).where(RecipeCategory.company_id == company_id)
    if group is not None:
        stmt = stmt.where(_linked_to(company_id, group))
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


async def list_active_categories(
    session: AsyncSession, *, company_id: uuid.UUID, group: RecipeGroup | None = None
) -> list[RecipeCategory]:
    stmt = (
        select(RecipeCategory)
        .where(RecipeCategory.company_id == company_id, RecipeCategory.is_active.is_(True))
        .order_by(RecipeCategory.normalized_name, RecipeCategory.id)
    )
    if group is not None:
        stmt = stmt.where(_linked_to(company_id, group))
    return list(await session.scalars(stmt))


async def list_categories_with_groups(
    session: AsyncSession, *, company_id: uuid.UUID
) -> list[tuple[RecipeCategory, frozenset[RecipeGroup]]]:
    """Every category of the company, active or not, by name, with its groups. One query (Tech-spec 26)."""
    stmt = (
        select(RecipeCategory, RecipeCategoryGroup.recipe_group)
        .outerjoin(
            RecipeCategoryGroup,
            and_(RecipeCategoryGroup.category_id == RecipeCategory.id, RecipeCategoryGroup.company_id == company_id),
        )
        .where(RecipeCategory.company_id == company_id)
        .order_by(RecipeCategory.normalized_name, RecipeCategory.id)
    )
    categories: dict[uuid.UUID, RecipeCategory] = {}
    groups: dict[uuid.UUID, set[RecipeGroup]] = defaultdict(set)
    for category, group in (await session.execute(stmt)).all():
        categories[category.id] = category
        if group is not None:
            groups[category.id].add(RecipeGroup(group))
    return [(category, frozenset(groups[category.id])) for category in categories.values()]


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


# --- category groups (Tech-spec 20) ----------------------------------------------------------


def _linked_to(company_id: uuid.UUID, group: RecipeGroup):
    return exists().where(
        RecipeCategoryGroup.company_id == company_id,
        RecipeCategoryGroup.category_id == RecipeCategory.id,
        RecipeCategoryGroup.recipe_group == group,
    )


async def lock_recipe_group(session: AsyncSession, *, company_id: uuid.UUID, group: RecipeGroup) -> None:
    """Serializes the links of one group of the company until the commit (the limit of 15)."""
    key = f"recipe_category_groups:{company_id}:{group}"
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))


async def count_group_links(session: AsyncSession, *, company_id: uuid.UUID, group: RecipeGroup) -> int:
    stmt = select(func.count()).select_from(RecipeCategoryGroup).where(
        RecipeCategoryGroup.company_id == company_id, RecipeCategoryGroup.recipe_group == group
    )
    return await session.scalar(stmt) or 0


async def groups_of_categories(
    session: AsyncSession, *, company_id: uuid.UUID, category_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[RecipeGroup]]:
    """The groups of each category, dish before production; one query per response."""
    if not category_ids:
        return {}
    stmt = select(RecipeCategoryGroup.category_id, RecipeCategoryGroup.recipe_group).where(
        RecipeCategoryGroup.company_id == company_id, RecipeCategoryGroup.category_id.in_(category_ids)
    )
    found: dict[uuid.UUID, set[RecipeGroup]] = defaultdict(set)
    for category_id, group in (await session.execute(stmt)).all():
        found[category_id].add(RecipeGroup(group))
    order = list(RecipeGroup)
    return {category_id: sorted(groups, key=order.index) for category_id, groups in found.items()}


async def is_linked_for_share(
    session: AsyncSession, *, company_id: uuid.UUID, category_id: uuid.UUID, group: RecipeGroup
) -> bool:
    """The link, read FOR SHARE: an unlink waits for the recipe write to commit (§6.1)."""
    stmt = (
        select(RecipeCategoryGroup.id)
        .where(
            RecipeCategoryGroup.company_id == company_id,
            RecipeCategoryGroup.category_id == category_id,
            RecipeCategoryGroup.recipe_group == group,
        )
        .with_for_update(read=True)
    )
    return await session.scalar(stmt) is not None


async def lock_category_links_for_share(
    session: AsyncSession, *, company_id: uuid.UUID, links: Collection[tuple[uuid.UUID, RecipeGroup]]
) -> set[tuple[uuid.UUID, RecipeGroup]]:
    """As is_linked_for_share, for the recipes of an import: the links that exist, in one query
    (Tech-spec 27). Ordered, so two imports never lock them in opposite orders."""
    stmt = (
        select(RecipeCategoryGroup)
        .where(
            RecipeCategoryGroup.company_id == company_id,
            tuple_(RecipeCategoryGroup.category_id, RecipeCategoryGroup.recipe_group).in_(list(links)),
        )
        .order_by(RecipeCategoryGroup.id)
        .with_for_update(read=True)
    )
    return {(link.category_id, RecipeGroup(link.recipe_group)) for link in await session.scalars(stmt)}


async def add_group_links(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, links: list[tuple[uuid.UUID, RecipeGroup]]
) -> None:
    for category_id, group in links:
        session.add(
            RecipeCategoryGroup(company_id=company_id, created_by=created_by, category_id=category_id, recipe_group=group)
        )
    await session.flush()


async def delete_group_link(
    session: AsyncSession, *, company_id: uuid.UUID, category_id: uuid.UUID, group: RecipeGroup
) -> bool:
    """False when there was no link."""
    stmt = (
        delete(RecipeCategoryGroup)
        .where(
            RecipeCategoryGroup.company_id == company_id,
            RecipeCategoryGroup.category_id == category_id,
            RecipeCategoryGroup.recipe_group == group,
        )
        .returning(RecipeCategoryGroup.id)
    )
    return (await session.execute(stmt)).first() is not None


async def count_recipes_of_type_in_category(
    session: AsyncSession, *, company_id: uuid.UUID, category_id: uuid.UUID, recipe_type: RecipeType
) -> int:
    """Active and inactive recipes of the type in the category."""
    stmt = select(func.count()).select_from(Recipe).where(
        Recipe.company_id == company_id, Recipe.category_id == category_id, Recipe.recipe_type == recipe_type
    )
    return await session.scalar(stmt) or 0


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
    stmt = (
        select(Recipe)
        .where(Recipe.company_id == company_id, Recipe.id.in_(list(recipe_ids)))
        .execution_options(populate_existing=True)  # values as stored, also after a write
    )
    return {recipe.id: recipe for recipe in await session.scalars(stmt)}


async def load_recipes_with_category(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_ids: Collection[uuid.UUID]
) -> list[tuple[Recipe, str]]:
    """Recipes of the company with their category name, in one query (Tech-spec 09)."""
    if not recipe_ids:
        return []
    stmt = (
        select(Recipe, RecipeCategory.name)
        .join(RecipeCategory, RecipeCategory.id == Recipe.category_id)
        .where(Recipe.company_id == company_id, Recipe.id.in_(list(recipe_ids)))
        .execution_options(populate_existing=True)
    )
    return list((await session.execute(stmt)).tuples().all())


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
        .execution_options(populate_existing=True)
    )
    lines: dict[uuid.UUID, list[RecipeItem]] = defaultdict(list)
    for line in await session.scalars(stmt):
        lines[line.recipe_id].append(line)
    return dict(lines)


async def lines_using_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, for_update: bool = False
) -> list[tuple[RecipeItem, Recipe]]:
    """The lines that use an item, with their recipes, inactive ones too, by name (Tech-spec 23)."""
    stmt = (
        select(RecipeItem, Recipe)
        .join(Recipe, Recipe.id == RecipeItem.recipe_id)
        .where(RecipeItem.company_id == company_id, RecipeItem.inventory_item_id == item_id)
        .order_by(Recipe.normalized_name, Recipe.id)
        .execution_options(populate_existing=True)
    )
    if for_update:
        stmt = stmt.with_for_update()
    return [(line, recipe) for line, recipe in (await session.execute(stmt)).all()]


async def recipes_using_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[Recipe]:
    """The recipes with the item on a line of their own, inactive ones too, by name (Tech-spec 33)."""
    stmt = (
        select(Recipe)
        .join(RecipeItem, RecipeItem.recipe_id == Recipe.id)
        .where(
            RecipeItem.company_id == company_id,
            RecipeItem.inventory_item_id == item_id,
            Recipe.company_id == company_id,
        )
        .order_by(Recipe.normalized_name, Recipe.id)
    )
    return list(await session.scalars(stmt))


async def delete_recipe(session: AsyncSession, recipe: Recipe) -> None:
    """Lines, steps and shelf lives go by the database cascade. A plain DELETE, as the item's."""
    await session.execute(delete(Recipe).where(Recipe.id == recipe.id, Recipe.company_id == recipe.company_id))
    session.expunge(recipe)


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


async def get_recipe(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_id: uuid.UUID, for_update: bool = False
) -> Recipe | None:
    stmt = select(Recipe).where(Recipe.id == recipe_id, Recipe.company_id == company_id)
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def find_recipe_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> Recipe | None:
    stmt = select(Recipe).where(Recipe.company_id == company_id, Recipe.normalized_name == normalized_name)
    return await session.scalar(stmt)


async def list_recipe_names(session: AsyncSession, *, company_id: uuid.UUID) -> Sequence[Row]:
    """id, normalized_name, recipe_type and is_active of every recipe (Tech-spec 26 §6.5)."""
    stmt = select(Recipe.id, Recipe.normalized_name, Recipe.recipe_type, Recipe.is_active).where(
        Recipe.company_id == company_id
    )
    return (await session.execute(stmt)).all()


async def load_steps(session: AsyncSession, *, company_id: uuid.UUID, recipe_id: uuid.UUID) -> list[RecipeStep]:
    stmt = (
        select(RecipeStep)
        .where(RecipeStep.company_id == company_id, RecipeStep.recipe_id == recipe_id)
        .order_by(RecipeStep.position)
    )
    return list(await session.scalars(stmt))


async def replace_lines(session: AsyncSession, recipe: Recipe, lines: list[RecipeItem]) -> None:
    """The composition is replaced whole (Tech-spec 03 D5): nobody refers to a line by id."""
    await session.execute(
        delete(RecipeItem).where(RecipeItem.company_id == recipe.company_id, RecipeItem.recipe_id == recipe.id)
    )
    session.add_all(lines)
    await session.flush()


async def replace_steps(session: AsyncSession, recipe: Recipe, texts: list[str]) -> None:
    await session.execute(
        delete(RecipeStep).where(RecipeStep.company_id == recipe.company_id, RecipeStep.recipe_id == recipe.id)
    )
    add_steps(session, recipe, texts)
    await session.flush()


def add_steps(session: AsyncSession, recipe: Recipe, texts: list[str]) -> None:
    """The steps of a recipe that has none; the caller flushes."""
    session.add_all(
        RecipeStep(company_id=recipe.company_id, recipe_id=recipe.id, position=position, text=step)
        for position, step in enumerate(texts)
    )


async def serving_containers(session: AsyncSession, *, company_id: uuid.UUID, limit: int = 20) -> list[str]:
    """The most used first, then by name (tech-spec decision 24)."""
    count = func.count()
    stmt = (
        select(Recipe.serving_container)
        .where(Recipe.company_id == company_id, Recipe.serving_container.is_not(None))
        .group_by(Recipe.serving_container)
        .order_by(count.desc(), Recipe.serving_container)
        .limit(limit)
    )
    return list(await session.scalars(stmt))



# --- history (Tech-spec 32) -------------------------------------------------------------------


def add_audit_log(session: AsyncSession, log: RecipeAuditLog) -> None:
    """No flush of its own: an import adds one per recipe and they go in one batch."""
    session.add(log)


async def list_recipe_history(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_id: uuid.UUID, params: PaginationParams
) -> tuple[list[RecipeAuditLog], int]:
    """Newest first."""
    stmt = select(RecipeAuditLog).where(
        RecipeAuditLog.company_id == company_id, RecipeAuditLog.recipe_id == recipe_id
    )
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(RecipeAuditLog.created_at.desc(), RecipeAuditLog.id.desc())
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


# --- list (Tech-spec 04) ----------------------------------------------------------------------


async def list_recipes(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    ingredient_recipe_ids: Collection[uuid.UUID],
    category_id: uuid.UUID | None,
    recipe_type: RecipeType | None,
    is_active: bool | None,
    params: PaginationParams | None,
) -> tuple[list[tuple[Recipe, RecipeCategory]], int]:
    """Recipes with their category, active first, then by name. Without params, every
    filtered recipe (the health filter pages in Python, Tech-spec 04 D2)."""
    stmt = (
        select(Recipe, RecipeCategory)
        .join(RecipeCategory, RecipeCategory.id == Recipe.category_id)
        .where(Recipe.company_id == company_id)
    )
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        matches = [
            Recipe.normalized_name.ilike(pattern, escape="\\"),
            RecipeCategory.normalized_name.ilike(pattern, escape="\\"),
        ]
        if ingredient_recipe_ids:
            matches.append(Recipe.id.in_(list(ingredient_recipe_ids)))
        stmt = stmt.where(or_(*matches))
    if category_id is not None:
        stmt = stmt.where(Recipe.category_id == category_id)
    if recipe_type is not None:
        stmt = stmt.where(Recipe.recipe_type == recipe_type)
    if is_active is not None:
        stmt = stmt.where(Recipe.is_active.is_(is_active))

    ordered = stmt.order_by(case((Recipe.is_active, 0), else_=1), Recipe.normalized_name, Recipe.id)
    if params is None:
        rows = [(recipe, category) for recipe, category in (await session.execute(ordered)).all()]
        return rows, len(rows)
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    result = await session.execute(ordered.limit(params.page_size).offset(params.offset))
    return [(recipe, category) for recipe, category in result.all()], total


async def count_active_recipes(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_type: RecipeType | None = None
) -> int:
    stmt = select(func.count()).select_from(Recipe).where(Recipe.company_id == company_id, Recipe.is_active.is_(True))
    if recipe_type is not None:
        stmt = stmt.where(Recipe.recipe_type == recipe_type)
    return await session.scalar(stmt) or 0


async def count_recipes_by_type(session: AsyncSession, *, company_id: uuid.UUID) -> dict[RecipeType, int]:
    """Active and inactive recipes of each type, both always present (Tech-spec 20 Revision 1)."""
    stmt = select(Recipe.recipe_type, func.count()).where(Recipe.company_id == company_id).group_by(Recipe.recipe_type)
    counts = {recipe_type: 0 for recipe_type in RecipeType}
    for recipe_type, count in (await session.execute(stmt)).all():
        counts[RecipeType(recipe_type)] = count
    return counts


async def count_active_sub_recipes_without_shelf_life(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(Recipe).where(
        Recipe.company_id == company_id,
        Recipe.is_active.is_(True),
        Recipe.recipe_type == RecipeType.SUB_RECIPE,
        ~exists().where(RecipeShelfLife.company_id == company_id, RecipeShelfLife.recipe_id == Recipe.id),
    )
    return await session.scalar(stmt) or 0


async def active_final_dish_ids(session: AsyncSession, *, company_id: uuid.UUID) -> list[uuid.UUID]:
    stmt = select(Recipe.id).where(
        Recipe.company_id == company_id,
        Recipe.is_active.is_(True),
        Recipe.recipe_type == RecipeType.FINAL_DISH,
    )
    return list(await session.scalars(stmt))


async def active_recipe_ids(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_type: RecipeType | None = None
) -> list[uuid.UUID]:
    """Of one type, or every one."""
    stmt = select(Recipe.id).where(Recipe.company_id == company_id, Recipe.is_active.is_(True))
    if recipe_type is not None:
        stmt = stmt.where(Recipe.recipe_type == recipe_type)
    return list(await session.scalars(stmt))


async def recipe_ids_in_category(
    session: AsyncSession, *, company_id: uuid.UUID, category_id: uuid.UUID
) -> list[uuid.UUID]:
    stmt = select(Recipe.id).where(Recipe.company_id == company_id, Recipe.category_id == category_id)
    return list(await session.scalars(stmt))


async def get_recipe_by_item(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> Recipe | None:
    """The sub-recipe of a semi-prepared item."""
    stmt = select(Recipe).where(Recipe.company_id == company_id, Recipe.inventory_item_id == item_id)
    return await session.scalar(stmt)


async def recipe_types_using_items(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> list[tuple[uuid.UUID, str]]:
    """Distinct (item, recipe type) of the active recipes whose lines use the item (Tech-spec 17)."""
    if not item_ids:
        return []
    stmt = (
        select(RecipeItem.inventory_item_id, Recipe.recipe_type)
        .join(Recipe, Recipe.id == RecipeItem.recipe_id)
        .where(
            RecipeItem.company_id == company_id,
            RecipeItem.inventory_item_id.in_(list(item_ids)),
            Recipe.company_id == company_id,
            Recipe.is_active.is_(True),
        )
        .distinct()
    )
    return list((await session.execute(stmt)).tuples().all())
