"""Use cases of the inventory items (Inventory 02 §6.7). The company always comes from the
token; stock and value always come from the ledger."""

import logging
import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import (
    BASE_PLACES,
    DISPLAY_COST_PLACES,
    SIMILAR_ITEMS_LIMIT,
    SIMILAR_MIN_NORMALIZED_LENGTH,
    SIMILARITY_MIN,
    WORD_SIMILARITY_MIN,
)
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    ITEM_CATEGORY_FK_CONSTRAINT,
    ITEM_UNIQUE_NAME_CONSTRAINT,
    ITEM_UNIQUE_SKU_CONSTRAINT,
    AuditAction,
    AuditEntityType,
    InventoryItem,
    InventoryItemPackage,
    MovementType,
    StockMovement,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import (
    BaseUnit,
    CategoryRefOut,
    CreateItemRequest,
    ItemListOut,
    ItemOut,
    ItemsSummaryOut,
    ListItemsQuery,
    PackageOut,
    SimilarItemOut,
    SimilarItemsQuery,
    Unit,
    ValuationMethod,
)
from src.modules.inventory.services import audit
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.units import base_unit_of, factor_to_base, is_compatible, to_base, to_display
from src.modules.inventory.valuation import (
    BELOW_MINIMUM_LEVELS,
    current_cost,
    entry_total,
    moving_average_after,
    round_half_up,
    stock_level,
    stock_value,
    unit_cost,
)

logger = logging.getLogger(__name__)


def can_view_costs(ctx: SecurityContext) -> bool:
    """Values in R$ are hidden from cooks (decision 16)."""
    return ctx.role != CompanyRole.COOK


def normalize_sku(sku: str | None) -> str | None:
    return sku.casefold() if sku else None


def _text(value: object) -> object:
    """Audit values must be JSON: decimals and UUIDs become strings."""
    return str(value) if isinstance(value, (Decimal, uuid.UUID)) else value


