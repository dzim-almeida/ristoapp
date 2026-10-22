"""Use cases of the packages of an item (Inventory 04 §6.6). Every write locks the item
first (decision 20) and answers the whole item, except the deletion."""

import logging
import uuid
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import PACKAGES_PER_ITEM_MAX
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    PACKAGE_UNIQUE_NAME_CONSTRAINT,
    AuditAction,
    InventoryItem,
    InventoryItemPackage,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import BaseUnit, ItemOut, UnitQuantity
from src.modules.inventory.schemas.packages import (
    CreatePackageRequest,
    UpdatePackageRequest,
    UpdatePackageStatusRequest,
)
from src.modules.inventory.services import audit
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.services.items import (
    audit_package,
    get_item_out,
    lock_item,
    package_snapshot,
    refuse_semi_prepared,
)
from src.modules.inventory.units import factor_to_base, is_compatible, to_base

logger = logging.getLogger(__name__)

PACKAGE_FK_CONSTRAINT = "fk_stock_movements_package_id_inventory_item_packages"


def _log(event: str, ctx: SecurityContext, item_id: uuid.UUID, package_id: uuid.UUID) -> None:
    logger.info(
        event,
        extra={
            "company_id": str(ctx.company_id),
            "item_id": str(item_id),
            "package_id": str(package_id),
            "actor_id": str(ctx.user_id),
        },
    )


def _base_factor(item: InventoryItem, factor: UnitQuantity) -> Decimal:
    """Factor in the item base unit; only units of the same quantity (plan §4)."""
    if not is_compatible(factor.unit, BaseUnit(item.base_unit)):
        raise errors.unit_not_allowed("factor.unit")
    return to_base(factor.quantity, factor_to_base(factor.unit))


async def _check_name(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, name: str, package_id: uuid.UUID | None = None
) -> None:
    """Unique within the item, inactive packages included."""
    same = await repository.find_package_by_normalized_name(
        session, company_id=ctx.company_id, item_id=item.id, normalized_name=normalize_name(name)
    )
    if same is not None and same.id != package_id:
        raise errors.package_already_exists()


async def _flush(session: AsyncSession) -> None:
    """A lost race on the unique name becomes the same 409 as the check made before."""
    try:
        async with session.begin_nested():
            await session.flush()
    except IntegrityError as exc:
        if constraint_name(exc) == PACKAGE_UNIQUE_NAME_CONSTRAINT:
            raise errors.package_already_exists() from None
        raise


async def _get_package(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, package_id: uuid.UUID
) -> InventoryItemPackage:
    package = await repository.get_package(
        session, company_id=ctx.company_id, item_id=item.id, package_id=package_id
    )
    if package is None:
        raise errors.package_not_found()
    return package


async def create_package(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: CreatePackageRequest
) -> ItemOut:
    """Packages are registration data: an inactive item may get them too. A semi-prepared item
    never has one (Inventory 12 §6.5), so the other package routes need no check."""
    item = await lock_item(session, ctx, item_id)
    refuse_semi_prepared(item)
    factor = _base_factor(item, payload.factor)
    await _check_name(session, ctx, item, payload.name)
    if await repository.count_packages(session, company_id=ctx.company_id, item_id=item.id) >= PACKAGES_PER_ITEM_MAX:
        raise errors.package_limit_reached()

    package = InventoryItemPackage(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        item_id=item.id,
        name=payload.name,
        normalized_name=normalize_name(payload.name),
        factor=factor,
        is_active=True,
    )
    session.add(package)
    await _flush(session)
    await audit_package(session, ctx, package, AuditAction.CREATE, audit.diff({}, package_snapshot(package)))
    await session.commit()
    _log("inventory_package_created", ctx, item.id, package.id)
    return await get_item_out(session, ctx, item.id)


async def update_package(
    session: AsyncSession,
    ctx: SecurityContext,
    item_id: uuid.UUID,
    package_id: uuid.UUID,
    payload: UpdatePackageRequest,
) -> ItemOut:
    """A new factor applies to future entries only: each ledger line keeps the factor of its
    time (plan §4)."""
    item = await lock_item(session, ctx, item_id)
    package = await _get_package(session, ctx, item, package_id)
    name = payload.name if payload.name is not None else package.name
    factor = _base_factor(item, payload.factor) if payload.factor is not None else package.factor
    before = package_snapshot(package)
    changes = audit.diff(before, before | {"name": name, "factor": str(factor)})
    if not changes:
        return await get_item_out(session, ctx, item.id)

    if "name" in changes:
        await _check_name(session, ctx, item, name, package.id)
    package.name = name
    package.normalized_name = normalize_name(name)
    package.factor = factor
    await _flush(session)
    await audit_package(session, ctx, package, AuditAction.UPDATE, changes)
    await session.commit()
    _log("inventory_package_updated", ctx, item.id, package.id)
    return await get_item_out(session, ctx, item.id)


async def set_package_status(
    session: AsyncSession,
    ctx: SecurityContext,
    item_id: uuid.UUID,
    package_id: uuid.UUID,
    payload: UpdatePackageStatusRequest,
) -> ItemOut:
    """An inactive package is not offered for new entries."""
    item = await lock_item(session, ctx, item_id)
    package = await _get_package(session, ctx, item, package_id)
    if package.is_active == payload.is_active:
        return await get_item_out(session, ctx, item.id)
    changes = audit.diff({"is_active": package.is_active}, {"is_active": payload.is_active})
    package.is_active = payload.is_active
    await session.flush()
    action = AuditAction.REACTIVATE if payload.is_active else AuditAction.DEACTIVATE
    await audit_package(session, ctx, package, action, changes)
    await session.commit()
    _log("inventory_package_status_changed", ctx, item.id, package.id)
    return await get_item_out(session, ctx, item.id)


async def delete_package(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, package_id: uuid.UUID
) -> None:
    """Only a package no ledger line uses; a used one is deactivated instead."""
    item = await lock_item(session, ctx, item_id)
    package = await _get_package(session, ctx, item, package_id)
    if await repository.packages_in_use(session, company_id=ctx.company_id, package_ids=[package.id]):
        raise errors.package_in_use()
    try:
        # Savepoint: the NO ACTION foreign key of the ledger also refuses a used package,
        # and the audit entry goes away with the failed delete
        async with session.begin_nested():
            await audit_package(session, ctx, package, AuditAction.DELETE, audit.diff(package_snapshot(package), {}))
            await repository.delete_package(session, package)
    except IntegrityError as exc:
        if constraint_name(exc) == PACKAGE_FK_CONSTRAINT:
            raise errors.package_in_use() from None
        raise
    await session.commit()
    _log("inventory_package_deleted", ctx, item.id, package_id)
