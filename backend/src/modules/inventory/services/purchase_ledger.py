"""Purchases for the purchasing module (Inventory 54 §6.5, purchasing decision 5): the Entrada of a
received order item and its reversal. Nothing here commits: the caller's receipt owns the transaction.

Business refusals rise as the AppErrors of the inventory (the same codes as POST /movements); a wrong use
of the contract raises InventoryContractError (a bug of the caller)."""

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal

from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import MOVEMENT_REASON_MAX_LENGTH, REVERSAL_REASON_MIN_LENGTH
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import MovementType, StockOrigin
from src.modules.inventory.schemas.movements import PurchaseRequest
from src.modules.inventory.services.contract import InventoryContractError, StockReference
from src.modules.inventory.services.items import lock_item
from src.modules.inventory.services.movements import movement_code, stage_movement, stage_reversal
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PostedPurchase:
    movement_id: uuid.UUID
    code: str  # "MV-..." of the Entrada
    item_id: uuid.UUID
    quantity: Decimal  # base unit
    total_value: Decimal  # 2 places
    unit_cost: Decimal  # per base unit, 8 places: the price the supplier got, if any
    supplier_id: uuid.UUID | None


@dataclass(frozen=True, slots=True)
class ReversedPurchase:
    reversal_id: uuid.UUID
    code: str  # "MV-..." of the reversal line
    movement_id: uuid.UUID  # the Entrada it reverses


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids only: never values in R$ (backend-architecture §6, "Logs")
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def post_purchase_entry(
    session: AsyncSession, ctx: SecurityContext, payload: PurchaseRequest, *, reference: StockReference
) -> PostedPurchase:
    """The Entrada of one received order item (purchasing decisions 5 and 15), with origin purchasing and
    the order code as reference, by the same rules as POST /movements: item locked, supplier active and
    linked, price updated in the same transaction. Business refusals raise the inventory AppErrors.
    reference.origin must be PURCHASING. No commit: the receipt of the caller owns the transaction."""
    if reference.origin != StockOrigin.PURCHASING:
        raise InventoryContractError("post_purchase_entry takes a reference with origin purchasing.")
    movement = await stage_movement(session, ctx, payload, reference=reference)
    _log(
        "inventory_purchase_entry_posted",
        ctx,
        item_id=str(movement.item_id),
        movement_id=str(movement.id),
        reference_id=str(reference.id),
    )
    return PostedPurchase(
        movement_id=movement.id,
        code=movement_code(movement.id),
        item_id=movement.item_id,
        quantity=movement.quantity,
        total_value=movement.total_value,
        unit_cost=movement.unit_cost,
        supplier_id=movement.supplier_id,
    )


async def reverse_purchase_entry(
    session: AsyncSession, ctx: SecurityContext, movement_id: uuid.UUID, *, reference: StockReference, reason: str
) -> ReversedPurchase:
    """Reverses one Entrada written by post_purchase_entry for this reference (purchasing decision 17).
    The caller checked the role (admin) and the password (auth.public.verify_user_password): the inventory
    does not. Refusals: MOVEMENT_NOT_FOUND, MOVEMENT_ALREADY_REVERSED, ITEM_INACTIVE, INSUFFICIENT_STOCK.
    A line of another origin, of another reference or not an Entrada: InventoryContractError. No commit."""
    original = await repository.get_movement(session, company_id=ctx.company_id, movement_id=movement_id)
    if original is None:
        raise errors.movement_not_found()
    if (
        original.origin != StockOrigin.PURCHASING
        or reference.origin != StockOrigin.PURCHASING
        or original.reference_id != reference.id
        or original.movement_type != MovementType.PURCHASE
    ):
        raise InventoryContractError("The line is not an Entrada of this purchasing reference.")
    reason = reason.strip()
    if not REVERSAL_REASON_MIN_LENGTH <= len(reason) <= MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError("The reason of a reversal has an invalid length.")

    item = await lock_item(session, ctx, original.item_id)
    if await repository.is_reversed(session, company_id=ctx.company_id, movement_id=original.id):
        raise errors.movement_already_reversed()
    if not item.is_active:
        raise errors.item_inactive()
    reversal = await stage_reversal(session, ctx, item, original, reason=reason)
    _log(
        "inventory_purchase_entry_reversed",
        ctx,
        item_id=str(item.id),
        movement_id=str(original.id),
        reversal_id=str(reversal.id),
        reference_id=str(reference.id),
    )
    return ReversedPurchase(reversal_id=reversal.id, code=movement_code(reversal.id), movement_id=original.id)
