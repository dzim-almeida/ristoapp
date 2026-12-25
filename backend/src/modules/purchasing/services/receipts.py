"""Deliveries, cancelled receipts, corrections and "Concluir compra" (Purchasing 04 §6).

Every action is one transaction: the purchase is locked FOR NO KEY UPDATE first, then the items of the
Entradas all at once and by id (§6.4), and what the inventory refuses undoes the whole action (savepoint).
Nothing here edits the ledger: the Entradas and their reversals go through the contract of the inventory."""

import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.auth.public import SecurityContext, verify_user_password
from src.modules.inventory.public import (
    PostedPurchase,
    PurchaseRequest,
    StockOrigin,
    StockReference,
    get_item_packages,
    hold_item_references,
    lock_stock_items,
    post_purchase_entry,
    reverse_purchase_entry,
)
from src.modules.purchasing import errors
from src.modules.purchasing.constants import format_code
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import (
    RECEIPT_ACTIVE_INDEX,
    Purchase,
    PurchaseDelivery,
    PurchaseItem,
    PurchaseItemStatus,
    PurchaseReceipt,
    PurchaseStatus,
    ReceiptStatus,
)
from src.modules.purchasing.schemas.purchases import PurchaseOut
from src.modules.purchasing.schemas.receipts import (
    CancelReceiptRequest,
    ClosePurchaseRequest,
    CorrectReceiptRequest,
    DeliveredItem,
    ReceiveDeliveryRequest,
)
from src.modules.purchasing.services import purchase_reads

logger = logging.getLogger(__name__)

_PENDING = PurchaseItemStatus.PENDING.value


def _log(event: str, ctx: SecurityContext, purchase: Purchase, **extra: object) -> None:
    # Ids and counts only: never values in R$, the reason or the password (§6.6)
    logger.info(
        event,
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "purchase_id": str(purchase.id), **extra},
    )


def _reference(purchase: Purchase) -> StockReference:
    return StockReference(origin=StockOrigin.PURCHASING, id=purchase.id, code=format_code(purchase.code_number))


async def _lock_purchase(session: AsyncSession, ctx: SecurityContext, purchase_id: uuid.UUID, *, allow_completed: bool = False) -> Purchase:
    purchase = await repository.get_purchase(session, company_id=ctx.company_id, purchase_id=purchase_id, lock=True)
    if purchase is None:
        raise errors.purchase_not_found()
    allowed = {PurchaseStatus.PLACED.value} | ({PurchaseStatus.COMPLETED.value} if allow_completed else set())
    if purchase.status not in allowed:
        raise errors.purchase_not_placed()
    return purchase


async def _check_password(session: AsyncSession, ctx: SecurityContext, purchase_id: uuid.UUID, password: str) -> None:
    """Before the locks: Argon2 is slow and must not hold the purchase (§6.4)."""
    if not await verify_user_password(session, user_id=ctx.user_id, company_id=ctx.company_id, password=password):
        logger.warning(
            "purchase_receipt_password_rejected",
            extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "purchase_id": str(purchase_id)},
        )
        raise errors.invalid_password()


# --- errors of the inventory, with the field of this route ---------------------------------------

_LINE_FIELDS = {"ITEM_INACTIVE": "purchase_item_id", "SUPPLIER_NOT_LINKED": "purchase_item_id"}
_BODY_FIELDS = {"SUPPLIER_INACTIVE": "supplier_id", "RECEIVED_AT_IN_FUTURE": "received_at"}
_ENTRY_FIELDS = {"quantity", "unit", "package_id"}


def _translate(error: AppError, index: int | None) -> AppError:
    """The inventory names the field of its own body (`quantity`, `unit`, `package_id`); here the field
    is the one of this route: `received.{i}.…` in a delivery, the same name in a correction (`index` None)."""
    code, field = error.code, error.field
    if code in _BODY_FIELDS:
        error.field = _BODY_FIELDS[code]
    elif code in _LINE_FIELDS and index is not None:
        error.field = f"received.{index}.{_LINE_FIELDS[code]}"
    elif field in _ENTRY_FIELDS and index is not None:
        error.field = f"received.{index}.{field}"
    return error


