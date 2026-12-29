"""Use cases of the supplier x item link and its price (Inventory 53 §6.4). The company always comes
from the token. The write rules live in functions without `commit`, so that the pair routes and the
items block of the single save (Inventory 52 rev. 1) share one set of rules.

Every write locks in the same order: item -> supplier -> link (§6.2.5)."""

import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import SUPPLIERS_PER_ITEM_MAX
from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database import repository, supplier_repository
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.database.supplier_model import (
    SUPPLIER_ITEM_UNIQUE_CONSTRAINT,
    Supplier,
    SupplierItem,
    SupplierPriceHistory,
    SupplierPriceSource,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, NewItemSupplierRequest, Unit
from src.modules.inventory.schemas.suppliers import (
    ItemSupplierOut,
    LinkSupplierItemRequest,
    ListSupplierItemsQuery,
    SupplierItemChanges,
    SupplierItemOptionOut,
    SupplierItemOptionsQuery,
    SupplierItemOut,
    SupplierItemRefOut,
    SupplierPriceRequest,
    SupplierRefOut,
)
from src.modules.inventory.services import items as items_service
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.units import factor_to_base

logger = logging.getLogger(__name__)

PRICE_PLACES = Decimal("0.00000001")  # Numeric(20, 8): the price per base unit


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids only: never a name nor a price of a person
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


# --- price helpers -------------------------------------------------------------------------------


def to_base_price(price: Decimal, item: InventoryItem) -> Decimal:
    """R$ per display unit -> R$ per base unit, exact: the factor is 1 or 1000 and the input has 4 places."""
    return (price / factor_to_base(Unit(item.unit))).quantize(PRICE_PLACES)


def to_display_price(price: Decimal | None, item: InventoryItem) -> Decimal | None:
    return items_service.display_cost(price, Unit(item.unit))


def apply_price(
    session: AsyncSession,
    ctx: SecurityContext,
    link: SupplierItem,
    price: Decimal | None,
    *,
    source: SupplierPriceSource,
    movement_id: uuid.UUID | None = None,
    take_ownership: bool = False,
) -> bool:
    """The one place a price changes: sets the link and adds the history row. `price` is per BASE unit.
    Returns False when the price is the same, writing no history. take_ownership (the Entrada only,
    Inventory 54 Revision 1): the same price confirmed by a newer Entrada passes to it (`price_source`
    and `price_movement_id`), so the reversal of the older one leaves the price alone. Used by the manual
    edit, by the base unit change and by the Entrada. No commit."""
    if link.price == price:
        if take_ownership and price is not None and movement_id is not None and link.price_updated_at is not None:
            link.price_source, link.price_movement_id = source.value, movement_id
        return False
    # datetime.now, not now(): the rows of one transaction must keep their order (same-transaction ties)
    moment = datetime.now(UTC)
    link.price = price
    link.price_source = source.value
    link.price_movement_id = movement_id
    link.price_updated_at = moment
    supplier_repository.add_price_history(
        session,
        SupplierPriceHistory(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            supplier_id=link.supplier_id,
            item_id=link.item_id,
            price=price,
            source=source.value,
            movement_id=movement_id,
            actor_name=ctx.name,
            created_at=moment,
        ),
    )
    return True


# --- output --------------------------------------------------------------------------------------


def _item_ref(item: InventoryItem, category_name: str) -> SupplierItemRefOut:
    return SupplierItemRefOut(
        id=item.id,
        name=item.name,
        sku=item.sku,
        category_name=category_name,
        unit=Unit(item.unit),
        base_unit=BaseUnit(item.base_unit),
        is_active=item.is_active,
    )


def _item_out(row: supplier_repository.SupplierItemRow) -> SupplierItemOut:
    return SupplierItemOut(
        price=to_display_price(row.link.price, row.item),
        price_updated_at=row.link.price_updated_at,
        price_source=row.link.price_source,
        item=_item_ref(row.item, row.category_name),
        linked_at=row.link.created_at,
    )


async def _read_out(
    session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, item_id: uuid.UUID
) -> SupplierItemOut:
    row = await supplier_repository.get_supplier_item_row(
        session, company_id=ctx.company_id, supplier_id=supplier_id, item_id=item_id
    )
    if row is None:
        raise errors.supplier_item_not_found()
    return _item_out(row)


# --- rules without commit (shared by the pair routes and the single save) -------------------------


async def stage_link(
    session: AsyncSession,
    ctx: SecurityContext,
    supplier: Supplier,
    item: InventoryItem,
    price: Decimal | None,
    *,
    field: str | None = None,
    supplier_active: bool | None = None,
    supplier_field: str | None = None,
) -> SupplierItem:
    """The rules of linking (§6.2.1). The item and the supplier are already locked. `field` is the path of
    the row in the single save (None on the pair route: the errors then use their own field);
    `supplier_active` is the situation the supplier will have once the save ends."""
    item_field = field or "item_id"
    if item.kind != ItemKind.RAW:
        raise errors.semi_prepared_supplier_not_allowed(item_field)
    if not item.is_active:
        raise errors.item_inactive_at(field)
    if not (supplier.is_active if supplier_active is None else supplier_active):
        raise errors.supplier_inactive(supplier_field)
    existing = await supplier_repository.get_link(
        session, company_id=ctx.company_id, supplier_id=supplier.id, item_id=item.id
    )
    if existing is not None:
        raise errors.supplier_item_already_linked(item_field)
    # The lock on the item serializes this count (§6.2.5)
    if await supplier_repository.count_item_links(session, company_id=ctx.company_id, item_id=item.id) >= SUPPLIERS_PER_ITEM_MAX:
        raise errors.item_supplier_limit_reached(field)

    link = SupplierItem(company_id=ctx.company_id, created_by=ctx.user_id, supplier_id=supplier.id, item_id=item.id)
    try:
        # Savepoint: a lost race on the pair becomes the same 409 as the check above
        async with session.begin_nested():
            await supplier_repository.add_link(session, link)
    except IntegrityError as exc:
        if constraint_name(exc) == SUPPLIER_ITEM_UNIQUE_CONSTRAINT:
            raise errors.supplier_item_already_linked(item_field) from None
        raise
    if price is not None:
        apply_price(session, ctx, link, to_base_price(price, item), source=SupplierPriceSource.MANUAL)
    return link


async def lock_suppliers_of_new_item(
    session: AsyncSession, ctx: SecurityContext, suppliers: Sequence[NewItemSupplierRequest]
) -> dict[uuid.UUID, Supplier]:
    """Inventory 58: before the item is written, locks the suppliers of its registration (shared, by id: the order
    of the single save, Inventory 52 §6.2.7) and refuses the missing or inactive one at its row. The refusal comes
    before any write, so nothing of the item has to be undone."""
    locked: dict[uuid.UUID, Supplier] = {}
    found: dict[uuid.UUID, Supplier | None] = {}
    for supplier_id in sorted({row.supplier_id for row in suppliers}, key=str):
        found[supplier_id] = await supplier_repository.get_supplier(
            session, company_id=ctx.company_id, supplier_id=supplier_id, share=True
        )
    for index, row in enumerate(suppliers):
        field = f"suppliers.{index}.supplier_id"
        supplier = found[row.supplier_id]
        if supplier is None:
            raise errors.supplier_not_found(field)
        if not supplier.is_active:
            raise errors.supplier_inactive(field)
        locked[row.supplier_id] = supplier
    return locked


async def stage_links_of_new_item(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    suppliers: Sequence[NewItemSupplierRequest],
    locked: dict[uuid.UUID, Supplier],
) -> None:
    """Inventory 58: links the locked suppliers to the new item, in the order of the list. The item is new:
    nobody else holds it, so item -> supplier -> link (§6.2.5) holds. No commit."""
    for index, row in enumerate(suppliers):
        await stage_link(
            session, ctx, locked[row.supplier_id], item, row.price, supplier_field=f"suppliers.{index}.supplier_id"
        )


async def _locked_link(
    session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, item_id: uuid.UUID, field: str | None = None
) -> SupplierItem:
    link = await supplier_repository.get_link(
        session, company_id=ctx.company_id, supplier_id=supplier_id, item_id=item_id, lock=True
    )
    if link is None:
        raise errors.supplier_item_not_found(field)
    return link


async def stage_set_price(
    session: AsyncSession,
    ctx: SecurityContext,
    supplier: Supplier,
    item: InventoryItem,
    price: Decimal | None,
    *,
    field: str | None = None,
) -> bool:
    """§6.2.3: an inactive supplier or item still accepts the correction. False when the price is the same."""
    link = await _locked_link(session, ctx, supplier.id, item.id, field)
    base = to_base_price(price, item) if price is not None else None
    return apply_price(session, ctx, link, base, source=SupplierPriceSource.MANUAL)


async def stage_unlink(
    session: AsyncSession, ctx: SecurityContext, supplier: Supplier, item: InventoryItem, *, field: str | None = None
) -> None:
    """§6.2.4: the history of the pair stays."""
    link = await _locked_link(session, ctx, supplier.id, item.id, field)
    await supplier_repository.delete_link(session, link)


def converted_price(price: Decimal, conversion: UnitConversion) -> Decimal:
    return conversion.unit_cost(price) or PRICE_PLACES  # the bank refuses a price of zero


async def copy_links_to_new_item(
    session: AsyncSession,
    ctx: SecurityContext,
    old_item_id: uuid.UUID,
    new_item_id: uuid.UUID,
    conversion: UnitConversion,
) -> None:
    """Behind supplier_bridge.copy_item_links (Inventory 62 §6.4): inactive suppliers too, and a link without
    price stays without one. The new item was just written: nobody else holds it."""
    for old in await supplier_repository.links_of_item(session, company_id=ctx.company_id, item_id=old_item_id):
        link = SupplierItem(
            company_id=ctx.company_id, created_by=ctx.user_id, supplier_id=old.supplier_id, item_id=new_item_id
        )
        await supplier_repository.add_link(session, link)
        if old.price is not None:
            price = converted_price(old.price, conversion)
            apply_price(session, ctx, link, price, source=SupplierPriceSource.UNIT_CHANGE)
    await session.flush()


async def apply_item_changes(
    session: AsyncSession,
    ctx: SecurityContext,
    supplier: Supplier,
    items: dict[uuid.UUID, InventoryItem],
    changes: SupplierItemChanges,
    *,
    final_active: bool,
    inactivating: bool,
) -> bool:
    """The items block of the single save (Revision 1). The caller (services/suppliers.save_supplier) locked
    the items and the supplier and commits. Runs link, set_price and unlink with the same staged functions as
    the pair routes; errors carry the path of the row in field. Returns whether anything changed."""
    changed = False
    for index, row in enumerate(changes.link):
        await stage_link(
            session,
            ctx,
            supplier,
            items[row.item_id],
            row.price,
            field=f"items.link.{index}.item_id",
            supplier_active=final_active,
            supplier_field="is_active" if inactivating else None,
        )
        changed = True
    for index, row in enumerate(changes.set_price):
        wrote = await stage_set_price(
            session, ctx, supplier, items[row.item_id], row.price, field=f"items.set_price.{index}.item_id"
        )
        changed = changed or wrote
    for index, item_id in enumerate(changes.unlink):
        await stage_unlink(session, ctx, supplier, items[item_id], field=f"items.unlink.{index}.item_id")
        changed = True
    return changed


def item_fields(changes: SupplierItemChanges) -> dict[uuid.UUID, str]:
    """The path of the first row that uses each item, for the 404 of lock_items."""
    fields: dict[uuid.UUID, str] = {}
    for block, rows in (
        ("link", [row.item_id for row in changes.link]),
        ("set_price", [row.item_id for row in changes.set_price]),
        ("unlink", changes.unlink),
    ):
        for index, item_id in enumerate(rows):
            fields.setdefault(item_id, f"items.{block}.{index}.item_id")
    return fields


# --- use cases of the pair routes ----------------------------------------------------------------


async def _supplier_of_path(session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID) -> Supplier:
    """Read without lock: it only answers the 404 (the lock comes later, in the order of §6.2.5)."""
    supplier = await supplier_repository.get_supplier(session, company_id=ctx.company_id, supplier_id=supplier_id)
    if supplier is None:
        raise errors.supplier_not_found()
    return supplier


async def list_supplier_items(
    session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, query: ListSupplierItemsQuery
) -> tuple[list[SupplierItemOut], int]:
    await _supplier_of_path(session, ctx, supplier_id)
    rows, total = await supplier_repository.list_supplier_items(
        session, company_id=ctx.company_id, supplier_id=supplier_id, offset=query.offset, limit=query.page_size
    )
    return [_item_out(row) for row in rows], total


async def link_item(
    session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, payload: LinkSupplierItemRequest
) -> SupplierItemOut:
    await _supplier_of_path(session, ctx, supplier_id)
    items = await items_service.lock_items(session, ctx, [payload.item_id], {payload.item_id: "item_id"})
    # The situation is read after the item lock, shared: it blocks only a save that is changing it
    supplier = await supplier_repository.get_supplier(
        session, company_id=ctx.company_id, supplier_id=supplier_id, share=True
    )
    if supplier is None:
        raise errors.supplier_not_found()
    await stage_link(session, ctx, supplier, items[payload.item_id], payload.price)
    await session.commit()
    _log("inventory_supplier_item_linked", ctx, supplier_id=str(supplier_id), item_id=str(payload.item_id))
    return await _read_out(session, ctx, supplier_id, payload.item_id)


async def set_price(
    session: AsyncSession,
    ctx: SecurityContext,
    supplier_id: uuid.UUID,
    item_id: uuid.UUID,
    payload: SupplierPriceRequest,
) -> SupplierItemOut:
    await _supplier_of_path(session, ctx, supplier_id)
    item = await items_service.lock_item(session, ctx, item_id)
    supplier = await _supplier_of_path(session, ctx, supplier_id)
    await stage_set_price(session, ctx, supplier, item, payload.price)
    await session.commit()
    _log("inventory_supplier_price_set", ctx, supplier_id=str(supplier_id), item_id=str(item_id))
    return await _read_out(session, ctx, supplier_id, item_id)


async def unlink_item(session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, item_id: uuid.UUID) -> None:
    await _supplier_of_path(session, ctx, supplier_id)
    item = await items_service.lock_item(session, ctx, item_id)
    supplier = await _supplier_of_path(session, ctx, supplier_id)
    await stage_unlink(session, ctx, supplier, item)
    await session.commit()
    _log("inventory_supplier_item_unlinked", ctx, supplier_id=str(supplier_id), item_id=str(item_id))


async def list_item_suppliers(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID
) -> list[ItemSupplierOut]:
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id)
    if item is None:
        raise errors.item_not_found()
    if item.kind != ItemKind.RAW:
        return []
    rows = await supplier_repository.list_item_suppliers(session, company_id=ctx.company_id, item_id=item_id)
    return [
        ItemSupplierOut(
            price=to_display_price(row.link.price, item),
            price_updated_at=row.link.price_updated_at,
            price_source=row.link.price_source,
            supplier=SupplierRefOut(id=row.supplier.id, name=row.supplier.name, is_active=row.supplier.is_active),
            primary_vendor_name=row.primary_vendor_name,
            unit=Unit(item.unit),
            linked_at=row.link.created_at,
        )
        for row in rows
    ]


async def list_item_options(
    session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, query: SupplierItemOptionsQuery
) -> list[SupplierItemOptionOut]:
    await _supplier_of_path(session, ctx, supplier_id)
    rows = await supplier_repository.list_item_options(
        session,
        company_id=ctx.company_id,
        supplier_id=supplier_id,
        normalized_search=normalize_name(query.search),
        sku_search=query.search.casefold(),
    )
    return [
        SupplierItemOptionOut(
            item=_item_ref(row.item, row.category_name),
            is_linked=row.is_linked,
            at_supplier_limit=row.link_count >= SUPPLIERS_PER_ITEM_MAX,
        )
        for row in rows
    ]
