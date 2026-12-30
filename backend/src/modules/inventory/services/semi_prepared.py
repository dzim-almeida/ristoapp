"""The item of a sub-recipe, written only by the recipes module through public.py
(Inventory 12 §6.3, tech-spec decisions 7 and 8). Nothing here commits: the recipe's use
case owns the transaction. Errors are the contract's own exceptions, never the API's."""

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import MONEY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    ITEM_UNIQUE_NAME_CONSTRAINT,
    AuditAction,
    InventoryCategory,
    InventoryItem,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import ItemKind, Unit
from src.modules.inventory.services.contract import InventoryContractError  # noqa: F401 (re-exported)
from src.modules.inventory.services import audit, groups
from src.modules.inventory.services.categories import audit_category, category_snapshot, constraint_name
from src.modules.inventory.services.items import (
    HistoryKeepsItemError,
    ItemReferencedError,
    add_initial_balance,
    audit_item,
    delete_newly_created,
    item_snapshot,
)
from src.modules.inventory.services.stock_items import StockItemInfo, get_stock_items
from src.modules.inventory.units import base_unit_of, factor_to_base, to_base
from src.modules.inventory.valuation import round_half_up

logger = logging.getLogger(__name__)

# Units of control of a sub-recipe (PDF): the base unit comes from them
_CONTROL_UNITS = frozenset({Unit.KG, Unit.L, Unit.UN})


@dataclass(frozen=True, slots=True)
class SemiPreparedRequest:
    """The item of a sub-recipe (tech-spec decisions 7 and 8). Quantities in `unit`."""

    name: str  # already cleaned (clean_name)
    unit: Unit  # unit of control: kg, l or un
    min_stock: Decimal | None  # None = to be defined later ("limites pendentes", Inventory 68)
    max_stock: Decimal | None
    initial_quantity: Decimal  # 0 = no initial balance
    unit_cost: Decimal | None  # theoretical cost per BASE unit; required when initial_quantity > 0
    category_name: str  # the sub-recipe's category; the item takes the stock category of the same name


class SemiPreparedNameTakenError(InventoryContractError):
    def __init__(self, *, inactive: bool) -> None:
        super().__init__("an item with this name already exists")
        self.inactive = inactive


class SemiPreparedInUseError(InventoryContractError):
    """It has more than an initial balance and reversals, or another table points to it."""

    def __init__(self) -> None:
        super().__init__("the item of this sub-recipe was already used")


def _check_request(request: SemiPreparedRequest) -> None:
    """The recipes module validates first and answers with its own field errors."""
    if request.unit not in _CONTROL_UNITS:
        raise InventoryContractError("the unit of a semi-prepared item must be kg, l or un")
    minimum, maximum = request.min_stock, request.max_stock
    if minimum is not None and minimum < 0:
        raise InventoryContractError("min_stock must be >= 0")
    if maximum is not None and maximum <= (minimum or 0):
        raise InventoryContractError("max_stock must be above zero and above min_stock")
    if request.initial_quantity < 0:
        raise InventoryContractError("initial_quantity must be >= 0")
    if request.initial_quantity > 0 and (request.unit_cost is None or request.unit_cost < 0):
        raise InventoryContractError("an initial balance needs a unit_cost >= 0")


async def _produced_category(session: AsyncSession, ctx: SecurityContext, name: str) -> InventoryCategory:
    """The stock category named after the sub-recipe's (groups decision 10): created when missing,
    outside the limit of categories (it is the system's, as "Semi-preparados" was, Tech-spec decision
    36), reactivated when inactive, and linked to the system group "Preparos"."""
    normalized = normalize_name(name)
    category = await repository.find_category_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if category is None:
        inserted = await repository.insert_categories_skipping_existing(
            session, company_id=ctx.company_id, created_by=ctx.user_id, names=[name]
        )
        if inserted:
            [category] = inserted
            changes = audit.diff({}, category_snapshot(category))
            await audit_category(session, ctx, category, AuditAction.CREATE, changes)
        else:  # created by a concurrent transaction meanwhile
            category = await repository.find_category_by_normalized_name(
                session, company_id=ctx.company_id, normalized_name=normalized
            )
            assert category is not None
    if not category.is_active:
        before = category_snapshot(category)
        category.is_active = True
        await session.flush()
        await audit_category(
            session, ctx, category, AuditAction.REACTIVATE, audit.diff(before, category_snapshot(category))
        )
    await groups.ensure_system_link(session, ctx, await groups.production_group(session, ctx), category)
    return category