def _entry_request(
    item: DeliveredItem | CorrectReceiptRequest,
    *,
    item_id: uuid.UUID,
    supplier_id: uuid.UUID | None,
    received_at: datetime,
    notes: str | None,
) -> PurchaseRequest:
    """The Entrada of the inventory, built with the numbers as text: DecimalText refuses a Decimal as input
    (`_shared/2026-12-02`), and the values were validated by the same rules in this module's schema."""
    body: dict = {
        "movement_type": "purchase",
        "item_id": str(item_id),
        "quantity": format(item.quantity, "f"),
        "cost": {"total_value": format(item.total_value, "f")},
        "received_at": received_at,
        "notes": notes,
        "supplier_id": str(supplier_id) if supplier_id is not None else None,
    }
    if item.unit is not None:
        body["unit"] = item.unit.value
    else:
        body["package_id"] = str(item.package_id)
    return PurchaseRequest.model_validate(body)


async def _package_copies(session, ctx, item_ids) -> dict[uuid.UUID, tuple[str, Decimal]]:
    """id -> (name, factor) of the packages of the items: the receipt keeps what the package was then."""
    found = await get_item_packages(session, ctx, list(item_ids))
    return {package.id: (package.name, package.factor) for packages in found.values() for package in packages}


def _receipt_row(
    ctx: SecurityContext,
    purchase: Purchase,
    line: PurchaseItem,
    delivery_id: uuid.UUID,
    item: DeliveredItem | CorrectReceiptRequest,
    posted: PostedPurchase,
    received_at: datetime,
    packages: dict[uuid.UUID, tuple[str, Decimal]],
    replaces: uuid.UUID | None = None,
) -> PurchaseReceipt:
    name, factor = packages.get(item.package_id, (None, None)) if item.package_id is not None else (None, None)
    return PurchaseReceipt(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        purchase_id=purchase.id,
        purchase_item_id=line.id,
        delivery_id=delivery_id,
        movement_id=posted.movement_id,
        movement_code=posted.code,
        quantity=item.quantity,
        input_unit=item.unit.value if item.unit is not None else None,
        package_id=item.package_id,
        package_name=name,
        package_factor=factor,
        quantity_base=posted.quantity,
        total_value=posted.total_value,
        unit_cost=posted.unit_cost,
        supplier_id=posted.supplier_id,
        received_at=received_at,
        received_by_name=ctx.name,
        status=ReceiptStatus.ACTIVE.value,
        replaces_receipt_id=replaces,
    )


def _complete_if_done(purchase: Purchase, lines: Sequence[PurchaseItem], now: datetime) -> None:
    """E-02: a placed purchase with no pending line is completed."""
    if purchase.status == PurchaseStatus.PLACED.value and not any(line.status == _PENDING for line in lines):
        purchase.status, purchase.completed_at = PurchaseStatus.COMPLETED.value, now


def _is_active_receipt_collision(error: IntegrityError) -> bool:
    return getattr(getattr(error.orig, "diag", None), "constraint_name", None) == RECEIPT_ACTIVE_INDEX


# --- delivery --------------------------------------------------------------------------------------


