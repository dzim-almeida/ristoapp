"""Stock reservations of another module's documents (Inventory 14 Â§6.4; production decision 4).
Exposed by public.py. Nothing here commits: the caller's use case owns the transaction. Errors
are the contract's own exceptions, never the API's."""

import logging
import uuid
from datetime import UTC, datetime
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import REFERENCE_CODE_MAX_LENGTH
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    ReservationStatus,
    StockOrigin,
    StockReservation,
)
from src.modules.inventory.schemas.items import BaseUnit
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.units import is_exact_in_base

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class StockReference:
    """An opaque reference to the caller's document: the inventory stores it, never reads it."""

    origin: StockOrigin
    id: uuid.UUID
    code: str  # shown to the user, up to 30 characters


@dataclass(frozen=True, slots=True)
class ReservationLine:
    item_id: uuid.UUID
    quantity: Decimal  # base unit, > 0, exact in the base (whole g and ml; up to 3 places in un)


@dataclass(frozen=True, slots=True)
class ReservationRequest:
    reference: StockReference
    lines: Sequence[ReservationLine]  # one line per item


@dataclass(frozen=True, slots=True)
class FreeStock:
    """Base unit. `free` may be below zero when a loss or an adjustment cut into a reservation."""

    item_id: uuid.UUID
    balance: Decimal
    reserved: Decimal
    free: Decimal  # balance − reserved − expired
    expired: Decimal = Decimal(0)  # semi-prepared stock in expired lots, never free (decision 70)


@dataclass(frozen=True, slots=True)
class StockShortage:
    item_id: uuid.UUID
    required: Decimal  # base unit, summed over the whole request
    available: Decimal  # base unit: free stock for a reservation (may be below zero), balance for a posting


class InsufficientFreeStockError(InventoryContractError):
    def __init__(self, shortages: list[StockShortage]) -> None:
        super().__init__("free stock is not enough for the reservation")
        self.shortages = shortages


def _check_requests(requests: Sequence[ReservationRequest]) -> None:
    if not requests:
        raise InventoryContractError("no reservation requested")
    reference_ids = [request.reference.id for request in requests]
    if len(set(reference_ids)) != len(reference_ids):
        raise InventoryContractError("a reference may appear only once")
    for request in requests:
        if request.reference.origin is not StockOrigin.PRODUCTION:
            raise InventoryContractError("only production orders reserve stock")
        if not 1 <= len(request.reference.code) <= REFERENCE_CODE_MAX_LENGTH:
            raise InventoryContractError(f"the reference code must have 1 to {REFERENCE_CODE_MAX_LENGTH} characters")
        if not request.lines:
            raise InventoryContractError("a reservation request needs at least one line")
        item_ids = [line.item_id for line in request.lines]
        if len(set(item_ids)) != len(item_ids):
            raise InventoryContractError("an item may appear only once per request")
        if any(line.quantity <= 0 for line in request.lines):
            raise InventoryContractError("a reserved quantity must be above zero")


async def _lock_items(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, InventoryItem]:
    """One at a time in id order: two concurrent requests never lock in reverse order (D7)."""
    items = {}
    for item_id in sorted(item_ids):
        item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
        if item is None:
            raise InventoryContractError("unknown item")
        items[item_id] = item
    return items


async def get_free_stock(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, FreeStock]:
    """Balance, reserved and free stock of the company's items, in two queries. Unknown ids and
    other companies' are left out. No lock: whoever reserves checks again with the items locked."""
    if not item_ids:
        return {}
    items = await repository.get_items_by_ids(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    known = [item.id for item in items]
    snapshots = await repository.get_stock_snapshots(session, company_id=ctx.company_id, item_ids=known)
    reserved = await repository.reserved_by_item(session, company_id=ctx.company_id, item_ids=known)
    # Raw items have no lots: their expired part is zero (Inventory 17 §6.9)
    lots = await repository.lot_figures_by_item(
        session, company_id=ctx.company_id, item_ids=known, now=datetime.now(UTC)
    )
    result = {}
    for item_id in known:
        balance = snapshots[item_id].balance
        held = reserved.get(item_id, Decimal(0))
        expired = lots[item_id].expired if item_id in lots else Decimal(0)
        result[item_id] = FreeStock(
            item_id=item_id, balance=balance, reserved=held, free=balance - held - expired, expired=expired
        )
    return result


async def reserve_stock(session: AsyncSession, ctx: SecurityContext, requests: Sequence[ReservationRequest]) -> None:
    """All or nothing: the lines of every request compete for the same free stock (production
    decision 2). Inactive items are accepted (D5): the caller decides."""
    _check_requests(requests)
    if await repository.reference_has_reservations(
        session, company_id=ctx.company_id, reference_ids=[request.reference.id for request in requests]
    ):
        raise InventoryContractError("the reference already has reservations")

    required: dict[uuid.UUID, Decimal] = {}
    for request in requests:
        for line in request.lines:
            required[line.item_id] = required.get(line.item_id, Decimal(0)) + line.quantity
    items = await _lock_items(session, ctx, required)
    for request in requests:
        for line in request.lines:
            if not is_exact_in_base(line.quantity, BaseUnit(items[line.item_id].base_unit)):
                raise InventoryContractError("a reserved quantity must be exact in the base unit")

    # The items are locked: balance and reservations read now hold until the commit
    free = await get_free_stock(session, ctx, list(required))
    shortages = [
        StockShortage(item_id=item_id, required=quantity, available=free[item_id].free)
        for item_id, quantity in sorted(required.items())
        if quantity > free[item_id].free
    ]
    if shortages:
        raise InsufficientFreeStockError(shortages)

    await repository.add_reservations(
        session,
        [
            StockReservation(
                company_id=ctx.company_id,
                created_by=ctx.user_id,
                item_id=line.item_id,
                quantity=line.quantity,
                status=ReservationStatus.ACTIVE,
                origin=request.reference.origin,
                reference_id=request.reference.id,
                reference_code=request.reference.code,
            )
            for request in requests
            for line in request.lines
        ],
    )
    # No codes, names nor quantities in the log
    logger.info(
        "inventory_stock_reserved",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "requests": len(requests),
            "lines": sum(len(request.lines) for request in requests),
        },
    )


async def release_reservations(session: AsyncSession, ctx: SecurityContext, reference_id: uuid.UUID) -> int:
    """Releases the active reservations of a document; 0 when there is none (calling twice is fine)."""
    released = await repository.settle_reservations(
        session, company_id=ctx.company_id, reference_id=reference_id, status=ReservationStatus.RELEASED
    )
    logger.info(
        "inventory_reservations_released",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference_id),
            "released": released,
        },
    )
    return released
