"""The change of the unit of an item (Inventory 63; unit agreement, decisions 23 to 43): the person sees what
will happen, confirms exactly that, and a new item takes the place of the old one in every module.

The parts live elsewhere: services/replacement.py writes the items and the ledger, and each module takes
care of its own rows (register_replacement_handler, main.py)."""

import hashlib
import json
import logging
import uuid
from dataclasses import dataclass

from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.auth.public import SecurityContext, verify_user_password
from src.modules.inventory import errors
from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    ITEM_UNIQUE_NAME_CONSTRAINT,
    ITEM_UNIQUE_SKU_CONSTRAINT,
    InventoryItem,
)
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.schemas.unit_change import (
    UnitChangeBlockOut,
    UnitChangeConversionOut,
    UnitChangedOut,
    UnitChangeIn,
    UnitChangeItemOut,
    UnitChangeMovedOut,
    UnitChangeNewItemOut,
    UnitChangePreviewIn,
    UnitChangePreviewOut,
    UnitChangeRecipeOut,
    UnitChangeSupplierOut,
)
from src.modules.inventory.services import supplier_bridge
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.services.items import (
    display_cost,
    get_item_out,
    refuse_replaced,
    refuse_semi_prepared,
)
from src.modules.inventory.services.references import claim_item_references
from src.modules.inventory.services.replacement import (
    ReplacedItem,
    ReplacementChoices,
    ReplacementPlan,
    converted_limits,
    describe_item,
    free_replaced_name,
    opening_of,
    replacement_handlers,
    stage_replacement,
)
from src.modules.inventory.units import base_unit_of, factor_to_base, is_compatible, is_exact_in_base, to_base, to_display
from src.modules.inventory.valuation import stock_value

logger = logging.getLogger(__name__)

# What the database answers when a step loses a race, or when a number does not fit its column
_BUSY = frozenset({"55P03", "40P01"})  # lock_not_available, deadlock_detected
_TOO_LARGE = "22003"  # numeric_value_out_of_range


@dataclass(frozen=True, slots=True)
class _Review:
    """What the person checks, read at one moment."""

    item: ReplacedItem
    conversion: UnitConversion
    plans: dict[str, ReplacementPlan]
    suppliers: list[supplier_bridge.ItemLinkRow]
    token: str

    @property
    def blocks(self):
        return [block for plan in self.plans.values() for block in plan.blocks]


def _conversion(item: ReplacedItem, payload: UnitChangePreviewIn) -> UnitConversion:
    """§6.1: with stock, the person says how much it is worth in the new unit; without stock, how much one
    new unit is worth in the old one."""
    new_base = base_unit_of(payload.unit)
    if new_base is item.base_unit:
        raise errors.unit_change_same_base()
    if item.balance > 0:
        if payload.new_quantity is None:
            raise errors.unit_change_quantity_mismatch("equivalent")
        old, new = item.balance, to_base(payload.new_quantity, factor_to_base(payload.unit))
        if not is_exact_in_base(new, new_base):
            raise errors.unit_change_quantity_invalid("new_quantity")
    else:
        if payload.equivalent is None:
            raise errors.unit_change_quantity_mismatch("new_quantity")
        if not is_compatible(payload.equivalent.unit, item.base_unit):
            raise errors.unit_not_allowed("equivalent.unit")
        old = to_base(payload.equivalent.quantity, factor_to_base(payload.equivalent.unit))
        new = factor_to_base(payload.unit)
        if not is_exact_in_base(old, item.base_unit):
            raise errors.unit_change_quantity_invalid("equivalent")
    return UnitConversion(item.base_unit, new_base, old, new)


async def _review(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, payload: UnitChangePreviewIn
) -> _Review:
    """The refusals of §6.3 (step 5) and everything the token covers. Reads only."""
    if not item.is_active:
        raise errors.item_inactive()
    refuse_semi_prepared(item)
    old = await describe_item(session, item)
    conversion = _conversion(old, payload)
    plans = {handler.name: await handler.plan(session, ctx, old, conversion) for handler in replacement_handlers()}
    suppliers = await supplier_bridge.suppliers_of_item(session, ctx, item.id)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    seen = {
        "item": [str(item.id), item.updated_at.isoformat(), str(old.balance), str(old.average_cost)],
        "last_entry": latest.entry_number if latest else None,
        "typed": [payload.unit.value, str(conversion.old_quantity), str(conversion.new_quantity)],
        "suppliers": sorted([str(row.supplier_id), str(row.price)] for row in suppliers),
        "packages": sorted([str(each.id), each.name, str(each.factor), each.is_active] for each in item.packages),
        "modules": {name: plan.fingerprint for name, plan in plans.items()},
    }
    token = hashlib.sha256(json.dumps(seen, sort_keys=True).encode()).hexdigest()
    return _Review(old, conversion, plans, suppliers, token)


# --- preview ---------------------------------------------------------------------------------------