def item_snapshot(item: InventoryItem) -> dict[str, object]:
    fields = (
        "name", "sku", "category_id", "description", "base_unit", "unit",
        "valuation_method", "min_stock", "max_stock", "is_active",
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


def _check_units(payload: CreateItemRequest, base: BaseUnit) -> None:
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
    return exc


async def create_item(session: AsyncSession, ctx: SecurityContext, payload: CreateItemRequest) -> ItemOut:
    """Item, packages and initial balance in one transaction (§6.7.1)."""
    base = base_unit_of(payload.unit)
    _check_units(payload, base)
    has_stock = payload.initial_stock.quantity > 0
    if has_stock and payload.initial_cost is None:
        raise errors.initial_cost_required()
    await check_item_category(session, ctx, payload.category_id)
    normalized_name = normalize_name(payload.name)
    normalized_sku = normalize_sku(payload.sku)
    await check_item_uniqueness(session, ctx, normalized_name=normalized_name, normalized_sku=normalized_sku)

    display_factor = factor_to_base(payload.unit)
    item = InventoryItem(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        category_id=payload.category_id,
        name=payload.name,
        normalized_name=normalized_name,
        sku=payload.sku,
        normalized_sku=normalized_sku,
        description=payload.description,
        base_unit=base,
        unit=payload.unit,
        valuation_method=payload.valuation_method,
        min_stock=to_base(payload.min_stock, display_factor),
        max_stock=to_base(payload.max_stock, display_factor),
        is_active=True,
    )
    try:
        async with session.begin_nested():
            await repository.add_item(session, item)
    except IntegrityError as exc:
        raise item_integrity_error(exc) from None

    packages: list[InventoryItemPackage] = []
    for request in payload.packages:
        package = InventoryItemPackage(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=item.id,
            name=request.name,
            normalized_name=normalize_name(request.name),
            factor=to_base(request.factor.quantity, factor_to_base(request.factor.unit)),
            is_active=True,
        )
        packages.append(await repository.add_package(session, package))

    if has_stock:
        assert payload.initial_cost is not None  # checked above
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

    await audit_item(session, ctx, item, AuditAction.CREATE, audit.diff({}, item_snapshot(item)))
    for package in packages:
        await audit_package(session, ctx, package, AuditAction.CREATE, audit.diff({}, package_snapshot(package)))
    await session.commit()
    logger.info(
        "inventory_item_created",
        extra={
            "company_id": str(ctx.company_id),
            "item_id": str(item.id),
            "actor_id": str(ctx.user_id),
            "packages": len(packages),
            "has_initial_balance": has_stock,
        },
    )
    return await get_item_out(session, ctx, item.id)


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
    """The first ledger line of an item, with its cost (plan §6)."""
    quantity = to_base(input_quantity, applied_factor)
    cost = unit_cost(total_value, quantity)
    return await repository.add_movement(
        session,
        StockMovement(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=item.id,
            movement_type=MovementType.INITIAL_BALANCE,
            input_quantity=input_quantity,
            input_unit=input_unit,
            package_id=package.id if package else None,
            applied_factor=applied_factor,
            quantity=quantity,
            total_value=total_value,
            unit_cost=cost,
            average_cost_after=moving_average_after(Decimal(0), None, quantity, total_value),
        ),
    )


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
) -> ItemOut:
    unit = Unit(item.unit)
    cost = current_cost(ValuationMethod(item.valuation_method), snapshot)
    return ItemOut(
        id=item.id,
        name=item.name,
        sku=item.sku,
        description=item.description,
        category=CategoryRefOut(id=item.category.id, name=item.category.name, is_active=item.category.is_active),
        unit=unit,
        base_unit=BaseUnit(item.base_unit),
        valuation_method=ValuationMethod(item.valuation_method),
        min_stock=to_display(item.min_stock, unit),
        max_stock=to_display(item.max_stock, unit),
        stock=to_display(snapshot.balance, unit),
        stock_level=stock_level(snapshot.balance, item.min_stock, item.max_stock),
        current_cost=display_cost(cost, unit) if show_costs else None,
        stock_value=stock_value(snapshot.balance, cost) if show_costs else None,
        is_active=item.is_active,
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
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


async def get_item_out(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> ItemOut:
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id)
    if item is None:
        raise errors.item_not_found()
    snapshots = await repository.get_stock_snapshots(session, company_id=ctx.company_id, item_ids=[item.id])
    in_use = await repository.packages_in_use(
        session, company_id=ctx.company_id, package_ids=[package.id for package in item.packages]
    )
    return build_item_out(item, snapshots[item.id], in_use, show_costs=can_view_costs(ctx))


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
    cost = current_cost(ValuationMethod(item.valuation_method), snapshot)
    return ItemListOut(
        id=item.id,
        name=item.name,
        sku=item.sku,
        category=CategoryRefOut(id=row.category.id, name=row.category.name, is_active=row.category.is_active),
        unit=unit,
        valuation_method=ValuationMethod(item.valuation_method),
        stock=to_display(row.balance, unit),
        min_stock=to_display(item.min_stock, unit),
        stock_level=stock_level(row.balance, item.min_stock, item.max_stock),
        current_cost=display_cost(cost, unit) if show_costs else None,
        stock_value=stock_value(row.balance, cost) if show_costs else None,
        is_active=item.is_active,
    )


async def list_items(
    session: AsyncSession, ctx: SecurityContext, query: ListItemsQuery
) -> tuple[list[ItemListOut], int]:
    rows, total = await repository.list_items(session, company_id=ctx.company_id, query=query)
    # One query for the costs of the whole page, never one per row
    snapshots = await repository.get_stock_snapshots(
        session, company_id=ctx.company_id, item_ids=[row.item.id for row in rows]
    )
    show_costs = can_view_costs(ctx)
    return [_to_list_out(row, snapshots[row.item.id], show_costs) for row in rows], total


async def get_summary(session: AsyncSession, ctx: SecurityContext) -> ItemsSummaryOut:
    """Numbers of the whole company; the list filters never apply. The value counts every
    item with stock, inactive ones included (inactivating keeps the goods in stock); the
    counts consider active items only (Inventory 03 D4)."""
    states = await repository.list_item_states(session, company_id=ctx.company_id)
    snapshots = await repository.get_stock_snapshots(
        session, company_id=ctx.company_id, item_ids=[state.id for state in states]
    )
    active = [state for state in states if state.is_active]
    below_minimum = sum(
        1
        for state in active
        if stock_level(snapshots[state.id].balance, state.min_stock, state.max_stock) in BELOW_MINIMUM_LEVELS
    )
    total_value: Decimal | None = None
    if can_view_costs(ctx):
        total_value = sum(
            (
                stock_value(
                    snapshots[state.id].balance,
                    current_cost(ValuationMethod(state.valuation_method), snapshots[state.id]),
                )
                for state in states
            ),
            Decimal("0.00"),
        )
    return ItemsSummaryOut(
        total_stock_value=total_value,
        active_items=len(active),
        below_minimum=below_minimum,
        active_categories=await repository.count_active_categories(session, company_id=ctx.company_id),
    )
