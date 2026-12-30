"""Use cases of the recipe cards (Tech-spec 03 §6.2 to §6.6). The company always comes from
the token; every write locks the company's recipes until the commit (D3)."""

import logging
import uuid
from dataclasses import asdict, dataclass
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes import errors
from src.modules.recipes.constants import (
    DISPLAY_COST_PLACES,
    FINAL_DISH_YIELD_QUANTITY,
    FINAL_DISH_YIELD_UNIT,
    MONEY_PLACES,
    UNIT_COST_PLACES,
)
from src.modules.recipes.costing import (
    FinalDishFinancials,
    SubRecipeFinancials,
    format_code,
    health_of,
    margin_band_of,
    percent_of,
    round_half_up,
)
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import (
    GROUP_OF_TYPE,
    RECIPE_UNIQUE_NAME_CONSTRAINT,
    Recipe,
    RecipeAuditAction,
    RecipeCategory,
    RecipeType,
)
from src.modules.recipes.schemas.recipes import (
    FINAL_DISH_ONLY,
    SUB_RECIPE_ONLY,
    CostingLineOut,
    CreateFinalDishRequest,
    CreateRecipeRequest,
    CreateSubRecipeRequest,
    FinalDishFinancialsOut,
    ImportSubRecipeRequest,
    RecipeCategoryRefOut,
    RecipeCookOut,
    RecipeCostingOut,
    RecipeCostingRequest,
    RecipeItemRefOut,
    RecipeLineCookOut,
    RecipeLineItemCookOut,
    RecipeLineItemOut,
    RecipeLineOut,
    RecipeOut,
    RecipeStepOut,
    RecipeUsageOut,
    RecipeUsagesOut,
    SubRecipeFinancialsOut,
    UpdateRecipeRequest,
    UpdateRecipeStatusRequest,
)
from src.modules.recipes.services import history
from src.modules.recipes.services.categories import constraint_name
from src.modules.recipes.services.composition import ValidLine, to_rows, validate_lines
from src.modules.recipes.services.costing import DraftLine, compute_costs, cost_lines
from src.modules.recipes.services.shelf_lives import (
    ValidShelfLife,
    add_shelf_lives,
    load_shelf_lives,
    replace_shelf_lives,
    shelf_lives_out,
    validate_shelf_lives,
)
from src.modules.recipes.services.tree import DraftLineRef, RecipeRef, check_cycles, check_depth

logger = logging.getLogger(__name__)

USAGES_LIMIT = 20
_ZERO = Decimal("0.00")


def _log(event: str, ctx: SecurityContext, recipe_id: uuid.UUID, **extra: object) -> None:
    # Ids, types and counts only: never values in R$
    logger.info(
        event,
        extra={"company_id": str(ctx.company_id), "recipe_id": str(recipe_id), "actor_id": str(ctx.user_id), **extra},
    )


def _ref(recipe: Recipe) -> RecipeRef:
    return RecipeRef(id=recipe.id, recipe_type=RecipeType(recipe.recipe_type), inventory_item_id=recipe.inventory_item_id)


def _line_refs(lines: list[ValidLine]) -> list[DraftLineRef]:
    return [DraftLineRef(index=line.index, item_id=line.item.id) for line in lines]


def _yield_base(quantity: Decimal, unit: inventory_public.Unit) -> Decimal:
    return inventory_public.to_base(quantity, inventory_public.factor_to_base(unit))


def _check_dish_yield(quantity: Decimal | None, unit: inventory_public.Unit | None) -> None:
    """A final dish is one dish (Tech-spec 13); None = not sent."""
    if quantity is not None and quantity != FINAL_DISH_YIELD_QUANTITY:
        raise errors.final_dish_yield_fixed("yield_quantity")
    if unit is not None and unit != FINAL_DISH_YIELD_UNIT:
        raise errors.final_dish_yield_fixed("yield_unit")


async def _get_locked(session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID) -> Recipe:
    await inventory_public.hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    await repository.lock_company_recipes(session, company_id=ctx.company_id)
    recipe = await repository.get_recipe(session, company_id=ctx.company_id, recipe_id=recipe_id, for_update=True)
    if recipe is None:
        raise errors.recipe_not_found()
    return recipe


