"""The history of a recipe card (Tech-spec 32 §6): a picture before and after each write, and
only what differs goes to the append-only log, in the transaction of the write."""

import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes import errors
from src.modules.recipes.constants import MONEY_PLACES, QUANTITY_PLACES
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeAuditAction, RecipeAuditLog, RecipeItem
from src.modules.recipes.schemas.history import RecipeHistoryEntryOut
from src.modules.recipes.services.shelf_lives import load_shelf_lives

# The fields of the card compared one by one, with the decimal places of each column. The places
# are fixed here so "45" typed and "45.00" stored are the same value
_FIELDS: dict[str, Decimal | None] = {
    "name": None,
    "serving_container": None,
    "description": None,
    "portions": None,
    "prep_time_minutes": None,
    "labor_cost": MONEY_PLACES,
    "additional_costs": MONEY_PLACES,
    "other_fees": MONEY_PLACES,
    "losses_cost": MONEY_PLACES,
    "markup": MONEY_PLACES,
    "menu_price": MONEY_PLACES,
    "yield_quantity": QUANTITY_PLACES,
    "yield_unit": None,
}


@dataclass(frozen=True, slots=True)
class Snapshot:
    """A recipe as it stands, in the values the log keeps (texts for decimals and ids)."""

    fields: dict[str, Any] = field(default_factory=dict)  # includes "category", by name
    steps: tuple[str, ...] = ()
    shelf_lives: list[dict[str, Any]] = field(default_factory=list)
    items: dict[str, dict[str, str]] = field(default_factory=dict)  # by item id


def line_snapshot(item_id: uuid.UUID, name: str, line: RecipeItem) -> dict[str, str]:
    return {
        "item_id": str(item_id),
        "name": name,
        "unit": str(line.input_unit),
        "gross": str(line.gross_quantity.quantize(QUANTITY_PLACES)),
        "net": str(line.net_quantity.quantize(QUANTITY_PLACES)),
    }


def _value(value: Any, places: Decimal | None) -> Any:
    if value is None or places is None:
        return value
    return str(value.quantize(places))


async def snapshot(session: AsyncSession, ctx: SecurityContext, recipe: Recipe) -> Snapshot:
    """What is in the session now: call it after the flush of the write."""
    category = await repository.get_category(session, company_id=ctx.company_id, category_id=recipe.category_id)
    lines = (await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(
        recipe.id, []
    )
    steps = await repository.load_steps(session, company_id=ctx.company_id, recipe_id=recipe.id)
    lives = (await load_shelf_lives(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(recipe.id, [])
    items = await inventory_public.get_stock_items(session, ctx, {line.inventory_item_id for line in lines})
    modes = (
        await inventory_public.get_conservation_modes(session, ctx, [row.conservation_mode_id for row in lives])
        if lives
        else {}
    )
    fields = {name: _value(getattr(recipe, name), places) for name, places in _FIELDS.items()}
    return Snapshot(
        fields=fields | {"category": category.name},
        steps=tuple(step.text for step in steps),
        shelf_lives=[{"name": modes[row.conservation_mode_id].name, "hours": row.shelf_life_hours} for row in lives],
        items={
            str(line.inventory_item_id): line_snapshot(
                line.inventory_item_id, items[line.inventory_item_id].name, line
            )
            for line in lines
        },
    )


def _items_changes(before: dict[str, dict[str, str]], after: dict[str, dict[str, str]]) -> dict[str, list]:
    """By item: the order of the lines is not a change, and a renamed item is not one either."""
    compared = ("unit", "gross", "net")
    return {
        "added": [line for item_id, line in after.items() if item_id not in before],
        "removed": [line for item_id, line in before.items() if item_id not in after],
        "changed": [
            {"name": after[item_id]["name"], "from": line, "to": after[item_id]}
            for item_id, line in before.items()
            if item_id in after and any(line[key] != after[item_id][key] for key in compared)
        ],
    }


def diff(before: Snapshot, after: Snapshot | None) -> dict[str, Any] | None:
    """The changes by field (§6.1); None when nothing differs. Without `after`, the recipe is
    gone: every value goes to null."""
    gone = after is None
    after = after or Snapshot()
    changes: dict[str, Any] = {
        name: {"from": before.fields.get(name), "to": after.fields.get(name)}
        for name in before.fields.keys() | after.fields.keys()
        if before.fields.get(name) != after.fields.get(name)
    }
    if before.steps != after.steps:
        changes["steps"] = {"from": len(before.steps), "to": None if gone else len(after.steps)}
    if before.shelf_lives != after.shelf_lives:
        changes["shelf_lives"] = {"from": before.shelf_lives, "to": None if gone else after.shelf_lives}
    items = _items_changes(before.items, after.items)
    if any(items.values()):
        changes["items"] = items
    return changes or None


def record(
    session: AsyncSession,
    ctx: SecurityContext,
    recipe: Recipe,
    action: RecipeAuditAction,
    changes: dict[str, Any] | None = None,
) -> None:
    """One entry, in the caller's transaction: it goes with the commit or not at all."""
    repository.add_audit_log(
        session,
        RecipeAuditLog(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            actor_name=ctx.name,
            recipe_id=recipe.id,
            recipe_name=recipe.name,
            action=action,
            changes=changes,
        ),
    )


async def list_history(
    session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID, params: PaginationParams
) -> tuple[list[RecipeHistoryEntryOut], int]:
    """A deleted recipe answers 404: its record stays in the database for support."""
    if await repository.get_recipe(session, company_id=ctx.company_id, recipe_id=recipe_id) is None:
        raise errors.recipe_not_found()
    rows, total = await repository.list_recipe_history(
        session, company_id=ctx.company_id, recipe_id=recipe_id, params=params
    )
    return [RecipeHistoryEntryOut.model_validate(row) for row in rows], total