async def preview_unit_change(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: UnitChangePreviewIn
) -> UnitChangePreviewOut:
    """What the change will do, field by field (§4.1). Nothing is locked: the token tells, at the
    confirmation, whether what the person checked still holds."""
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id)
    if item is None:
        raise errors.item_not_found()
    await refuse_replaced(session, item)
    review = await _review(session, ctx, item, payload)
    old, conversion, unit = review.item, review.conversion, payload.unit
    quantity, cost = opening_of(old, conversion)
    minimum, maximum = converted_limits(item.min_stock, item.max_stock, conversion)
    equivalent, is_exact = conversion.one_new(factor_to_base(unit))
    moved = {key: count for plan in review.plans.values() for key, count in plan.moved.items()}
    return UnitChangePreviewOut(
        review_token=None if review.blocks else review.token,
        item=UnitChangeItemOut(
            id=item.id, name=item.name, unit=old.unit, stock=to_display(old.balance, old.unit),
            average_cost=display_cost(old.average_cost, old.unit),
            stock_value=stock_value(old.balance, old.average_cost),
        ),
        new_item=UnitChangeNewItemOut(
            name=item.name, unit=unit, stock=to_display(quantity, unit), average_cost=display_cost(cost, unit),
            stock_value=stock_value(quantity, cost),
            min_stock=to_display(minimum, unit) if minimum is not None else None,
            max_stock=to_display(maximum, unit) if maximum is not None else None,
        ),
        conversion=UnitChangeConversionOut(
            new_unit=unit, equivalent_quantity=equivalent, equivalent_unit=Unit(old.base_unit), is_exact=is_exact
        ),
        old_item_name=await free_replaced_name(session, ctx.company_id, item.name, old.unit),
        lost_packages=[package.name for package in item.packages if package.is_active],
        suppliers=[
            UnitChangeSupplierOut(
                name=row.supplier_name,
                old_price=display_cost(row.price, old.unit),
                new_price=display_cost(supplier_bridge.converted_price(row.price, conversion), unit),
            )
            for row in review.suppliers
        ],
        recipes=[
            UnitChangeRecipeOut.model_validate(change) for plan in review.plans.values() for change in plan.recipes
        ],
        moved=UnitChangeMovedOut.model_validate(moved),
        blocks=[UnitChangeBlockOut.model_validate(block) for block in review.blocks],
    )  # fmt: skip


# --- confirmation ----------------------------------------------------------------------------------


async def change_unit(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: UnitChangeIn
) -> UnitChangedOut:
    """§6.3: all or nothing, in one commit. Order: 404, password, references, item, rules, token."""
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id)
    if item is None:
        raise errors.item_not_found()
    # Before the lock: Argon2 is slow and would hold the whole company (D3)
    if not await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=payload.password
    ):
        logger.warning(
            "inventory_unit_change_password_rejected",
            extra={"company_id": str(ctx.company_id), "item_id": str(item_id), "actor_id": str(ctx.user_id)},
        )
        raise errors.invalid_password()
    await claim_item_references(session, ctx)
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
    if item is None:
        raise errors.item_not_found()  # deleted meanwhile
    if item.replaced_by_id is not None:
        done = await repository.replacement_of(session, company_id=ctx.company_id, old_item_id=item.id)
        if done is not None and done.review_token == payload.review_token:
            # The same confirmation again, its answer was lost (D2)
            await session.commit()
            return UnitChangedOut(old_item_id=item.id, item=await get_item_out(session, ctx, done.new_item_id))
        await refuse_replaced(session, item)
    review = await _review(session, ctx, item, payload)
    if review.blocks:
        raise errors.unit_change_blocked([(block.code, block.message) for block in review.blocks])
    if review.token != payload.review_token:
        raise errors.unit_change_review_stale()
    old_id = item.id
    try:
        old, new = await stage_replacement(
            session, ctx, item, review.conversion, payload.unit,
            from_balance=review.item.balance > 0, review_token=review.token,
        )  # fmt: skip
        choices = ReplacementChoices(tuple((row.recipe_id, row.quantity) for row in payload.recipes))
        for handler in replacement_handlers():
            await handler.apply(session, ctx, old, new, review.conversion, choices)
        await session.commit()
    except DBAPIError as exc:
        refusal = _refusal(exc)
        if refusal is None:
            raise
        raise refusal from None
    logger.info(
        "inventory_unit_changed",
        extra={
            "company_id": str(ctx.company_id),
            "item_id": str(old_id),
            "new_item_id": str(new.id),
            "actor_id": str(ctx.user_id),
            "from_unit": old.unit.value,
            "to_unit": new.unit.value,
            "moved": {key: count for plan in review.plans.values() for key, count in plan.moved.items()},
        },
    )
    return UnitChangedOut(old_item_id=old_id, item=await get_item_out(session, ctx, new.id))


def _refusal(exc: DBAPIError) -> AppError | None:
    """What the person can solve, among the errors of the database (§6.3); None is a defect."""
    code = getattr(exc.orig, "sqlstate", None)
    if code in _BUSY:
        return errors.unit_change_busy()
    if code == _TOO_LARGE:
        return errors.unit_change_too_large()
    if constraint_name(exc) in (ITEM_UNIQUE_NAME_CONSTRAINT, ITEM_UNIQUE_SKU_CONSTRAINT):
        return errors.unit_change_review_stale()  # the name or the SKU was taken by a registration meanwhile
    return None