async def _check_category(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, recipe_type: RecipeType
) -> RecipeCategory:
    """Of the company, active and linked to the group of the recipe's type (groups decision 9).
    The link is read FOR SHARE: an unlink waits for this commit (Tech-spec 20 §6.1)."""
    category = await repository.get_category(session, company_id=ctx.company_id, category_id=category_id)
    if category is None:
        raise errors.category_not_found_for_recipe()
    if not category.is_active:
        raise errors.category_inactive()
    group = GROUP_OF_TYPE[recipe_type]
    if not await repository.is_linked_for_share(session, company_id=ctx.company_id, category_id=category.id, group=group):
        raise errors.category_not_in_recipe_group(group)
    return category


async def _check_name_free(
    session: AsyncSession, ctx: SecurityContext, normalized_name: str, recipe_id: uuid.UUID | None = None
) -> None:
    same_name = await repository.find_recipe_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized_name
    )
    if same_name is not None and same_name.id != recipe_id:
        raise errors.recipe_already_exists(inactive=not same_name.is_active)


async def _flush_name(session: AsyncSession, write) -> None:
    """Savepoint around a write that may hit the unique name: a lost race becomes the same
    409 as the check made before."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if constraint_name(exc) == RECIPE_UNIQUE_NAME_CONSTRAINT:
            raise errors.recipe_already_exists(inactive=False) from None
        raise


_NEEDS_FULL_COST = ("suggested_price", "profit", "margin_percent", "margin_band", "cmv_percent", "health")


def _without_verdict(out: FinalDishFinancialsOut) -> FinalDishFinancialsOut:
    """With a missing cost these would read better than the truth (review R1)."""
    return out.model_copy(update=dict.fromkeys(_NEEDS_FULL_COST))


def _financials_out(
    financials: FinalDishFinancials | SubRecipeFinancials, *, missing_cost: bool
) -> FinalDishFinancialsOut | SubRecipeFinancialsOut:
    values = asdict(financials)
    if isinstance(financials, FinalDishFinancials):
        out = FinalDishFinancialsOut(**values)
        return _without_verdict(out) if missing_cost else out
    values.pop("unit_cost_base")  # internal: what it passes on to other recipes
    return SubRecipeFinancialsOut(**values)


# --- read ---------------------------------------------------------------------------------------


async def get_recipe_out(
    session: AsyncSession, ctx: TenantContext, recipe_id: uuid.UUID
) -> RecipeOut | RecipeCookOut:
    """Values in R$ only for whoever sees them (decision 31): the cook gets null. The stock level
    of the ingredients isn't even sent to the cook (count decision 137)."""
    recipe = await repository.get_recipe(session, company_id=ctx.company_id, recipe_id=recipe_id)
    if recipe is None:
        raise errors.recipe_not_found()
    category = await repository.get_category(session, company_id=ctx.company_id, category_id=recipe.category_id)
    lines = (await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(
        recipe.id, []
    )
    steps = await repository.load_steps(session, company_id=ctx.company_id, recipe_id=recipe.id)
    shelf_lives = (await load_shelf_lives(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(
        recipe.id, []
    )
    cost = (await compute_costs(session, ctx, [recipe.id]))[recipe.id]
    item_ids = {line.inventory_item_id for line in lines}
    if recipe.inventory_item_id is not None:
        item_ids.add(recipe.inventory_item_id)
    stock = await inventory_public.get_stock_items(session, ctx, item_ids)
    sub_recipes = await repository.recipes_by_item(session, company_id=ctx.company_id, item_ids=item_ids)
    is_cook = ctx.role == CompanyRole.COOK
    shows_values = not is_cook
    recipe_out, line_out = (RecipeCookOut, RecipeLineCookOut) if is_cook else (RecipeOut, RecipeLineOut)

    def line_item(item_id: uuid.UUID) -> RecipeLineItemCookOut:
        info = stock[item_id]
        values = {
            "id": info.id,
            "name": info.name,
            "kind": info.kind,
            "unit": info.unit,
            "is_active": info.is_active,
            "sub_recipe_id": sub_recipes.get(item_id),
        }
        return RecipeLineItemCookOut(**values) if is_cook else RecipeLineItemOut(**values, stock_level=info.stock_level)

    own_item = stock.get(recipe.inventory_item_id) if recipe.inventory_item_id else None
    return recipe_out(
        id=recipe.id,
        code=format_code(recipe.code_number),
        recipe_type=RecipeType(recipe.recipe_type),
        name=recipe.name,
        category=RecipeCategoryRefOut(id=category.id, name=category.name, is_active=category.is_active),
        is_active=recipe.is_active,
        serving_container=recipe.serving_container,
        description=recipe.description,
        yield_quantity=recipe.yield_quantity,
        yield_unit=inventory_public.Unit(recipe.yield_unit),
        portions=recipe.portions,
        prep_time_minutes=recipe.prep_time_minutes,
        inventory_item=(
            RecipeItemRefOut(id=own_item.id, unit=own_item.unit, is_active=own_item.is_active) if own_item else None
        ),
        items=[
            line_out(
                id=line.id,
                position=line.position,
                inventory_item=line_item(line.inventory_item_id),
                unit=inventory_public.Unit(line.input_unit),
                gross_quantity=line.gross_quantity,
                net_quantity=line.net_quantity,
                correction_factor=line.correction_factor,
                cost=line_cost.cost if shows_values else None,
                missing_cost=line_cost.missing_cost,
            )
            for line, line_cost in zip(lines, cost.lines, strict=True)
        ],
        steps=[RecipeStepOut(position=step.position, text=step.text) for step in steps],
        shelf_lives=await shelf_lives_out(session, ctx, shelf_lives),
        missing_cost=cost.missing_cost,
        financials=_financials_out(cost.financials, missing_cost=cost.missing_cost) if shows_values else None,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
    )


# --- create -------------------------------------------------------------------------------------


async def _create_semi_prepared(
    session: AsyncSession,
    ctx: SecurityContext,
    payload: CreateSubRecipeRequest,
    lines: list[ValidLine],
    yield_base: Decimal,
    category: RecipeCategory,
) -> inventory_public.StockItemInfo:
    """The item of the new sub-recipe, with its initial balance at the theoretical cost of
    the recipe that does not exist yet (decision 8)."""
    unit_cost = None
    if payload.initial_stock > 0:  # the cost only serves the initial balance
        costs = await cost_lines(
            session, ctx, [DraftLine(item_id=line.item.id, gross_base=line.gross_base) for line in lines]
        )
        consolidated = sum((cost.cost for cost in costs), _ZERO) + payload.labor_cost + payload.losses_cost
        if consolidated == 0:
            raise errors.theoretical_cost_required()
        unit_cost = round_half_up(consolidated / yield_base, UNIT_COST_PLACES)
    request = inventory_public.SemiPreparedRequest(
        name=payload.name,
        unit=payload.control_unit,
        min_stock=payload.min_stock,
        max_stock=payload.max_stock,
        initial_quantity=payload.initial_stock,
        unit_cost=unit_cost,
        category_name=category.name,  # the item takes the stock category of the same name (decision 10)
    )
    try:
        return await inventory_public.create_semi_prepared(session, ctx, request)
    except inventory_public.SemiPreparedNameTakenError as exc:
        raise errors.item_already_exists(inactive=exc.inactive) from None


async def create_recipe(session: AsyncSession, ctx: SecurityContext, payload: CreateRecipeRequest) -> RecipeOut | RecipeCookOut:
    recipe = await stage_recipe(session, ctx, payload)
    await session.commit()
    _log("recipes_recipe_created", ctx, recipe.id, recipe_type=recipe.recipe_type, line_count=len(payload.items))
    return await get_recipe_out(session, ctx, recipe.id)


async def stage_recipe(session: AsyncSession, ctx: SecurityContext, payload: CreateRecipeRequest) -> Recipe:
    """Add one recipe using the normal business rules; the caller owns the commit."""
    await inventory_public.hold_item_references(session, ctx)
    await repository.lock_company_recipes(session, company_id=ctx.company_id)
    recipe_type = RecipeType(payload.recipe_type)
    category = await _check_category(session, ctx, payload.category_id, recipe_type)
    await _check_name_free(session, ctx, inventory_public.normalize_name(payload.name))

    shelf_lives = []
    if isinstance(payload, CreateSubRecipeRequest):
        # Decision 56: a new sub-recipe always has a shelf life
        if payload.shelf_lives is None:
            raise errors.shelf_life_required()
        shelf_lives = await validate_shelf_lives(session, ctx, payload.shelf_lives)
    lines = await validate_lines(session, ctx, payload.items)
    # A new recipe can't be in a cycle: nothing uses it yet (Tech-spec 02 §6.6)
    await check_depth(session, ctx, recipe=None, recipe_type=recipe_type, lines=_line_refs(lines))
    written = await write_recipe(session, ctx, payload, category=category, lines=lines, shelf_lives=shelf_lives)
    return written.recipe


@dataclass(frozen=True, slots=True)
class WrittenRecipe:
    recipe: Recipe
    item: inventory_public.StockItemInfo | None  # of a sub-recipe: the import uses it in the next recipes


async def write_recipe(
    session: AsyncSession,
    ctx: SecurityContext,
    payload: CreateRecipeRequest | ImportSubRecipeRequest,
    *,
    category: RecipeCategory,
    lines: list[ValidLine],
    shelf_lives: list[ValidShelfLife],
) -> WrittenRecipe:
    """Write one recipe already checked. The caller holds the locks of stage_recipe, made its checks in
    the same transaction, and owns the commit."""
    item = None
    values: dict[str, object] = {
        "company_id": ctx.company_id,
        "created_by": ctx.user_id,
        "recipe_type": RecipeType(payload.recipe_type),
        "name": payload.name,
        "normalized_name": inventory_public.normalize_name(payload.name),
        "category_id": category.id,
        "description": payload.description,
        "yield_quantity": payload.yield_quantity,
        "portions": payload.portions,
        "prep_time_minutes": payload.prep_time_minutes,
        "labor_cost": payload.labor_cost,
    }
    if isinstance(payload, CreateFinalDishRequest):
        _check_dish_yield(payload.yield_quantity, payload.yield_unit)
        values |= {
            "serving_container": payload.serving_container,
            "yield_unit": payload.yield_unit,
            "yield_base": _yield_base(payload.yield_quantity, payload.yield_unit),
            "additional_costs": payload.additional_costs,
            "other_fees": payload.other_fees,
            "markup": payload.markup,
            "menu_price": payload.menu_price,
        }
    else:
        yield_base = _yield_base(payload.yield_quantity, payload.control_unit)
        item = await _create_semi_prepared(session, ctx, payload, lines, yield_base, category)
        values |= {
            "yield_unit": payload.control_unit,
            "yield_base": yield_base,
            "losses_cost": payload.losses_cost,
            "inventory_item_id": item.id,
        }

    values["code_number"] = await repository.next_code_number(session, company_id=ctx.company_id)
    recipe = Recipe(**values)

    async def write() -> None:
        session.add(recipe)
        await session.flush()

    await _flush_name(session, write)
    session.add_all(to_rows(recipe, lines))
    repository.add_steps(session, recipe, payload.steps)
    add_shelf_lives(session, recipe, shelf_lives)
    history.record(session, ctx, recipe, RecipeAuditAction.CREATE)
    await session.flush()
    return WrittenRecipe(recipe, item)


# --- update -------------------------------------------------------------------------------------


async def update_recipe(
    session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID, payload: UpdateRecipeRequest
) -> RecipeOut | RecipeCookOut:
    """Partial; items and steps are replaced whole (D5). A write without an effective change
    still writes (D4)."""
    recipe = await _get_locked(session, ctx, recipe_id)
    recipe_type = RecipeType(recipe.recipe_type)
    sent = payload.model_fields_set
    other_type_fields = SUB_RECIPE_ONLY if recipe_type == RecipeType.FINAL_DISH else FINAL_DISH_ONLY
    for field in other_type_fields:
        if field in sent:
            raise errors.field_not_applicable(field)
    if recipe_type == RecipeType.FINAL_DISH:
        # Only what was sent: a dish saved before the rule keeps its old yield (decision 4)
        _check_dish_yield(
            payload.yield_quantity if "yield_quantity" in sent else None,
            payload.yield_unit if "yield_unit" in sent else None,
        )

    shelf_lives = None
    if recipe_type == RecipeType.SUB_RECIPE:
        # Checked before any write: an edit of a sub-recipe without a shelf life must bring
        # one (decision 56); status changes are not edits (D3)
        current = (await load_shelf_lives(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(
            recipe.id, []
        )
        if "shelf_lives" in sent:
            shelf_lives = await validate_shelf_lives(
                session, ctx, payload.shelf_lives, {row.conservation_mode_id for row in current}
            )
        elif not current:
            raise errors.shelf_life_required()

    before = await history.snapshot(session, ctx, recipe)

    if "category_id" in sent and payload.category_id != recipe.category_id:
        # The current one may stay, even inactive or out of the group
        category = await _check_category(session, ctx, payload.category_id, recipe_type)
        recipe.category_id = payload.category_id
        if recipe.inventory_item_id is not None:
            # The produced item follows the category of its sub-recipe (groups decision 10)
            await inventory_public.set_semi_prepared_category(session, ctx, recipe.inventory_item_id, category.name)

    if "name" in sent and payload.name != recipe.name:
        normalized_name = inventory_public.normalize_name(payload.name)
        await _check_name_free(session, ctx, normalized_name, recipe.id)
        if recipe.inventory_item_id is not None:
            try:
                await inventory_public.rename_semi_prepared(session, ctx, recipe.inventory_item_id, payload.name)
            except inventory_public.SemiPreparedNameTakenError as exc:
                raise errors.item_already_exists(inactive=exc.inactive) from None

        async def rename() -> None:
            recipe.name = payload.name
            recipe.normalized_name = normalized_name
            await session.flush()

        await _flush_name(session, rename)

    if "items" in sent:
        current = (await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(
            recipe.id, []
        )
        lines = await validate_lines(
            session, ctx, payload.items, previous_item_ids=frozenset(line.inventory_item_id for line in current)
        )
        refs = _line_refs(lines)
        await check_cycles(session, ctx, recipe=_ref(recipe), lines=refs)
        await check_depth(session, ctx, recipe=_ref(recipe), recipe_type=recipe_type, lines=refs)
        await repository.replace_lines(session, recipe, to_rows(recipe, lines))

    if "steps" in sent:
        await repository.replace_steps(session, recipe, payload.steps)

    if shelf_lives is not None:
        await replace_shelf_lives(session, recipe, shelf_lives)

    for field in (
        "serving_container",
        "description",
        "prep_time_minutes",
        "yield_quantity",
        "yield_unit",
        "portions",
        "labor_cost",
        "additional_costs",
        "other_fees",
        "losses_cost",
        "markup",
        "menu_price",
    ):
        if field in sent:
            setattr(recipe, field, getattr(payload, field))
    if sent & {"yield_quantity", "yield_unit"}:
        recipe.yield_base = _yield_base(recipe.yield_quantity, inventory_public.Unit(recipe.yield_unit))

    await session.flush()
    # A write without an effective change leaves no entry
    if changes := history.diff(before, await history.snapshot(session, ctx, recipe)):
        history.record(session, ctx, recipe, RecipeAuditAction.UPDATE, changes)
    await session.commit()
    _log("recipes_recipe_updated", ctx, recipe.id, fields=sorted(sent))
    return await get_recipe_out(session, ctx, recipe.id)


async def set_recipe_status(
    session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID, payload: UpdateRecipeStatusRequest
) -> RecipeOut | RecipeCookOut:
    """The item of a sub-recipe follows its status in the same transaction (decision 16)."""
    recipe = await _get_locked(session, ctx, recipe_id)
    if recipe.is_active == payload.is_active:
        return await get_recipe_out(session, ctx, recipe.id)
    recipe.is_active = payload.is_active
    await session.flush()
    if recipe.inventory_item_id is not None:
        await inventory_public.set_semi_prepared_status(
            session, ctx, recipe.inventory_item_id, is_active=payload.is_active
        )
    action = RecipeAuditAction.REACTIVATE if payload.is_active else RecipeAuditAction.DEACTIVATE
    history.record(session, ctx, recipe, action)
    await session.commit()
    _log("recipes_recipe_status_changed", ctx, recipe.id, is_active=payload.is_active)
    return await get_recipe_out(session, ctx, recipe.id)


# --- preview, usages and suggestions ------------------------------------------------------------


def _per(value: Decimal, count: int | Decimal | None, places: Decimal = MONEY_PLACES) -> Decimal | None:
    return round_half_up(value / count, places) if count else None


def _preview_final_dish(ingredients: Decimal, payload: RecipeCostingRequest) -> FinalDishFinancialsOut:
    """The formulas of Tech-spec 02 §6.4 with null where an input is missing (§4.8)."""
    labor = payload.labor_cost or _ZERO
    additional = payload.additional_costs or _ZERO
    fees = payload.other_fees or _ZERO
    consolidated = ingredients + labor + additional + fees
    cost_per_portion = _per(ingredients, payload.portions)
    consolidated_per_portion = _per(consolidated, payload.portions)
    price, markup = payload.menu_price, payload.markup
    suggested = (
        round_half_up(consolidated_per_portion * markup, MONEY_PLACES)
        if consolidated_per_portion is not None and markup is not None
        else None
    )
    profit = price - consolidated_per_portion if price is not None and consolidated_per_portion is not None else None
    margin = percent_of(profit, price) if profit is not None else None
    cmv = percent_of(cost_per_portion, price) if price is not None and cost_per_portion is not None else None
    return FinalDishFinancialsOut(
        ingredients_cost=ingredients,
        cost_per_portion=cost_per_portion,
        labor_cost=labor,
        additional_costs=additional,
        other_fees=fees,
        consolidated_cost=consolidated,
        consolidated_cost_per_portion=consolidated_per_portion,
        markup=markup,
        suggested_price=suggested,
        menu_price=price,
        profit=profit,
        margin_percent=margin,
        margin_band=margin_band_of(margin) if margin is not None else None,
        cmv_percent=cmv,
        health=health_of(cmv) if cmv is not None else None,
    )


def _preview_sub_recipe(ingredients: Decimal, payload: RecipeCostingRequest) -> SubRecipeFinancialsOut:
    labor = payload.labor_cost or _ZERO
    losses = payload.losses_cost or _ZERO
    consolidated = ingredients + labor + losses
    return SubRecipeFinancialsOut(
        ingredients_cost=ingredients,
        cost_per_portion=_per(ingredients, payload.portions),
        ingredients_cost_per_unit=_per(ingredients, payload.yield_quantity, DISPLAY_COST_PLACES),
        labor_cost=labor,
        losses_cost=losses,
        consolidated_cost=consolidated,
        cost_per_unit=_per(consolidated, payload.yield_quantity, DISPLAY_COST_PLACES),
        cost_per_dose=_per(consolidated, payload.portions),
    )


async def costing_preview(
    session: AsyncSession, ctx: SecurityContext, payload: RecipeCostingRequest
) -> RecipeCostingOut:
    """Nothing is written and nothing is refused by a business rule (D1): a line with an
    unknown item or a unit of another kind gets cost null and stays out of the sum."""
    stock = await inventory_public.get_stock_items(session, ctx, {line.inventory_item_id for line in payload.items})
    eligible = [
        index
        for index, line in enumerate(payload.items)
        if line.inventory_item_id in stock
        and inventory_public.is_compatible(line.unit, stock[line.inventory_item_id].base_unit)
    ]
    drafts = [
        DraftLine(
            item_id=payload.items[index].inventory_item_id,
            gross_base=_yield_base(payload.items[index].gross_quantity, payload.items[index].unit),
        )
        for index in eligible
    ]
    costs = dict(zip(eligible, await cost_lines(session, ctx, drafts), strict=True))
    items = [
        CostingLineOut(
            inventory_item_id=line.inventory_item_id,
            cost=costs[index].cost if index in costs else None,
            missing_cost=costs[index].missing_cost if index in costs else False,
            sub_recipe_id=costs[index].sub_recipe_id if index in costs else None,
        )
        for index, line in enumerate(payload.items)
    ]
    ingredients = sum((cost.cost for cost in costs.values()), _ZERO)
    if payload.recipe_type == RecipeType.FINAL_DISH:
        financials = _preview_final_dish(ingredients, payload)
        # A line with cost null is a filling mistake, not a missing cost
        if any(cost.missing_cost for cost in costs.values()):
            financials = _without_verdict(financials)
    else:
        financials = _preview_sub_recipe(ingredients, payload)
    return RecipeCostingOut(items=items, ingredients_cost=ingredients, financials=financials)


async def recipe_usages(session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID) -> RecipeUsagesOut:
    """Active recipes that use the sub-recipe, directly or not: the screen asks before
    deactivating it (decision 16)."""
    recipe = await repository.get_recipe(session, company_id=ctx.company_id, recipe_id=recipe_id)
    if recipe is None:
        raise errors.recipe_not_found()
    if recipe.inventory_item_id is None:
        return RecipeUsagesOut(total=0, recipes=[])
    used = await repository.where_used(session, company_id=ctx.company_id, item_ids=[recipe.inventory_item_id])
    users = await repository.load_recipes(session, company_id=ctx.company_id, recipe_ids=used.keys())
    active = sorted((user for user in users.values() if user.is_active), key=lambda user: (user.normalized_name, user.id))
    return RecipeUsagesOut(
        total=len(active),
        recipes=[
            RecipeUsageOut(
                id=user.id, code=format_code(user.code_number), name=user.name, recipe_type=RecipeType(user.recipe_type)
            )
            for user in active[:USAGES_LIMIT]
        ],
    )


async def list_serving_containers(session: AsyncSession, ctx: SecurityContext) -> list[str]:
    return await repository.serving_containers(session, company_id=ctx.company_id)
