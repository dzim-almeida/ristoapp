"""Use cases of the inventory items (Inventory 02 §6.7). The company always comes from the
token; stock and value always come from the ledger."""

import logging
import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import (
    BASE_PLACES,
    CORRECTION_FACTOR_PLACES,
    DISPLAY_COST_PLACES,
    SIMILAR_ITEMS_LIMIT,
    SIMILAR_MIN_NORMALIZED_LENGTH,
    SIMILARITY_MIN,
    WORD_SIMILARITY_MIN,
)
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    ITEM_CATEGORY_FK_CONSTRAINT,
    ITEM_GROUP_FK_CONSTRAINT,
    PACKAGE_UNIQUE_NAME_CONSTRAINT,
    ITEM_UNIQUE_NAME_CONSTRAINT,
    ITEM_UNIQUE_SKU_CONSTRAINT,
    AuditAction,
    AuditEntityType,
    InventoryCategory,
    InventoryGroup,
    InventoryItem,
    InventoryItemPackage,
    MovementType,
    StockMovement,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.services import supplier_bridge
from src.modules.inventory.schemas.items import (
    BaseUnit,
    BaseUnitChangeRequest,
    CategoryRefOut,
    GroupRefOut,
    CreateItemRequest,
    ItemKind,
    ItemCookOut,
    ItemListOut,
    ItemOut,
    ItemsSummaryOut,
    ItemsSummaryQuery,
    ListItemsQuery,
    PackageOut,
    SimilarItemOut,
    SimilarItemsQuery,
    Unit,
    UnitDependentRequest,
    UpdateItemRequest,
    UpdateItemStatusRequest,
)
from src.modules.inventory.services import audit, ledger, lots
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.units import base_unit_of, factor_to_base, is_compatible, to_base, to_display
from src.modules.inventory.valuation import (
    entry_total,
    is_below_minimum,
    moving_average_after,
    round_half_up,
    stock_level,
    stock_value,
    unit_cost,
)

logger = logging.getLogger(__name__)


_NEWLY_CREATED_TYPES = frozenset({MovementType.INITIAL_BALANCE, MovementType.REVERSAL})


