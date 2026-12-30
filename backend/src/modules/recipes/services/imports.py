"""Import of productions and dishes from the RistoApp workbook (Tech-spec 26 and 27). The file is
read and checked on every call and never stored (ADR-002 of the sales)."""

import asyncio
import hashlib
import json
import logging
import time
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import ItemKind, StockItemInfo
from src.modules.recipes import errors
from src.modules.recipes.constants import IMPORT_MAX_BYTES
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import GROUP_OF_TYPE, RecipeType
from src.modules.recipes.schemas.imports import (
    ImportConfirmOut,
    ImportPendingCostOut,
    ImportPendingLimitsOut,
    ImportPreviewOut,
)
from src.modules.recipes.schemas.recipes import ImportSubRecipeRequest
from src.modules.recipes.services import recipes
from src.modules.recipes.services.composition import valid_line
from src.modules.recipes.services.import_plan import ImportPlan, PlannedRecipe, build_plan, file_item_id
from src.modules.recipes.services.import_reader import read_import
from src.modules.recipes.services.shelf_lives import ValidShelfLife

logger = logging.getLogger(__name__)


async def _plan(session: AsyncSession, ctx: SecurityContext, data: bytes) -> tuple[ImportPlan, str]:
    """The checked file and its fingerprint."""
    if len(data) > IMPORT_MAX_BYTES:
        raise errors.import_file_too_large()
    rows = await asyncio.to_thread(read_import, data)  # CPU: off the event loop
    plan = await build_plan(session, ctx, rows)
    return plan, _fingerprint(data, plan)


def _fingerprint(data: bytes, plan: ImportPlan) -> str:
    """Changes with the file and with any registration that changes what would be saved (§6.11).
    Costs stay out: a purchase between the preview and the confirmation changes nothing here."""
    bodies = {str(planned.id): planned.payload.model_dump(mode="json") for planned in plan.recipes.values()}
    return hashlib.sha256(data + b"\0" + json.dumps(bodies, sort_keys=True).encode()).hexdigest()


async def preview(session: AsyncSession, ctx: SecurityContext, data: bytes) -> ImportPreviewOut:
    plan, file_hash = await _plan(session, ctx, data)
    return ImportPreviewOut(
        file_hash=file_hash,
        productions=plan.productions,
        dishes=plan.dishes,
        missing_items=plan.missing_items,
        unassigned=plan.unassigned,
    )


def _selection(plan: ImportPlan, ids: list[int]) -> list[PlannedRecipe]:
    """The marked recipes in the order they are written: a production before who uses it, then the
    dishes; ties by the order of the file (D6). Marking a recipe without a production it uses is
    refused: the person confirms exactly what the summary showed (D3)."""
    marked = set(ids)
    if not ids or len(marked) != len(ids) or not marked <= plan.recipes.keys():
        raise errors.import_selection_invalid()
    if any(used not in marked for id_ in marked for used in plan.recipes[id_].uses):
        raise errors.import_selection_invalid()
    ordered: dict[int, PlannedRecipe] = {}

    def visit(id_: int) -> None:
        if id_ not in ordered:
            for used in plan.recipes[id_].uses:
                visit(used)
            ordered[id_] = plan.recipes[id_]

    for id_ in sorted(marked):  # productions have the lower ids
        visit(id_)
    return list(ordered.values())


async def confirm(
    session: AsyncSession, ctx: SecurityContext, data: bytes, file_hash: str, ids: list[int]
) -> ImportConfirmOut:
    """Checks the file again and writes the marked recipes in one transaction: all or none."""
    started = time.perf_counter()
    await inventory_public.hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    await repository.lock_company_recipes(session, company_id=ctx.company_id)
    plan, current_hash = await _plan(session, ctx, data)
    if file_hash != current_hash:
        raise _changed(ctx)
    chosen = _selection(plan, ids)
    links = {(planned.category.id, GROUP_OF_TYPE[RecipeType(planned.payload.recipe_type)]) for planned in chosen}
    if await repository.lock_category_links_for_share(session, company_id=ctx.company_id, links=links) != links:
        raise _changed(ctx)
    try:
        async with session.begin_nested():
            result = await _write(session, ctx, chosen)
    except AppError:  # a registration that changed meanwhile, e.g. an item with the same name
        raise _changed(ctx) from None
    await session.commit()
    logger.info(
        "recipes_import_confirmed",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "productions_created": result.productions_created,
            "dishes_created": result.dishes_created,
            "warning_count": sum(planned.has_warning for planned in chosen),
            "file_hash": file_hash,
            "duration_ms": round((time.perf_counter() - started) * 1000),
        },
    )
    return result


def _changed(ctx: SecurityContext) -> AppError:
    logger.info("recipes_import_changed", extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id)})
    return errors.import_changed()


async def _write(session: AsyncSession, ctx: SecurityContext, chosen: list[PlannedRecipe]) -> ImportConfirmOut:
    """The plan already made the checks of stage_recipe, in this transaction and under its locks."""
    placeholders = {file_item_id(planned.id) for planned in chosen}
    used = {line.inventory_item_id for planned in chosen for line in planned.payload.items}
    items: dict[uuid.UUID, StockItemInfo] = dict(await inventory_public.get_stock_items(session, ctx, used - placeholders))
    pending_limits: list[ImportPendingLimitsOut] = []
    pending_costs: dict[uuid.UUID, ImportPendingCostOut] = {}
    for planned in chosen:
        payload = planned.payload
        lines = []
        for index, line in enumerate(payload.items):
            item = items[line.inventory_item_id]
            assert line.net_quantity is not None  # the plan always sends it
            lines.append(valid_line(index, item, line.unit, line.gross_quantity, line.net_quantity))
            if item.kind is ItemKind.RAW and item.average_cost is None:
                pending_costs.setdefault(
                    item.id, ImportPendingCostOut(item_id=item.id, name=item.name, recipes=[])
                ).recipes.append(payload.name)
        shelf_lives = []
        if isinstance(payload, ImportSubRecipeRequest):
            shelf_lives = [ValidShelfLife(row.conservation_mode_id, row.hours) for row in payload.shelf_lives or []]
        written = await recipes.write_recipe(
            session, ctx, payload, category=planned.category, lines=lines, shelf_lives=shelf_lives
        )
        if isinstance(payload, ImportSubRecipeRequest):
            assert written.item is not None  # every sub-recipe creates one
            items[file_item_id(planned.id)] = written.item
            if payload.min_stock is None or payload.max_stock is None:
                pending_limits.append(
                    ImportPendingLimitsOut(
                        item_id=written.item.id,
                        name=payload.name,
                        missing_min=payload.min_stock is None,
                        missing_max=payload.max_stock is None,
                    )
                )
    productions = sum(isinstance(planned.payload, ImportSubRecipeRequest) for planned in chosen)
    return ImportConfirmOut(
        productions_created=productions,
        dishes_created=len(chosen) - productions,
        pending_limits=pending_limits,
        pending_costs=list(pending_costs.values()),
    )
