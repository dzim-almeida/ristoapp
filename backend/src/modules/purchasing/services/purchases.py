"""Create, edit, confirm, discard and cancel a purchase (Purchasing 02 §6.4 to §6.6a).

The writes lock the purchase FOR NO KEY UPDATE (D12) and own their transaction: they commit. The draft
has no deadline (Q3′ A): it stays until "Feito" or until it is discarded."""

import logging
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import Unit, hold_item_references, normalize_name
from src.modules.purchasing import errors
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import Purchase, PurchaseItem, PurchaseStatus
from src.modules.purchasing.schemas.purchases import (
    CancelPurchaseRequest,
    ConfirmPurchaseRequest,
    CreatePurchaseRequest,
    PurchaseItemRequest,
    PurchaseOut,
    UpdatePurchaseRequest,
)
from src.modules.purchasing.services import purchase_reads
from src.modules.purchasing.services.purchase_lines import BuiltLine, build_lines, line_key

logger = logging.getLogger(__name__)

_ZERO = Decimal(0)
_MONEY = Decimal("0.01")


def _log(event: str, ctx: SecurityContext, purchase: Purchase, lines: int | None = None) -> None:
    # Ids and counts only: never values in R$, the name or the reason (§6.9)
    logger.info(
        event,
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "purchase_id": str(purchase.id),
            "purchase_number": purchase.code_number,
            **({"lines": lines} if lines is not None else {}),
        },
    )


def _rows(purchase: Purchase, built: list[BuiltLine]) -> list[PurchaseItem]:
    return [
        line.to_row(company_id=purchase.company_id, purchase_id=purchase.id, position=position)
        for position, line in enumerate(built)
    ]


async def _lock_draft(session: AsyncSession, ctx: SecurityContext, purchase_id, expected_updated_at: datetime) -> Purchase:
    """The purchase locked, still a draft and still as the caller saw it (D2). Refusals: not found,
    PURCHASE_NOT_DRAFT, PURCHASE_CHANGED, in this order."""
    purchase = await repository.get_purchase(session, company_id=ctx.company_id, purchase_id=purchase_id, lock=True)
    if purchase is None:
        raise errors.purchase_not_found()
    if purchase.status != PurchaseStatus.DRAFT.value:
        raise errors.purchase_not_draft()
    if purchase.updated_at != expected_updated_at:  # instants, not strings (`_shared/2026-12-16`)
        raise errors.purchase_changed()
    return purchase


async def create_purchase(session: AsyncSession, ctx: SecurityContext, payload: CreatePurchaseRequest) -> PurchaseOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    source_list = None
    if payload.source_list_id is not None:  # first, in the order of the deletion of the list (Purchasing 11 §6.1)
        source_list = await repository.get_purchase_list_for_share(
            session, company_id=ctx.company_id, list_id=payload.source_list_id
        )
        if source_list is None:
            raise errors.purchase_list_not_found(field="source_list_id")
    built = await build_lines(session, ctx, payload.items)  # an error here leaves the counter untouched
    now = datetime.now(UTC)
    purchase = Purchase(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        created_by_name=ctx.name,
        code_number=await repository.next_code_number(session, company_id=ctx.company_id),
        name=payload.name,
        normalized_name=normalize_name(payload.name),
        description=payload.description,
        status=PurchaseStatus.DRAFT.value,
        source_list_id=source_list.id if source_list is not None else None,
        source_list_name=source_list.name if source_list is not None else None,
        created_at=now,
        updated_at=now,
    )
    await repository.add_purchase(session, purchase)
    await repository.add_purchase_items(session, _rows(purchase, built))
    await session.commit()
    _log("purchase_created", ctx, purchase, len(built))
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)


async def update_purchase(
    session: AsyncSession, ctx: SecurityContext, purchase_id, payload: UpdatePurchaseRequest
) -> PurchaseOut:
    await hold_item_references(session, ctx)
    purchase = await _lock_draft(session, ctx, purchase_id, payload.expected_updated_at)
    changed = False
    if payload.name is not None and payload.name != purchase.name:
        purchase.name, purchase.normalized_name, changed = payload.name, normalize_name(payload.name), True
    if "description" in payload.model_fields_set and payload.description != purchase.description:
        purchase.description, changed = payload.description, True
    lines = len(await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id))
    if payload.items is not None:
        built = await build_lines(session, ctx, payload.items)
        current = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
        if [line_key(line) for line in current] != [line_key(line) for line in built]:
            await repository.replace_purchase_items(
                session, company_id=ctx.company_id, purchase_id=purchase.id, items=_rows(purchase, built)
            )
            changed = True
        lines = len(built)
    if changed:
        # The lines are not columns of the purchase: the token moves explicitly, even when only they changed
        purchase.updated_at = datetime.now(UTC)
        await session.commit()
        _log("purchase_updated", ctx, purchase, lines)
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)


