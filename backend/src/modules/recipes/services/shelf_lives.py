"""Shelf lives of a sub-recipe (Tech-spec 10 §6.3 and §6.5; production decisions 52, 53 and 56).

The modes live in the inventory and are read through its contract. The recipes report back
how they use a mode (`conservation_mode_usage`), registered in the inventory by `main.py`.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes import errors
from src.modules.recipes.database.model import Recipe, RecipeShelfLife
from src.modules.recipes.schemas.recipes import RecipeListShelfLifeOut, ShelfLifeLineOut, ShelfLifeLineRequest


@dataclass(frozen=True, slots=True)
class ValidShelfLife:
    conservation_mode_id: uuid.UUID
    hours: int


async def validate_shelf_lives(
    session: AsyncSession,
    ctx: SecurityContext,
    lines: Sequence[ShelfLifeLineRequest],
    current_mode_ids: Collection[uuid.UUID] = (),
) -> list[ValidShelfLife]:
    """Errors in the order of the lines. A mode already on the recipe may stay after being
    inactivated (D4); a new line needs an active mode."""
    modes = await inventory_public.get_conservation_modes(session, ctx, [line.conservation_mode_id for line in lines])
    seen: set[uuid.UUID] = set()
    valid: list[ValidShelfLife] = []
    for index, line in enumerate(lines):
        mode = modes.get(line.conservation_mode_id)
        if mode is None:
            raise errors.conservation_mode_not_found(index)
        if not mode.is_active and mode.id not in current_mode_ids:
            raise errors.conservation_mode_inactive(index)
        if mode.id in seen:
            raise errors.duplicate_conservation_mode(index)
        seen.add(mode.id)
        if mode.max_shelf_life is not None and line.hours > mode.max_shelf_life.hours:
            raise errors.shelf_life_above_max(index, inventory_public.describe_shelf_life(mode.max_shelf_life.hours))
        valid.append(ValidShelfLife(conservation_mode_id=mode.id, hours=line.hours))
    return valid


async def load_shelf_lives(
    session: AsyncSession, *, company_id: uuid.UUID, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[RecipeShelfLife]]:
    """By recipe, by position; recipes without shelf lives are absent."""
    if not recipe_ids:
        return {}
    stmt = (
        select(RecipeShelfLife)
        .where(RecipeShelfLife.company_id == company_id, RecipeShelfLife.recipe_id.in_(list(recipe_ids)))
        .order_by(RecipeShelfLife.recipe_id, RecipeShelfLife.position)
        .execution_options(populate_existing=True)
    )
    rows: dict[uuid.UUID, list[RecipeShelfLife]] = defaultdict(list)
    for row in await session.scalars(stmt):
        rows[row.recipe_id].append(row)
    return dict(rows)


async def replace_shelf_lives(session: AsyncSession, recipe: Recipe, shelf_lives: list[ValidShelfLife]) -> None:
    """The whole list, as items and steps (D2); the recipe is locked by the caller."""
    await session.execute(
        delete(RecipeShelfLife).where(
            RecipeShelfLife.company_id == recipe.company_id, RecipeShelfLife.recipe_id == recipe.id
        )
    )
    # Flush the delete first: the new rows may reuse a (recipe, position) or (recipe, mode) pair
    await session.flush()
    add_shelf_lives(session, recipe, shelf_lives)
    await session.flush()


def add_shelf_lives(session: AsyncSession, recipe: Recipe, shelf_lives: list[ValidShelfLife]) -> None:
    """The shelf lives of a recipe that has none; the caller flushes."""
    session.add_all(
        RecipeShelfLife(
            company_id=recipe.company_id,
            recipe_id=recipe.id,
            conservation_mode_id=line.conservation_mode_id,
            position=position,
            shelf_life_hours=line.hours,
        )
        for position, line in enumerate(shelf_lives)
    )


async def shelf_lives_out(
    session: AsyncSession, ctx: TenantContext, rows: list[RecipeShelfLife]
) -> list[ShelfLifeLineOut]:
    """With the mode as it is now: name, range, status and ceiling."""
    modes = await inventory_public.get_conservation_modes(session, ctx, [row.conservation_mode_id for row in rows])
    out = []
    for row in rows:
        mode = modes[row.conservation_mode_id]
        out.append(
            ShelfLifeLineOut(
                conservation_mode_id=mode.id,
                name=mode.name,
                temperature_range=mode.temperature_range,
                is_active=mode.is_active,
                shelf_life=inventory_public.shelf_life_out(row.shelf_life_hours),
                max_shelf_life=(
                    inventory_public.shelf_life_out(mode.max_shelf_life.hours) if mode.max_shelf_life else None
                ),
            )
        )
    return out


async def list_shelf_lives(
    session: AsyncSession, ctx: TenantContext, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[RecipeListShelfLifeOut]]:
    """The shelf lives of the rows of a page, by position, with the name of the mode: two queries,
    whatever the size of the page. Recipes without shelf lives are absent."""
    rows = await load_shelf_lives(session, company_id=ctx.company_id, recipe_ids=recipe_ids)
    if not rows:
        return {}
    modes = await inventory_public.get_conservation_modes(
        session, ctx, [row.conservation_mode_id for lives in rows.values() for row in lives]
    )
    return {
        recipe_id: [
            RecipeListShelfLifeOut(
                name=modes[row.conservation_mode_id].name,
                shelf_life=inventory_public.shelf_life_out(row.shelf_life_hours),
            )
            for row in lives
        ]
        for recipe_id, lives in rows.items()
    }


async def conservation_mode_usage(
    session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID, proposed_max_hours: int | None
) -> inventory_public.ConservationModeUsage:
    """How many recipes of the company use the mode, and which ones last longer than a proposed
    ceiling (Inventory 16 §6.6; decision 90). Registered in the inventory by `main.py`."""
    count = await session.scalar(
        select(func.count()).where(
            RecipeShelfLife.company_id == ctx.company_id, RecipeShelfLife.conservation_mode_id == mode_id
        )
    )
    above: list[tuple[str, int]] = []
    if proposed_max_hours is not None:
        rows = await session.execute(
            select(Recipe.name, RecipeShelfLife.shelf_life_hours)
            .join(Recipe, Recipe.id == RecipeShelfLife.recipe_id)
            .where(
                RecipeShelfLife.company_id == ctx.company_id,
                RecipeShelfLife.conservation_mode_id == mode_id,
                RecipeShelfLife.shelf_life_hours > proposed_max_hours,
            )
            .order_by(Recipe.normalized_name)
        )
        above = [(name, hours) for name, hours in rows]
    return inventory_public.ConservationModeUsage(in_use=bool(count), count=count or 0, above=above)