async def is_newly_created(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> bool:
    """Only initial balances and reversals, or no line at all (decision 12): the item may
    still be deleted or have its base unit changed."""
    types = await repository.movement_types(session, company_id=ctx.company_id, item_id=item_id)
    return types <= _NEWLY_CREATED_TYPES


def can_view_costs(ctx: TenantContext) -> bool:
    """Values in R$ are hidden from cooks (decision 16)."""
    return ctx.role != CompanyRole.COOK


def normalize_sku(sku: str | None) -> str | None:
    return sku.casefold() if sku else None


def _text(value: object) -> object:
    """Audit values must be JSON: decimals and UUIDs become strings."""
    return str(value) if isinstance(value, (Decimal, uuid.UUID)) else value


def item_snapshot(item: InventoryItem) -> dict[str, object]:
    fields = (
        "name", "sku", "group_id", "category_id", "description", "base_unit", "unit",
        "min_stock", "max_stock", "is_active", "kind", "correction_factor", "is_resale",
    )  # fmt: skip
    return {field: _text(getattr(item, field)) for field in fields}


def package_snapshot(package: InventoryItemPackage) -> dict[str, object]:
    return {field: _text(getattr(package, field)) for field in ("item_id", "name", "factor", "is_active")}


async def audit_item(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, action: AuditAction, changes: audit.Changes
) -> None:
    await audit.record(
        session,
        ctx,
        entity_type=AuditEntityType.ITEM,
        entity_id=item.id,
        item_id=item.id,
        entity_name=item.name,
        action=action,
        changes=changes,
    )


async def audit_package(
    session: AsyncSession,
    ctx: SecurityContext,
    package: InventoryItemPackage,
    action: AuditAction,
    changes: audit.Changes,
) -> None:
    await audit.record(
        session,
        ctx,
        entity_type=AuditEntityType.PACKAGE,
        entity_id=package.id,
        item_id=package.item_id,
        entity_name=package.name,
        action=action,
        changes=changes,
    )


def _check_units(payload: UnitDependentRequest, base: BaseUnit) -> None:
    for index, package in enumerate(payload.packages):
        if not is_compatible(package.factor.unit, base):
            raise errors.unit_not_allowed(f"packages.{index}.factor.unit")
    if payload.initial_stock.unit is not None and not is_compatible(payload.initial_stock.unit, base):
        raise errors.unit_not_allowed("initial_stock.unit")


async def check_item_category(session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID) -> None:
    """The category must be of the company and active. FOR SHARE keeps it until the commit."""
    category = await repository.get_category(
        session, company_id=ctx.company_id, category_id=category_id, for_share=True
    )
    if category is None:
        raise errors.category_not_found_for_item()
    if not category.is_active:
        raise errors.category_inactive()


async def check_item_group_and_category(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, category_id: uuid.UUID | None
) -> None:
    """The group of the company; the category, when sent, active and linked to it. The link is
    read FOR SHARE: an unlink waits for this commit (Inventory 46 §6.6)."""
    group = await repository.get_group(session, company_id=ctx.company_id, group_id=group_id)
    if group is None:
        raise errors.group_not_found_for_item()
    if category_id is None:
        return
    await check_item_category(session, ctx, category_id)  # 404 and CATEGORY_INACTIVE, as before
    if not await repository.get_group_category_for_share(
        session, company_id=ctx.company_id, group_id=group_id, category_id=category_id
    ):
        raise errors.category_not_in_group()


def category_label(category: InventoryCategory | None, group: InventoryGroup) -> str:
    """The category name, or the group's when the item has none (groups decision 8)."""
    return category.name if category is not None else group.name


def category_ref(category: InventoryCategory | None) -> CategoryRefOut | None:
    if category is None:
        return None
    return CategoryRefOut(id=category.id, name=category.name, is_active=category.is_active)


def group_ref(group: InventoryGroup) -> GroupRefOut:
    return GroupRefOut(id=group.id, name=group.name, is_system=group.is_system)


async def check_item_uniqueness(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    normalized_name: str | None,
    normalized_sku: str | None,
    item_id: uuid.UUID | None = None,
) -> None:
    """Right message before writing; the constraints still decide a race."""
    if normalized_name is not None:
        same_name = await repository.find_item_by_normalized_name(
            session, company_id=ctx.company_id, normalized_name=normalized_name
        )
        if same_name is not None and same_name.id != item_id:
            raise errors.item_already_exists(inactive=not same_name.is_active)
    if normalized_sku is not None:
        same_sku = await repository.find_item_by_normalized_sku(
            session, company_id=ctx.company_id, normalized_sku=normalized_sku
        )
        if same_sku is not None and same_sku.id != item_id:
            raise errors.sku_already_exists()


def item_integrity_error(exc: IntegrityError) -> Exception:
    """The AppError for a race lost on a constraint of the items table, or the error itself."""
    name = constraint_name(exc)
    if name == ITEM_UNIQUE_NAME_CONSTRAINT:
        return errors.item_already_exists(inactive=False)
    if name == ITEM_UNIQUE_SKU_CONSTRAINT:
        return errors.sku_already_exists()
    if name == ITEM_CATEGORY_FK_CONSTRAINT:
        return errors.category_not_found_for_item()
    if name == ITEM_GROUP_FK_CONSTRAINT:
        return errors.group_not_found_for_item()  # the group was deleted meanwhile
    return exc


async def create_item(session: AsyncSession, ctx: SecurityContext, payload: CreateItemRequest) -> ItemOut:
    """Item, packages and initial balance in one transaction (§6.7.1)."""
    item = await stage_item(session, ctx, payload)
    await session.commit()
    logger.info(
        "inventory_item_created",
        extra={
            "company_id": str(ctx.company_id),
            "item_id": str(item.id),
            "actor_id": str(ctx.user_id),
            "packages": len(payload.packages),
            "suppliers": len(payload.suppliers),
            "has_initial_balance": payload.initial_stock.quantity > 0,
        },
    )
    return await get_item_out(session, ctx, item.id)


async def stage_item(session: AsyncSession, ctx: SecurityContext, payload: CreateItemRequest) -> InventoryItem:
    """The same registration rules, without committing: bulk imports use one transaction."""
    base = base_unit_of(payload.unit)
    _check_units(payload, base)
    has_stock = payload.initial_stock.quantity > 0
    if has_stock and payload.initial_cost is None:
        raise errors.initial_cost_required()
    await check_item_group_and_category(session, ctx, payload.group_id, payload.category_id)
    normalized_name = normalize_name(payload.name)
    normalized_sku = normalize_sku(payload.sku)
    await check_item_uniqueness(session, ctx, normalized_name=normalized_name, normalized_sku=normalized_sku)
    # Before any write: a missing or inactive supplier leaves nothing to undo (Inventory 58)
    locked_suppliers = await supplier_bridge.lock_new_item_suppliers(session, ctx, payload.suppliers) if payload.suppliers else {}

    display_factor = factor_to_base(payload.unit)
    item = InventoryItem(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        group_id=payload.group_id,
        category_id=payload.category_id,
        name=payload.name,
        normalized_name=normalized_name,
        sku=payload.sku,
        normalized_sku=normalized_sku,
        description=payload.description,
        base_unit=base,
        unit=payload.unit,
        min_stock=to_base(payload.min_stock, display_factor) if payload.min_stock is not None else None,
        max_stock=to_base(payload.max_stock, display_factor) if payload.max_stock is not None else None,
        is_active=True,
        kind=ItemKind.RAW,  # semi-prepared items come only from a recipe (tech-spec decision 38)
        correction_factor=payload.correction_factor.quantize(CORRECTION_FACTOR_PLACES),
        is_resale=payload.is_resale,
    )
    try:
        async with session.begin_nested():
            await repository.add_item(session, item)
    except IntegrityError as exc:
        raise item_integrity_error(exc) from None

    # Item first in the audit, then its packages
    await audit_item(session, ctx, item, AuditAction.CREATE, audit.diff({}, item_snapshot(item)))
    packages = await _add_packages(session, ctx, item, payload)
    if has_stock:
        await _add_requested_balance(session, ctx, item, payload, packages)
    if payload.suppliers:
        await supplier_bridge.stage_new_item_links(session, ctx, item, payload.suppliers, locked_suppliers)

    return item


async def add_initial_balance(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    *,
    input_quantity: Decimal,
    input_unit: Unit | None,
    package: InventoryItemPackage | None,
    applied_factor: Decimal,
    total_value: Decimal,
) -> StockMovement:
    """The first ledger line of an item, with its cost (plan §6). The average uses the real
    previous line: none at registration, zero balance after a base unit change."""
    quantity = to_base(input_quantity, applied_factor)
    cost = unit_cost(total_value, quantity)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    balance = latest.balance_after if latest else Decimal(0)
    average = latest.average_cost_after if latest else None
    movement = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=item.id,
            movement_type=MovementType.INITIAL_BALANCE,
            input_quantity=input_quantity,
            input_unit=input_unit,
            package_id=package.id if package else None,
            applied_factor=applied_factor,
            quantity=quantity,
            total_value=total_value,
            unit_cost=cost,
            average_cost_after=moving_average_after(balance, average, quantity, total_value),
        ),
    )
    # The initial balance of a sub-recipe goes to "Sem lote" (decision 45)
    await lots.allocate(session, ctx, item, movement, order=lots.AllocationOrder.INCOMING)
    return movement


