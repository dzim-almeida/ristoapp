"""Use cases of suppliers and their vendors (Inventory 52 §6.4). The company always comes from the
token. The Editar screen saves through one call, all or nothing (Revision 1)."""

import logging
import uuid
from dataclasses import dataclass

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.database import supplier_repository as repository
from src.modules.inventory.database.supplier_model import (
    SUPPLIER_UNIQUE_NAME_CONSTRAINT,
    Supplier,
    SupplierVendor,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.suppliers import (
    CreateSupplierRequest,
    ListSuppliersQuery,
    SupplierListOut,
    SupplierOut,
    UpdateSupplierRequest,
    VendorOut,
    VendorRequest,
    VendorUpsertRequest,
)
from src.modules.inventory.services import items as items_service
from src.modules.inventory.services import supplier_items
from src.modules.inventory.services.categories import constraint_name

logger = logging.getLogger(__name__)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids and counts only: never a name nor a phone (backend-architecture §6, "Logs")
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _vendor_out(vendor: SupplierVendor) -> VendorOut:
    return VendorOut(id=vendor.id, name=vendor.name, phone=vendor.phone, is_primary=vendor.is_primary)


def _to_out(supplier: Supplier, item_count: int) -> SupplierOut:
    vendors = sorted(supplier.vendors, key=lambda v: (not v.is_primary, v.normalized_name, str(v.id)))
    return SupplierOut(
        id=supplier.id,
        name=supplier.name,
        description=supplier.description,
        is_active=supplier.is_active,
        vendors=[_vendor_out(vendor) for vendor in vendors],
        item_count=item_count,
        created_at=supplier.created_at,
        updated_at=supplier.updated_at,
    )


async def _read_out(session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID) -> SupplierOut:
    supplier = await repository.get_supplier(session, company_id=ctx.company_id, supplier_id=supplier_id)
    if supplier is None:
        raise errors.supplier_not_found()
    counts = await repository.count_items_by_supplier(session, company_id=ctx.company_id, supplier_ids=[supplier.id])
    return _to_out(supplier, counts.get(supplier.id, 0))


async def _write_unique_name(session: AsyncSession, write) -> None:
    """Savepoint around a write that may hit the unique name: a lost race becomes the same 409
    as the check made before."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if constraint_name(exc) == SUPPLIER_UNIQUE_NAME_CONSTRAINT:
            raise errors.supplier_already_exists(inactive=False) from None
        raise


def _with_default_primary(rows: list) -> list[bool]:
    """is_primary of each row; with vendors and none marked, the first one is the primary."""
    flags = [row.is_primary for row in rows]
    if rows and not any(flags):
        flags[0] = True
    return flags


async def list_suppliers(
    session: AsyncSession, ctx: SecurityContext, query: ListSuppliersQuery
) -> tuple[list[SupplierListOut], int]:
    rows, total = await repository.list_suppliers(
        session,
        company_id=ctx.company_id,
        search=query.search,
        status=query.status,
        offset=query.offset,
        limit=query.page_size,
    )
    items = [
        SupplierListOut(
            id=row.supplier.id,
            name=row.supplier.name,
            is_active=row.supplier.is_active,
            primary_vendor=_vendor_out(row.primary_vendor) if row.primary_vendor else None,
            vendor_count=row.vendor_count,
            item_count=row.item_count,
            updated_at=row.supplier.updated_at,
        )
        for row in rows
    ]
    return items, total


async def get_supplier_out(session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID) -> SupplierOut:
    return await _read_out(session, ctx, supplier_id)


async def create_supplier(session: AsyncSession, ctx: SecurityContext, payload: CreateSupplierRequest) -> SupplierOut:
    normalized = normalize_name(payload.name)
    existing = await repository.find_supplier_by_name(session, company_id=ctx.company_id, normalized_name=normalized)
    if existing is not None:
        raise errors.supplier_already_exists(inactive=not existing.is_active)

    supplier = Supplier(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        name=payload.name,
        normalized_name=normalized,
        description=payload.description,
    )
    await _write_unique_name(session, lambda: repository.add_supplier(session, supplier))
    for vendor, is_primary in zip(payload.vendors, _with_default_primary(payload.vendors), strict=True):
        await repository.add_vendor(session, _new_vendor(ctx, supplier.id, vendor, is_primary))
    supplier_id = supplier.id
    await session.commit()
    _log("inventory_supplier_created", ctx, supplier_id=str(supplier_id), vendors=len(payload.vendors))
    return await _read_out(session, ctx, supplier_id)


def _new_vendor(ctx: SecurityContext, supplier_id: uuid.UUID, row: VendorRequest, is_primary: bool) -> SupplierVendor:
    return SupplierVendor(
        company_id=ctx.company_id,
        supplier_id=supplier_id,
        created_by=ctx.user_id,
        name=row.name,
        normalized_name=normalize_name(row.name),
        phone=row.phone,
        is_primary=is_primary,
    )


@dataclass
class VendorChanges:
    removed: list[SupplierVendor]
    updated: list[tuple[SupplierVendor, VendorUpsertRequest, bool]]
    created: list[tuple[VendorUpsertRequest, bool]]
    primary_changes: bool

    @property
    def any(self) -> bool:
        return bool(self.removed or self.updated or self.created)


def _plan_vendors(supplier: Supplier, rows: list[VendorUpsertRequest]) -> VendorChanges:
    """Pure: matches the rows with the current vendors and says what changes. 404 on an unknown id."""
    current = {vendor.id: vendor for vendor in supplier.vendors}
    for index, row in enumerate(rows):
        if row.id is not None and row.id not in current:
            raise errors.vendor_not_found(f"vendors.{index}.id")

    flags = _with_default_primary(rows)
    kept = {row.id for row in rows if row.id is not None}
    removed = [vendor for vendor in supplier.vendors if vendor.id not in kept]
    updated: list[tuple[SupplierVendor, VendorUpsertRequest, bool]] = []
    created: list[tuple[VendorUpsertRequest, bool]] = []
    for row, is_primary in zip(rows, flags, strict=True):
        if row.id is None:
            created.append((row, is_primary))
            continue
        vendor = current[row.id]
        same = (vendor.name, vendor.phone, vendor.is_primary) == (row.name, row.phone, is_primary)
        if not same:
            updated.append((vendor, row, is_primary))
    current_primary = next((v.id for v in supplier.vendors if v.is_primary), None)
    wanted_primary = next((row.id for row, flag in zip(rows, flags, strict=True) if flag), None)
    # A new vendor as primary has no id yet: that is always a change of the primary
    primary_changes = current_primary != wanted_primary
    return VendorChanges(removed, updated, created, primary_changes)


async def _apply_vendors(
    session: AsyncSession, ctx: SecurityContext, supplier: Supplier, changes: VendorChanges
) -> None:
    """Removes, clears the primary, flushes, then updates and creates: the partial unique index
    never sees two primaries (§6.2.5)."""
    for vendor in changes.removed:
        await repository.delete_vendor(session, vendor)
    if changes.primary_changes:
        await repository.clear_primary(session, company_id=ctx.company_id, supplier_id=supplier.id)
        await session.flush()
    for vendor, row, is_primary in changes.updated:
        vendor.name = row.name
        vendor.normalized_name = normalize_name(row.name)
        vendor.phone = row.phone
        vendor.is_primary = is_primary
    await session.flush()
    for row, is_primary in changes.created:
        await repository.add_vendor(session, _new_vendor(ctx, supplier.id, row, is_primary))


async def save_supplier(
    session: AsyncSession, ctx: SecurityContext, supplier_id: uuid.UUID, payload: UpdateSupplierRequest
) -> SupplierOut:
    """The single save of the edit form (Revision 1), in the order of §6.2.6. All or nothing."""
    # 1. the supplier of the path, without a lock (404)
    probe = await repository.get_supplier(session, company_id=ctx.company_id, supplier_id=supplier_id)
    if probe is None:
        raise errors.supplier_not_found()
    # 2. the items of the items block, locked first and ordered by id (Inventory 53 §6.2.5); 404 with the row path
    item_changes = payload.items if payload.items and (
        payload.items.link or payload.items.set_price or payload.items.unlink
    ) else None
    locked_items = {}
    if item_changes is not None:
        ids = [row.item_id for row in item_changes.link] + [row.item_id for row in item_changes.set_price]
        ids += item_changes.unlink
        locked_items = await items_service.lock_items(session, ctx, ids, supplier_items.item_fields(item_changes))

    # 3. the supplier locked, and the token (409)
    supplier = await repository.get_supplier(session, company_id=ctx.company_id, supplier_id=supplier_id, lock=True)
    if supplier is None:
        raise errors.supplier_not_found()
    if payload.expected_updated_at != supplier.updated_at:
        raise errors.supplier_changed()

    sent = payload.model_fields_set
    # 4. data and situation: checks first, nothing is written before every business rule passed
    normalized: str | None = None
    if "name" in sent and payload.name is not None and payload.name != supplier.name:
        normalized = normalize_name(payload.name)
        if normalized != supplier.normalized_name:
            other = await repository.find_supplier_by_name(
                session, company_id=ctx.company_id, normalized_name=normalized
            )
            if other is not None and other.id != supplier.id:
                raise errors.supplier_already_exists(inactive=not other.is_active)

    # 5. vendors: planned without touching anything
    plan = _plan_vendors(supplier, payload.vendors) if payload.vendors is not None else None

    was_active = supplier.is_active
    changed = False

    async def write() -> None:
        nonlocal changed
        if normalized is not None:
            supplier.name = payload.name
            supplier.normalized_name = normalized
            changed = True
        if "description" in sent and payload.description != supplier.description:
            supplier.description = payload.description
            changed = True
        if "is_active" in sent and payload.is_active is not None and payload.is_active != supplier.is_active:
            supplier.is_active = payload.is_active
            changed = True
        if plan is not None and plan.any:
            await _apply_vendors(session, ctx, supplier, plan)
            changed = True
        if item_changes is not None:
            # 6. the links, against the situation the supplier ends with (Inventory 53 §6.2.8)
            inactivating = "is_active" in sent and payload.is_active is False and was_active
            if await supplier_items.apply_item_changes(
                session, ctx, supplier, locked_items, item_changes,
                final_active=supplier.is_active, inactivating=inactivating,
            ):  # fmt: skip
                changed = True
        if changed:
            # Explicit: a vendor or a link does not touch this row, and the mixin would not notice.
            # clock_timestamp, not now(): two saves in one transaction (tests) must differ too.
            supplier.updated_at = func.clock_timestamp()
        await session.flush()

    await _write_unique_name(session, write)
    if not changed:
        # Nothing was written: the lock goes with the end of the request transaction
        return await _read_out(session, ctx, supplier_id)
    await session.commit()
    _log("inventory_supplier_saved", ctx, supplier_id=str(supplier_id))
    return await _read_out(session, ctx, supplier_id)