async def _check_name_free(
    session: AsyncSession, ctx: SecurityContext, normalized_name: str, item_id: uuid.UUID | None = None
) -> None:
    """Same rule as the item registration (D5), inactive items included."""
    same_name = await repository.find_item_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized_name
    )
    if same_name is not None and same_name.id != item_id:
        raise SemiPreparedNameTakenError(inactive=not same_name.is_active)


async def _flush_item(session: AsyncSession, write) -> None:
    """Savepoint around a write that may hit the unique name: a lost race becomes the
    contract's error and the session stays usable."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if constraint_name(exc) == ITEM_UNIQUE_NAME_CONSTRAINT:
            raise SemiPreparedNameTakenError(inactive=False) from None
        raise


async def create_semi_prepared(
    session: AsyncSession, ctx: SecurityContext, request: SemiPreparedRequest
) -> StockItemInfo:
    """The item of a new sub-recipe, with its initial balance at the theoretical cost."""
    _check_request(request)
    normalized_name = normalize_name(request.name)
    await _check_name_free(session, ctx, normalized_name)
    category = await _produced_category(session, ctx, request.category_name)
    group = await groups.production_group(session, ctx)  # Inventory 47 §6.6

    factor = factor_to_base(request.unit)
    item = InventoryItem(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        group_id=group.id,
        category_id=category.id,
        name=request.name,
        normalized_name=normalized_name,
        sku=None,
        normalized_sku=None,
        description=None,
        base_unit=base_unit_of(request.unit),
        unit=request.unit,
        min_stock=to_base(request.min_stock, factor) if request.min_stock is not None else None,
        max_stock=to_base(request.max_stock, factor) if request.max_stock is not None else None,
        is_active=True,
        kind=ItemKind.SEMI_PREPARED,
        correction_factor=Decimal("1.00"),
    )
    await _flush_item(session, lambda: repository.add_item(session, item))
    await audit_item(session, ctx, item, AuditAction.CREATE, audit.diff({}, item_snapshot(item)))

    has_stock = request.initial_quantity > 0
    if has_stock:
        assert request.unit_cost is not None  # checked by _check_request
        # Zero cost gives a zero average (agreement P2: the recipe decides whether to call it)
        total_value = round_half_up(to_base(request.initial_quantity, factor) * request.unit_cost, MONEY_PLACES)
        await add_initial_balance(
            session,
            ctx,
            item,
            input_quantity=request.initial_quantity,
            input_unit=request.unit,
            package=None,
            applied_factor=factor,
            total_value=total_value,
        )
    _log("inventory_semi_prepared_created", ctx, item.id, has_initial_balance=has_stock)
    return (await get_stock_items(session, ctx, [item.id]))[item.id]


async def _lock_semi_prepared(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> InventoryItem:
    # Not lock_item: its 404 belongs to the API, the caller gets the contract's error
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
    if item is None:
        raise InventoryContractError("unknown item")
    if item.kind != ItemKind.SEMI_PREPARED:
        raise InventoryContractError("the item is not semi-prepared")
    return item


async def set_semi_prepared_category(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, category_name: str
) -> None:
    """Follows the category of the sub-recipe (groups decision 10). Nothing here commits. The old
    category leaves the system group when no produced item uses it any more (Tech-spec 20 D3)."""
    item = await _lock_semi_prepared(session, ctx, item_id)
    current = (
        await repository.get_category(session, company_id=ctx.company_id, category_id=item.category_id)
        if item.category_id
        else None
    )
    if current is not None and current.normalized_name == normalize_name(category_name):
        return  # the same category: no write, no audit
    category = await _produced_category(session, ctx, category_name)
    previous = item.category_id
    before = {"category_id": str(previous) if previous else None}
    item.category_id = category.id
    await session.flush()
    await audit_item(session, ctx, item, AuditAction.UPDATE, audit.diff(before, {"category_id": str(category.id)}))
    if current is not None:
        await _drop_unused_link(session, ctx, item.group_id, current)
    _log("inventory_semi_prepared_category_changed", ctx, item.id)


async def _drop_unused_link(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, category: InventoryCategory
) -> None:
    """A category no produced item uses any more leaves the system group (Tech-spec 20 D3)."""
    if await repository.count_items_in_group_category(
        session, company_id=ctx.company_id, group_id=group_id, category_id=category.id
    ):
        return
    if not await repository.delete_group_category(
        session, company_id=ctx.company_id, group_id=group_id, category_id=category.id
    ):
        return  # no link: nothing changed, nothing to record
    group = await repository.get_group(session, company_id=ctx.company_id, group_id=group_id)
    assert group is not None
    await groups.audit_group(session, ctx, group, AuditAction.UPDATE, {"category": {"from": category.name, "to": None}})


async def delete_semi_prepared(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> None:
    """The item of a sub-recipe nobody used, with its initial balance (Inventory 69 §6.2). Nothing
    here commits. The caller holds claim_item_references, so no new reference appears meanwhile."""
    item = await _lock_semi_prepared(session, ctx, item_id)
    group_id = item.group_id
    category = (
        await repository.get_category(session, company_id=ctx.company_id, category_id=item.category_id)
        if item.category_id
        else None
    )
    try:
        await delete_newly_created(session, ctx, item)
    except (HistoryKeepsItemError, ItemReferencedError):
        raise SemiPreparedInUseError from None
    if category is not None:
        await _drop_unused_link(session, ctx, group_id, category)
    _log("inventory_semi_prepared_deleted", ctx, item_id)


async def rename_semi_prepared(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, name: str) -> None:
    """Follows the name of the sub-recipe; `name` already cleaned (clean_name)."""
    item = await _lock_semi_prepared(session, ctx, item_id)
    if item.name == name:
        return
    normalized_name = normalize_name(name)
    await _check_name_free(session, ctx, normalized_name, item.id)
    before = {"name": item.name}

    async def write() -> None:
        item.name = name
        item.normalized_name = normalized_name
        await session.flush()

    await _flush_item(session, write)
    await audit_item(session, ctx, item, AuditAction.UPDATE, audit.diff(before, {"name": name}))
    _log("inventory_semi_prepared_renamed", ctx, item.id)


async def set_semi_prepared_status(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, *, is_active: bool
) -> None:
    """Follows the status of the sub-recipe; balance and history stay, as in set_item_status."""
    item = await _lock_semi_prepared(session, ctx, item_id)
    if item.is_active == is_active:
        return
    changes = audit.diff({"is_active": item.is_active}, {"is_active": is_active})
    item.is_active = is_active
    await session.flush()
    action = AuditAction.REACTIVATE if is_active else AuditAction.DEACTIVATE
    await audit_item(session, ctx, item, action, changes)
    _log("inventory_semi_prepared_status_changed", ctx, item.id, is_active=is_active)


def _log(event: str, ctx: SecurityContext, item_id: uuid.UUID, **extra: object) -> None:
    # No values in R$, as the other logs of the module
    logger.info(
        event,
        extra={"company_id": str(ctx.company_id), "item_id": str(item_id), "actor_id": str(ctx.user_id), **extra},
    )