def _as_requests(lines: list[PurchaseItem]) -> list[PurchaseItemRequest]:
    # model_construct: the quantity is already a Decimal, which DecimalText refuses as input
    # (`_shared/2026-12-02-decimal-text-rejects-validated-decimal.md`); the stored values were validated
    return [
        PurchaseItemRequest.model_construct(
            item_id=line.item_id,
            quantity=line.quantity,
            unit=Unit(line.input_unit) if line.input_unit is not None else None,
            package_id=line.package_id,
            supplier_id=line.supplier_id,
        )
        for line in lines
    ]


async def confirm_purchase(
    session: AsyncSession, ctx: SecurityContext, purchase_id, payload: ConfirmPurchaseRequest
) -> PurchaseOut:
    """"Feito": the lines are copied again from the stock of now (the item may have been inactivated, the
    supplier unlinked, the price changed) and frozen with the total (T-02, decision 10)."""
    await hold_item_references(session, ctx)
    purchase = await _lock_draft(session, ctx, purchase_id, payload.expected_updated_at)
    current = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
    if not current:
        raise errors.purchase_empty()
    built = await build_lines(session, ctx, _as_requests(current))
    await repository.replace_purchase_items(
        session, company_id=ctx.company_id, purchase_id=purchase.id, items=_rows(purchase, built)
    )
    now = datetime.now(UTC)
    purchase.estimated_total = sum((line.estimated_total for line in built if line.estimated_total is not None), _ZERO).quantize(
        _MONEY, rounding=ROUND_HALF_UP
    )
    purchase.status = PurchaseStatus.PLACED.value
    purchase.placed_at, purchase.placed_by, purchase.placed_by_name = now, ctx.user_id, ctx.name
    purchase.updated_at = now
    await session.commit()
    _log("purchase_placed", ctx, purchase, len(built))
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)


async def discard_purchase(session: AsyncSession, ctx: SecurityContext, purchase_id) -> None:
    """The draft is erased with its lines; its number is not given back. No token and no password:
    discarding is the will of whoever discards, and a draft has no Entrada nor history (D10)."""
    purchase = await repository.get_purchase(session, company_id=ctx.company_id, purchase_id=purchase_id, lock=True)
    if purchase is None:
        raise errors.purchase_not_found()
    if purchase.status != PurchaseStatus.DRAFT.value:
        raise errors.purchase_not_draft()
    await repository.delete_purchase(session, company_id=ctx.company_id, purchase_id=purchase.id)
    await session.commit()
    _log("purchase_discarded", ctx, purchase)


async def cancel_purchase(
    session: AsyncSession, ctx: SecurityContext, purchase_id, payload: CancelPurchaseRequest
) -> PurchaseOut:
    """Placed or completed, without an active receipt (decision 18). A draft is discarded, not cancelled.
    The lines stay as they are (D11). No token: cancelling loses nobody's edit."""
    purchase = await repository.get_purchase(session, company_id=ctx.company_id, purchase_id=purchase_id, lock=True)
    if purchase is None:
        raise errors.purchase_not_found()
    if purchase.status == PurchaseStatus.CANCELLED.value:
        raise errors.purchase_already_cancelled()
    if purchase.status == PurchaseStatus.DRAFT.value:
        raise errors.purchase_is_draft()
    if await repository.has_active_receipts(session, company_id=ctx.company_id, purchase_id=purchase.id):
        raise errors.purchase_has_receipts()
    purchase.status = PurchaseStatus.CANCELLED.value
    purchase.cancelled_at, purchase.cancelled_by, purchase.cancelled_by_name = datetime.now(UTC), ctx.user_id, ctx.name
    purchase.cancel_reason = payload.reason
    purchase.updated_at = purchase.cancelled_at
    await session.commit()
    _log("purchase_cancelled", ctx, purchase)
    return await purchase_reads.get_purchase_out(session, ctx, purchase.id)