def display_cost(cost_per_base: Decimal | None, unit: Unit) -> Decimal | None:
    """Cost per display unit, 4 places (R$ 0.01075/g -> R$ 10.7500/kg)."""
    if cost_per_base is None:
        return None
    return round_half_up(cost_per_base * factor_to_base(unit), DISPLAY_COST_PLACES)


def build_item_out(
    item: InventoryItem,
    snapshot: repository.StockSnapshot,
    in_use: set[uuid.UUID],
    *,
    show_costs: bool,
    newly_created: bool,
    lot_figures: repository.LotFigures | None = None,
) -> ItemOut:
    """`lot_figures` of a semi-prepared item (Inventory 17); None for a raw one."""
    unit = Unit(item.unit)
    semi = item.kind == ItemKind.SEMI_PREPARED
    figures = lot_figures or repository.LotFigures(lotted=Decimal(0), expired=Decimal(0))
    unlotted = snapshot.balance - figures.lotted
    return ItemOut(
        id=item.id,
        name=item.name,
        sku=item.sku,
        description=item.description,
        category=category_ref(item.category),
        group=group_ref(item.group),
        unit=unit,
        base_unit=BaseUnit(item.base_unit),
        min_stock=to_display(item.min_stock, unit) if item.min_stock is not None else None,
        max_stock=to_display(item.max_stock, unit) if item.max_stock is not None else None,
        stock=to_display(snapshot.balance, unit),
        stock_level=stock_level(snapshot.balance, item.min_stock, item.max_stock),
        average_cost=display_cost(snapshot.average_cost, unit) if show_costs else None,
        last_purchase_cost=display_cost(snapshot.last_purchase_cost, unit) if show_costs else None,
        stock_value=stock_value(snapshot.balance, snapshot.average_cost) if show_costs else None,
        is_active=item.is_active,
        is_newly_created=newly_created,
        kind=ItemKind(item.kind),
        correction_factor=item.correction_factor.quantize(CORRECTION_FACTOR_PLACES),
        is_resale=item.is_resale,
        packages=[
            PackageOut(
                id=package.id,
                name=package.name,
                factor=package.factor.quantize(BASE_PLACES),
                factor_display=to_display(package.factor, unit),
                is_active=package.is_active,
                in_use=package.id in in_use,
            )
            for package in item.packages
        ],
        unlotted_quantity=to_display(unlotted, unit) if semi else None,
        expired_quantity=to_display(figures.expired, unit) if semi else None,
        last_counted_at=item.last_counted_at,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


async def get_item_out(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> ItemOut | ItemCookOut:
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id)
    if item is None:
        raise errors.item_not_found()
    if is_cook(ctx):
        [row] = await repository.get_items_by_ids(session, company_id=ctx.company_id, item_ids=[item.id], with_category=True)
        return _cook_out(row, row.category, row.group)
    snapshots = await repository.get_stock_snapshots(session, company_id=ctx.company_id, item_ids=[item.id])
    in_use = await repository.packages_in_use(
        session, company_id=ctx.company_id, package_ids=[package.id for package in item.packages]
    )
    return build_item_out(
        item,
        snapshots[item.id],
        in_use,
        show_costs=can_view_costs(ctx),
        newly_created=await is_newly_created(session, ctx, item.id),
        lot_figures=(
            await repository.lot_figures_by_item(
                session, company_id=ctx.company_id, item_ids=[item.id], now=lots.now_utc()
            )
        ).get(item.id),
    )


async def find_similar(session: AsyncSession, ctx: SecurityContext, query: SimilarItemsQuery) -> list[SimilarItemOut]:
    """Warning only: the operator may go on unless the name is identical (plan §3)."""
    normalized = normalize_name(query.name)
    if len(normalized) < SIMILAR_MIN_NORMALIZED_LENGTH:
        return []
    rows = await repository.find_similar_items(
        session,
        company_id=ctx.company_id,
        normalized_name=normalized,
        exclude_item_id=query.exclude_item_id,
        similarity_min=SIMILARITY_MIN,
        word_similarity_min=WORD_SIMILARITY_MIN,
        limit=SIMILAR_ITEMS_LIMIT,
    )
    return [
        SimilarItemOut(id=item.id, name=item.name, is_active=item.is_active, is_exact=is_exact)
        for item, is_exact in rows
    ]


# --- list and summary (Inventory 03) ----------------------------------------------------------


def _to_list_out(row: repository.ItemRow, snapshot: repository.StockSnapshot, show_costs: bool) -> ItemListOut:
    item = row.item
    unit = Unit(item.unit)
    return ItemListOut(
        id=item.id,
        name=item.name,
        sku=item.sku,
        category=category_ref(row.category),
        group=group_ref(row.group),
        unit=unit,
        stock=to_display(row.balance, unit),
        min_stock=to_display(item.min_stock, unit) if item.min_stock is not None else None,
        stock_level=stock_level(row.balance, item.min_stock, item.max_stock),
        average_cost=display_cost(snapshot.average_cost, unit) if show_costs else None,
        stock_value=stock_value(row.balance, snapshot.average_cost) if show_costs else None,
        is_active=item.is_active,
        kind=ItemKind(item.kind),
        correction_factor=item.correction_factor.quantize(CORRECTION_FACTOR_PLACES),
        is_resale=item.is_resale,
        last_counted_at=item.last_counted_at,
    )


def is_cook(ctx: TenantContext) -> bool:
    """A cook sees no stock figure (count decision 122); the device reads as a cook (CORE-02)."""
    return ctx.role == CompanyRole.COOK


def _cook_out(item: InventoryItem, category: InventoryCategory | None, group: InventoryGroup) -> ItemCookOut:
    return ItemCookOut(
        id=item.id,
        name=item.name,
        unit=Unit(item.unit),
        kind=ItemKind(item.kind),
        category=category_ref(category),
        group=group_ref(group),
        is_active=item.is_active,
        is_resale=item.is_resale,
        correction_factor=item.correction_factor.quantize(CORRECTION_FACTOR_PLACES),
    )


async def list_items(
    session: AsyncSession, ctx: TenantContext, query: ListItemsQuery
) -> tuple[list[ItemListOut] | list[ItemCookOut], int]:
    rows, total = await repository.list_items(session, company_id=ctx.company_id, query=query)
    if is_cook(ctx):
        return [_cook_out(row.item, row.category, row.group) for row in rows], total
    # One query for the costs of the whole page, never one per row
    snapshots = await repository.get_stock_snapshots(
        session, company_id=ctx.company_id, item_ids=[row.item.id for row in rows]
    )
    show_costs = can_view_costs(ctx)
    return [_to_list_out(row, snapshots[row.item.id], show_costs) for row in rows], total


async def get_summary(session: AsyncSession, ctx: SecurityContext, query: ItemsSummaryQuery) -> ItemsSummaryOut:
    """Numbers of the whole company, or of one kind of item (tech-spec decision 37) and of some
    groups (groups decision 13); the other list filters never apply. The value counts every item
    with stock, inactive ones included (inactivating keeps the goods in stock); the counts consider
    active items only (Inventory 03 D4). The active categories are the ones linked to the groups."""
    states = await repository.list_item_states(
        session, company_id=ctx.company_id, kind=query.kind, group_ids=query.group_id
    )
    snapshots = await repository.get_stock_snapshots(
        session, company_id=ctx.company_id, item_ids=[state.id for state in states]
    )
    active = [state for state in states if state.is_active]
    below_minimum = sum(
        1
        for state in active
        if is_below_minimum(snapshots[state.id].balance, state.min_stock, state.max_stock)
    )
    total_value: Decimal | None = None
    if can_view_costs(ctx):
        total_value = sum(
            (stock_value(snapshots[state.id].balance, snapshots[state.id].average_cost) for state in states),
            Decimal("0.00"),
        )
    return ItemsSummaryOut(
        total_stock_value=total_value,
        active_items=len(active),
        below_minimum=below_minimum,
        pending_limits=sum(state.min_stock is None or state.max_stock is None for state in states),
        active_categories=await repository.count_active_categories(
            session, company_id=ctx.company_id, group_ids=query.group_id
        ),
    )


# --- item lifecycle (Inventory 04) ------------------------------------------------------------
# Every write locks the item first (decision 20): deletion, base unit change and package
# changes read the ledger and the packages only with the lock held.

_UPDATE_FIELDS = (
    "name", "sku", "group_id", "category_id", "description", "unit", "min_stock", "max_stock",
    "correction_factor", "is_resale",
)  # fmt: skip


def _log(event: str, ctx: SecurityContext, item_id: uuid.UUID, **extra: object) -> None:
    logger.info(
        event,
        extra={"company_id": str(ctx.company_id), "item_id": str(item_id), "actor_id": str(ctx.user_id), **extra},
    )


async def lock_item(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> InventoryItem:
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
    if item is None:
        raise errors.item_not_found()
    return item


async def lock_items(
    session: AsyncSession,
    ctx: SecurityContext,
    item_ids: list[uuid.UUID],
    fields: dict[uuid.UUID, str] | None = None,
) -> dict[uuid.UUID, InventoryItem]:
    """Several items locked in one query ordered by id (Inventory 53 §6.2.5): two callers with
    overlapping sets never wait for each other. A missing id is a 404 carrying the field of the first
    row that uses it (`fields`)."""
    rows = await repository.lock_items_by_ids(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    found = {item.id: item for item in rows}
    for item_id in item_ids:
        if item_id not in found:
            if fields and item_id in fields:
                raise errors.item_not_found_at(fields[item_id])
            raise errors.item_not_found()
    return found


def refuse_semi_prepared(item: InventoryItem) -> None:
    """Status, base unit and packages of a sub-recipe item follow the recipe (Inventory 12 §6.5)."""
    if item.kind == ItemKind.SEMI_PREPARED:
        raise errors.semi_prepared_managed_by_recipe()


async def update_item(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: UpdateItemRequest
) -> ItemOut:
    """Registration data; the base unit never changes here (§6.2)."""
    item = await lock_item(session, ctx, item_id)
    sent = payload.model_fields_set
    unit = payload.unit if payload.unit is not None else Unit(item.unit)
    if base_unit_of(unit) != BaseUnit(item.base_unit):
        raise errors.unit_not_allowed("unit", errors.OTHER_QUANTITY_MESSAGE)
    group_id = payload.group_id if payload.group_id is not None else item.group_id
    category_id = payload.category_id if "category_id" in sent else item.category_id  # null clears it (D2)
    if item.kind != ItemKind.SEMI_PREPARED and (group_id != item.group_id or category_id != item.category_id):
        # The resulting pair; the API never clears the category on its own (D1)
        await check_item_group_and_category(session, ctx, group_id, category_id)

    proposed: dict[str, object] = {
        "name": payload.name if payload.name is not None else item.name,
        "sku": payload.sku if "sku" in sent else item.sku,
        "group_id": group_id,
        "category_id": category_id,
        "description": payload.description if "description" in sent else item.description,
        "unit": unit.value,
        "min_stock": item.min_stock,
        "max_stock": item.max_stock,
        "correction_factor": (
            payload.correction_factor if payload.correction_factor is not None else item.correction_factor
        ).quantize(CORRECTION_FACTOR_PLACES),
        "is_resale": payload.is_resale if payload.is_resale is not None else item.is_resale,
    }
    if payload.min_stock is not None and payload.max_stock is not None:
        factor = factor_to_base(unit)
        proposed["min_stock"] = to_base(payload.min_stock, factor)
        proposed["max_stock"] = to_base(payload.max_stock, factor)
    before = {field: _text(getattr(item, field)) for field in _UPDATE_FIELDS}
    changes = audit.diff(before, {field: _text(value) for field, value in proposed.items()})
    if not changes:
        return await get_item_out(session, ctx, item.id)  # nothing changed: no write, no audit
    if item.kind == ItemKind.SEMI_PREPARED:
        # After the diff: the current values pass (groups decision 10)
        for field in ("name", "group_id", "category_id"):
            if field in changes:
                raise errors.semi_prepared_managed_by_recipe(field)
    if item.kind == ItemKind.SEMI_PREPARED and proposed["is_resale"]:
        raise errors.resale_not_allowed()  # after the diff: false on a semi-prepared item is no change

    new_name = payload.name if payload.name is not None else item.name
    new_sku = payload.sku if "sku" in sent else item.sku
    await check_item_uniqueness(
        session,
        ctx,
        normalized_name=normalize_name(new_name) if "name" in changes else None,
        normalized_sku=normalize_sku(new_sku) if "sku" in changes else None,
        item_id=item.id,
    )
    for field, value in proposed.items():
        setattr(item, field, value)
    item.normalized_name = normalize_name(item.name)
    item.normalized_sku = normalize_sku(item.sku)
    try:
        async with session.begin_nested():
            await session.flush()
    except IntegrityError as exc:
        raise item_integrity_error(exc) from None
    await audit_item(session, ctx, item, AuditAction.UPDATE, changes)
    await session.commit()
    _log("inventory_item_updated", ctx, item.id, fields=sorted(changes))
    return await get_item_out(session, ctx, item.id)


async def set_item_status(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: UpdateItemStatusRequest
) -> ItemOut:
    """Balance and history stay as they are (plan §7)."""
    item = await lock_item(session, ctx, item_id)
    refuse_semi_prepared(item)  # even for the current status (Inventory 12 D6)
    if item.is_active == payload.is_active:
        return await get_item_out(session, ctx, item.id)
    changes = audit.diff({"is_active": item.is_active}, {"is_active": payload.is_active})
    item.is_active = payload.is_active
    await session.flush()
    action = AuditAction.REACTIVATE if payload.is_active else AuditAction.DEACTIVATE
    await audit_item(session, ctx, item, action, changes)
    await session.commit()
    _log("inventory_item_status_changed", ctx, item.id, is_active=payload.is_active)
    return await get_item_out(session, ctx, item.id)


def _reversal_of(original: StockMovement) -> StockMovement:
    """Opposite line of an initial balance; the original stays untouched (plan §7). The balance
    in the old base goes back to zero, so there is no average cost after it."""
    return StockMovement(
        item_id=original.item_id,
        movement_type=MovementType.REVERSAL,
        reversal_of_id=original.id,
        input_quantity=-original.input_quantity,
        input_unit=original.input_unit,
        package_id=original.package_id,
        applied_factor=original.applied_factor,
        quantity=-original.quantity,
        total_value=-original.total_value if original.total_value is not None else None,
        unit_cost=original.unit_cost,
        average_cost_after=None,
    )


async def change_base_unit(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: BaseUnitChangeRequest
) -> ItemOut:
    """Reversal of the current initial balance and a new one in the new base, with the item
    locked from start to end (decision 12, §6.4)."""
    item = await lock_item(session, ctx, item_id)
    refuse_semi_prepared(item)
    if not item.is_active:
        raise errors.item_inactive()
    if not await is_newly_created(session, ctx, item.id):
        raise errors.item_not_newly_created()
    new_base = base_unit_of(payload.unit)
    if new_base == BaseUnit(item.base_unit):
        raise errors.unit_not_allowed("unit", errors.SAME_QUANTITY_MESSAGE)
    _check_units(payload, new_base)
    has_stock = payload.initial_stock.quantity > 0
    if has_stock and payload.initial_cost is None:
        raise errors.initial_cost_required()
    old_base = item.base_unit

    # 1. Reverse the current initial balance (pair original + reversal sums zero)
    original = await repository.current_initial_balance(session, company_id=ctx.company_id, item_id=item.id)
    if original is not None:
        await ledger.append(session, ctx, _reversal_of(original), effective_at=original.effective_at)

    # 2. Old packages: factors lose their meaning. Used ones are kept inactive, the others go
    old_packages = list(item.packages)
    in_use = await repository.packages_in_use(
        session, company_id=ctx.company_id, package_ids=[package.id for package in old_packages]
    )
    for package in old_packages:
        if package.id in in_use:
            if package.is_active:
                await audit_package(
                    session, ctx, package, AuditAction.DEACTIVATE, audit.diff({"is_active": True}, {"is_active": False})
                )
                package.is_active = False
                await session.flush()
        else:
            await audit_package(session, ctx, package, AuditAction.DELETE, audit.diff(package_snapshot(package), {}))
            await repository.delete_package(session, package)

    # 3. The item in the new base
    display_factor = factor_to_base(payload.unit)
    before = {field: _text(getattr(item, field)) for field in ("base_unit", "unit", "min_stock", "max_stock")}
    item.base_unit = new_base
    item.unit = payload.unit
    item.min_stock = to_base(payload.min_stock, display_factor)
    item.max_stock = to_base(payload.max_stock, display_factor)
    await session.flush()
    after = {field: _text(getattr(item, field)) for field in ("base_unit", "unit", "min_stock", "max_stock")}
    await audit_item(session, ctx, item, AuditAction.UPDATE, audit.diff(before, after))

    # 4. New packages and the new initial balance, as in the registration
    packages = await _add_packages(session, ctx, item, payload)
    if has_stock:
        await _add_requested_balance(session, ctx, item, payload, packages)

    # A price per gram means nothing per milliliter (Inventory 53 D7); the item is locked
    await supplier_bridge.clear_item_prices(session, ctx, item.id)

    await session.commit()
    _log("inventory_item_base_unit_changed", ctx, item.id, from_base=old_base, to_base=new_base.value)
    return await get_item_out(session, ctx, item.id)


async def _add_packages(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, payload: UnitDependentRequest
) -> list[InventoryItemPackage]:
    packages: list[InventoryItemPackage] = []
    for index, request in enumerate(payload.packages):
        package = InventoryItemPackage(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=item.id,
            name=request.name,
            normalized_name=normalize_name(request.name),
            factor=to_base(request.factor.quantity, factor_to_base(request.factor.unit)),
            is_active=True,
        )
        try:
            async with session.begin_nested():
                await repository.add_package(session, package)
        except IntegrityError as exc:
            # Same name as an old package kept inactive by a base unit change
            if constraint_name(exc) == PACKAGE_UNIQUE_NAME_CONSTRAINT:
                raise errors.package_already_exists(f"packages.{index}.name") from None
            raise
        await audit_package(session, ctx, package, AuditAction.CREATE, audit.diff({}, package_snapshot(package)))
        packages.append(package)
    return packages


async def _add_requested_balance(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    payload: UnitDependentRequest,
    packages: list[InventoryItemPackage],
) -> None:
    assert payload.initial_cost is not None  # checked by the caller
    stock = payload.initial_stock
    # The schema guarantees exactly one of package_index and unit
    package = packages[stock.package_index] if stock.package_index is not None else None
    input_unit = None if package else stock.unit
    applied_factor = package.factor if package else factor_to_base(Unit(input_unit))
    await add_initial_balance(
        session,
        ctx,
        item,
        input_quantity=stock.quantity,
        input_unit=input_unit,
        package=package,
        applied_factor=applied_factor,
        total_value=entry_total(payload.initial_cost, stock.quantity),
    )


def _is_foreign_key_violation(exc: IntegrityError) -> bool:
    """SQLSTATE 23503: any RESTRICT foreign key still points to the item. The inventory does
    not know the recipes' constraint names (tech-spec decision 5); its own are CASCADE."""
    return getattr(exc.orig, "sqlstate", None) == "23503"


def _movement_snapshot(movement: StockMovement) -> dict[str, object]:
    fields = (
        "id", "movement_type", "input_quantity", "input_unit", "package_id",
        "applied_factor", "quantity", "total_value", "unit_cost",
    )  # fmt: skip
    return {field: _text(getattr(movement, field)) for field in fields}


async def delete_item(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> None:
    """Physical deletion of a newly created item, the only exception to the ledger
    immutability (plan §7). One audit entry keeps the full snapshot (§6.5)."""
    item = await lock_item(session, ctx, item_id)
    if not await is_newly_created(session, ctx, item.id):
        raise errors.item_not_newly_created()
    movements = await repository.list_movements(session, company_id=ctx.company_id, item_id=item.id)
    snapshot: dict[str, object] = item_snapshot(item) | {
        "packages": [
            {key: value for key, value in package_snapshot(package).items() if key != "item_id"}
            | {"id": str(package.id)}
            for package in item.packages
        ],
        "movements": [_movement_snapshot(movement) for movement in movements],
    }
    changes = {key: {"from": value, "to": None} for key, value in snapshot.items()}
    try:
        # Savepoint: a recipe pointing to the item refuses the delete, and the audit entry
        # goes away with it (Inventory 12 §6.6)
        async with session.begin_nested():
            # Snapshot first: the entry outlives the rows (no foreign key on entity_id)
            await audit_item(session, ctx, item, AuditAction.DELETE, changes)
            await repository.delete_item(session, item)
    except IntegrityError as exc:
        if _is_foreign_key_violation(exc):
            raise errors.item_in_use() from None
        raise
    await session.commit()
    _log("inventory_item_deleted", ctx, item_id)
