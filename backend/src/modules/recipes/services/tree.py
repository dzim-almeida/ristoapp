"""Rules of the recipe tree: circular reference and depth (Tech-spec 02 §6.6, decision 15).

Height of a recipe = sub-recipes in the longest chain below it (raw items only -> 0).
Levels above a sub-recipe = sub-recipes in the longest chain of sub-recipes that use it
(the final dish on top is not a sub-recipe level).
"""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.recipes import errors
from src.modules.recipes.constants import MAX_SUB_RECIPE_LEVELS
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeType


@dataclass(frozen=True, slots=True)
class RecipeRef:
    """A saved recipe being edited."""

    id: uuid.UUID
    recipe_type: RecipeType
    inventory_item_id: uuid.UUID | None


@dataclass(frozen=True, slots=True)
class DraftLineRef:
    """A line of the request: its index in the sent list and its item."""

    index: int
    item_id: uuid.UUID


class _SavedTree:
    """The saved graph below some sub-recipes: recipe -> the sub-recipes its lines use."""

    def __init__(self, names: dict[uuid.UUID, str], children: dict[uuid.UUID, list[uuid.UUID]]) -> None:
        self.names = names
        self.children = children
        self._heights: dict[uuid.UUID, int] = {}

    def path(self, start: uuid.UUID, target: uuid.UUID) -> list[uuid.UUID] | None:
        """A path start -> ... -> target, by depth-first search in line order."""
        stack: list[tuple[uuid.UUID, list[uuid.UUID]]] = [(start, [start])]
        seen: set[uuid.UUID] = set()
        while stack:
            node, path = stack.pop()
            if node == target:
                return path
            if node in seen:
                continue
            seen.add(node)
            for child in reversed(self.children.get(node, [])):
                stack.append((child, [*path, child]))
        return None

    def height(self, recipe_id: uuid.UUID, visiting: frozenset[uuid.UUID] = frozenset()) -> int:
        if recipe_id in self._heights:
            return self._heights[recipe_id]
        if recipe_id in visiting:
            return 0  # a saved cycle can't happen; never loop on one
        below = [self.height(child, visiting | {recipe_id}) + 1 for child in self.children.get(recipe_id, [])]
        self._heights[recipe_id] = max(below, default=0)
        return self._heights[recipe_id]


async def _sub_recipes_of_lines(
    session: AsyncSession, ctx: SecurityContext, lines: Sequence[DraftLineRef]
) -> dict[uuid.UUID, uuid.UUID]:
    return await repository.recipes_by_item(
        session, company_id=ctx.company_id, item_ids={line.item_id for line in lines}
    )


async def _load_tree(session: AsyncSession, ctx: SecurityContext, roots: Collection[uuid.UUID]) -> _SavedTree:
    recipe_ids = await repository.closure_down(session, company_id=ctx.company_id, recipe_ids=roots)
    recipes = await repository.load_recipes(session, company_id=ctx.company_id, recipe_ids=recipe_ids)
    lines = await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=recipe_ids)
    sub_recipe_of = {recipe.inventory_item_id: recipe.id for recipe in recipes.values() if recipe.inventory_item_id}
    children = {
        recipe_id: [sub_recipe_of[line.inventory_item_id] for line in recipe_lines if line.inventory_item_id in sub_recipe_of]
        for recipe_id, recipe_lines in lines.items()
    }
    return _SavedTree({recipe.id: recipe.name for recipe in recipes.values()}, children)


async def saved_heights(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Height of the sub-recipe of each produced item; raw items are absent. Fixed number of queries."""
    sub_recipes = await repository.recipes_by_item(session, company_id=ctx.company_id, item_ids=item_ids)
    if not sub_recipes:
        return {}
    tree = await _load_tree(session, ctx, set(sub_recipes.values()))
    return {item_id: tree.height(recipe_id) for item_id, recipe_id in sub_recipes.items()}


async def check_cycles(
    session: AsyncSession, ctx: SecurityContext, *, recipe: RecipeRef | None, lines: Sequence[DraftLineRef]
) -> None:
    """For a sub-recipe being saved: refuses a line whose item leads back to the recipe
    itself, directly or through other sub-recipes. A new recipe or a final dish can't be in
    a cycle (nothing uses them yet), so recipe=None or a final dish returns at once."""
    if recipe is None or recipe.recipe_type != RecipeType.SUB_RECIPE:
        return
    sub_recipes = await _sub_recipes_of_lines(session, ctx, lines)
    if not sub_recipes:
        return
    tree = await _load_tree(session, ctx, {recipe.id, *sub_recipes.values()})
    for line in sorted(lines, key=lambda line: line.index):
        target = sub_recipes.get(line.item_id)
        if target is None:
            continue
        path = tree.path(target, recipe.id)
        if path is not None:
            names = " → ".join(tree.names[node] for node in [recipe.id, *path])
            raise errors.circular_reference(names, line.index)


async def check_depth(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    recipe: RecipeRef | None,
    recipe_type: RecipeType,
    lines: Sequence[DraftLineRef],
) -> None:
    """Final dish: new height <= 5. Sub-recipe: levels above + 1 + new height <= 5."""
    sub_recipes = await _sub_recipes_of_lines(session, ctx, lines)
    height = 0
    if sub_recipes:
        tree = await _load_tree(session, ctx, set(sub_recipes.values()))
        height = max(tree.height(target) + 1 for target in sub_recipes.values())
    if recipe_type == RecipeType.FINAL_DISH:
        if height > MAX_SUB_RECIPE_LEVELS:
            raise errors.max_depth_exceeded()
        return

    levels_above = 0
    if recipe is not None and recipe.inventory_item_id is not None:
        users = await repository.where_used_longest(
            session, company_id=ctx.company_id, item_ids=[recipe.inventory_item_id]
        )
        users_recipes = await repository.load_recipes(session, company_id=ctx.company_id, recipe_ids=users.keys())
        levels_above = max(
            (
                distance
                for recipe_id, distance in users.items()
                if users_recipes[recipe_id].recipe_type == RecipeType.SUB_RECIPE
            ),
            default=0,
        )
    if levels_above + 1 + height > MAX_SUB_RECIPE_LEVELS:
        raise errors.max_depth_exceeded()