async def receive_delivery(
    session: AsyncSession, ctx: SecurityContext, purchase_id: uuid.UUID, payload: ReceiveDeliveryRequest
) -> PurchaseOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    purchase = await _lock_purchase(session, ctx, purchase_id)
    lines = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
    pending = [line for line in lines if line.status == _PENDING and line.supplier_id == payload.supplier_id]
    by_id = {line.id: line for line in pending}
    received_ids = [each.purchase_item_id for each in payload.received]
    if set(received_ids) | set(payload.missed) != set(by_id):
        raise errors.delivery_items_mismatch()
    if not payload.received:
        raise errors.delivery_empty()

    now = datetime.now(UTC)
    received_at = payload.received_at or now
    supplier_name = pending[0].supplier_name  # the copy of the line (T-02): None for "Sem fornecedor"
    ordered = sorted(enumerate(payload.received), key=lambda pair: (by_id[pair[1].purchase_item_id].item_id, pair[0]))
    await lock_stock_items(session, ctx, [by_id[item.purchase_item_id].item_id for _, item in ordered])
    packages = await _package_copies(session, ctx, {by_id[item.purchase_item_id].item_id for _, item in ordered})
    try:
        async with session.begin_nested():  # a refusal of the inventory undoes the delivery and the Entradas
            delivery = await repository.add_delivery(
                session,
                PurchaseDelivery(
                    company_id=ctx.company_id,
                    created_by=ctx.user_id,
                    purchase_id=purchase.id,
                    supplier_id=payload.supplier_id,
                    supplier_name=supplier_name,
                    received_at=received_at,
                    received_by_name=ctx.name,
                ),
            )
            for index, item in ordered:
                line = by_id[item.purchase_item_id]
                entry_supplier = None if payload.without_supplier else line.supplier_id
                try:
                    posted = await post_purchase_entry(
                        session,
                        ctx,
                        _entry_request(item, item_id=line.item_id, supplier_id=entry_supplier, received_at=received_at, notes=payload.notes),
                        reference=_reference(purchase),
                    )
                except AppError as error:
                    raise _translate(error, index) from None
                await repository.add_receipt(session, _receipt_row(ctx, purchase, line, delivery.id, item, posted, received_at, packages))
                line.status, line.missed_delivery_id = PurchaseItemStatus.RECEIVED.value, None
            for item_id in payload.missed:
                by_id[item_id].missed_delivery_id = delivery.id  # still pending; an older "Não veio" is replaced
            await session.flush()
    except IntegrityError as error:
        if _is_active_receipt_collision(error):  # the safety net of the unique index (§6.4)
            raise errors.delivery_items_mismatch() from None
        raise
    _complete_if_done(purchase, lines, now)
    purchase.updated_at = now
    await session.commit()
    _log("purchase_delivery_created", ctx, purchase, delivery_id=str(delivery.id), received_count=len(payload.received), missed_count=len(payload.missed))
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)


# --- cancel receipt and correct ------------------------------------------------------------------


async def _received_line(
    session: AsyncSession, ctx: SecurityContext, purchase: Purchase, purchase_item_id: uuid.UUID
) -> tuple[PurchaseItem, PurchaseReceipt]:
    """The line locked, received, with its active receipt. Refusals in the order of §6.2."""
    line = await repository.get_purchase_item(
        session, company_id=ctx.company_id, purchase_id=purchase.id, purchase_item_id=purchase_item_id, lock=True
    )
    if line is None:
        raise errors.purchase_item_not_found()
    if line.status == PurchaseItemStatus.CANCELLED.value:
        raise errors.purchase_item_cancelled()
    receipt = await repository.get_active_receipt(session, company_id=ctx.company_id, purchase_item_id=line.id)
    if line.status != PurchaseItemStatus.RECEIVED.value or receipt is None:
        raise errors.item_not_received()
    return line, receipt


def _mark_reversed(receipt: PurchaseReceipt, ctx: SecurityContext, reason: str, reversal_id: uuid.UUID, reversal_code: str, now: datetime) -> None:
    receipt.status = ReceiptStatus.REVERSED.value
    receipt.reversed_at, receipt.reversed_by, receipt.reversed_by_name = now, ctx.user_id, ctx.name
    receipt.reversal_reason = reason
    receipt.reversal_movement_id, receipt.reversal_movement_code = reversal_id, reversal_code


async def cancel_receipt(
    session: AsyncSession, ctx: SecurityContext, purchase_id: uuid.UUID, purchase_item_id: uuid.UUID, payload: CancelReceiptRequest
) -> PurchaseOut:
    await _check_password(session, ctx, purchase_id, payload.password)
    await hold_item_references(session, ctx)  # after the password: Argon2 must not hold a change of unit
    purchase = await _lock_purchase(session, ctx, purchase_id, allow_completed=True)
    line, receipt = await _received_line(session, ctx, purchase, purchase_item_id)
    now = datetime.now(UTC)
    await lock_stock_items(session, ctx, [line.item_id])
    async with session.begin_nested():
        reversed_entry = await reverse_purchase_entry(
            session, ctx, receipt.movement_id, reference=_reference(purchase), reason=payload.reason
        )
        _mark_reversed(receipt, ctx, payload.reason, reversed_entry.reversal_id, reversed_entry.code, now)
        line.status = PurchaseItemStatus.CANCELLED.value
        line.cancelled_at, line.cancelled_by, line.cancelled_by_name, line.cancel_reason = now, ctx.user_id, ctx.name, payload.reason
        await session.flush()
    lines = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
    _complete_if_done(purchase, lines, now)
    purchase.updated_at = now
    await session.commit()  # the transparent rehash of the password goes in this commit too
    _log("purchase_receipt_cancelled", ctx, purchase, purchase_item_id=str(line.id), receipt_id=str(receipt.id), movement_id=str(receipt.movement_id))
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)


async def correct_receipt(
    session: AsyncSession, ctx: SecurityContext, purchase_id: uuid.UUID, purchase_item_id: uuid.UUID, payload: CorrectReceiptRequest
) -> PurchaseOut:
    """Decision 17: the Entrada of the correction first, then the reversal of the old one (§6.3): the
    reversal asks for balance, and a correction often comes after the count took part of what came in."""
    await _check_password(session, ctx, purchase_id, payload.password)
    await hold_item_references(session, ctx)
    purchase = await _lock_purchase(session, ctx, purchase_id, allow_completed=True)
    line, old = await _received_line(session, ctx, purchase, purchase_item_id)
    now = datetime.now(UTC)
    received_at = payload.received_at or old.received_at
    entry_supplier = None if payload.without_supplier else line.supplier_id
    await lock_stock_items(session, ctx, [line.item_id])
    packages = await _package_copies(session, ctx, {line.item_id})
    async with session.begin_nested():
        posted = await post_purchase_entry(
            session,
            ctx,
            _entry_request(payload, item_id=line.item_id, supplier_id=entry_supplier, received_at=received_at, notes=payload.notes),
            reference=_reference(purchase),
        )
        reversed_entry = await reverse_purchase_entry(
            session, ctx, old.movement_id, reference=_reference(purchase), reason=payload.reason
        )
        _mark_reversed(old, ctx, payload.reason, reversed_entry.reversal_id, reversed_entry.code, now)
        await session.flush()  # the old receipt leaves "active" before the new one enters (partial unique index)
        await repository.add_receipt(
            session, _receipt_row(ctx, purchase, line, old.delivery_id, payload, posted, received_at, packages, replaces=old.id)
        )
    purchase.updated_at = now
    await session.commit()
    _log("purchase_receipt_corrected", ctx, purchase, purchase_item_id=str(line.id), receipt_id=str(old.id), movement_id=str(posted.movement_id))
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)


# --- close -----------------------------------------------------------------------------------------


async def close_purchase(
    session: AsyncSession, ctx: SecurityContext, purchase_id: uuid.UUID, payload: ClosePurchaseRequest
) -> PurchaseOut:
    """"Concluir compra": every pending line, of every Pedido, is cancelled with the reason; what was
    received stays. No Entrada, no reversal, no password (§6.3a)."""
    await hold_item_references(session, ctx)
    purchase = await _lock_purchase(session, ctx, purchase_id)
    lines = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
    now = datetime.now(UTC)
    cancelled = 0
    for line in lines:
        if line.status == _PENDING:
            line.status, line.missed_delivery_id = PurchaseItemStatus.CANCELLED.value, None
            line.cancelled_at, line.cancelled_by, line.cancelled_by_name, line.cancel_reason = now, ctx.user_id, ctx.name, payload.reason
            cancelled += 1
    purchase.status, purchase.completed_at, purchase.updated_at = PurchaseStatus.COMPLETED.value, now, now
    await session.commit()
    _log("purchase_closed", ctx, purchase, cancelled_items=cancelled)
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)
