"""Losses of raw items (Inventory 29 §6, revised by Inventory 39 §6; count decisions 105, 149, 158 to 160).

A loss now writes the ledger: a `waste` line at the average cost of the moment, dated now, and the
declared loss that keeps its cause and justification, linked to the line. The functions other modules
use are exposed by public.py.
"""

import logging
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import MONEY_PLACES, QUANTITY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, LossCause, StockDeclaredLoss
from src.modules.inventory.schemas.declared_losses import DeclaredLossOut, DeclareLossRequest, LossItemOut
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.services import ledger
from src.modules.inventory.services.contract import InventoryContractError, StockReference
from src.modules.inventory.services.items import lock_item
from src.modules.inventory.units import factor_to_base, is_compatible, is_exact_in_base, to_base, to_display
from src.modules.inventory.valuation import round_half_up

logger = logging.getLogger(__name__)

def _log(event: str, ctx: SecurityContext, loss: StockDeclaredLoss) -> None:
    # No quantities nor typed texts in the log
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "loss_id": str(loss.id)})


def _base_quantity(item: InventoryItem, quantity: Decimal, unit: Unit) -> Decimal:
    base = BaseUnit(item.base_unit)
    if not is_compatible(unit, base):
        raise errors.unit_not_allowed("unit")
    result = to_base(quantity, factor_to_base(unit))
    if not is_exact_in_base(result, base):
        raise errors.declared_loss_quantity_invalid()
    return result


async def _averages(session: AsyncSession, ctx: TenantContext, items: list[InventoryItem]) -> dict[uuid.UUID, Decimal | None]:
    """The average cost of now of each item: the estimate of a loss (decision 138)."""
    markers = await repository.get_latest_markers(session, company_id=ctx.company_id, item_ids=list({item.id for item in items}))
    return {item_id: cost for item_id, (_, _, cost) in markers.items()}


def _estimated(loss: StockDeclaredLoss, cost: Decimal | None) -> Decimal | None:
    return round_half_up(loss.quantity * cost, MONEY_PLACES) if cost is not None else None


# --- registering a loss -------------------------------------------------------------------------


async def register_declared_loss(
    session: AsyncSession, ctx: SecurityContext, payload: DeclareLossRequest, *, device_id: uuid.UUID | None = None
) -> DeclaredLossOut:
    """Count decisions 159 and 160: a waste line now, at the average cost of the moment, and the
    declared loss linked to it. Refuses without telling the balance (122). Commits, as today."""
    item = await lock_item(session, ctx, payload.item_id)  # inactive too: it may have balance (150)
    if item.kind == ItemKind.SEMI_PREPARED:
        raise errors.loss_semi_by_lot()
    quantity = _base_quantity(item, payload.quantity, payload.unit)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    if latest is None or latest.average_cost_after is None or quantity > latest.balance_after:
        raise errors.loss_exceeds_stock()  # never the balance (122)
    movement = ledger.waste_line(
        item, quantity, latest.average_cost_after, typed=payload.quantity, unit=payload.unit,
        cause=payload.cause, justification=payload.justification,
    )  # fmt: skip
    await ledger.append(session, ctx, movement, device_id=device_id)
    loss = await repository.add_declared_loss(
        session,
        StockDeclaredLoss(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=item.id,
            quantity=quantity,
            input_quantity=payload.quantity,
            input_unit=payload.unit,
            cause=payload.cause,
            occurred_at=movement.effective_at,
            notes=payload.justification,
            actor_name=ctx.name,
            device_id=str(device_id) if device_id else None,
            movement_id=movement.id,
        ),
    )
    out = DeclaredLossOut(
        id=loss.id,
        item=LossItemOut(id=item.id, name=item.name, unit=Unit(item.unit)),
        lot=None,
        quantity=loss.input_quantity.quantize(QUANTITY_PLACES),
        unit=Unit(loss.input_unit),
        cause=LossCause(loss.cause),
        justification=payload.justification,
        actor_name=loss.actor_name,
        movement_id=movement.id,
        created_at=loss.created_at,
    )
    await session.commit()
    _log("inventory_loss_declared", ctx, loss)
    return out


@dataclass(frozen=True, slots=True)
class LossLine:
    item_id: uuid.UUID
    quantity: Decimal  # base unit


@dataclass(frozen=True, slots=True)
class OrderLoss:
    written: list[LossLine]  # what left, item by item, up to its balance
    short: list[LossLine]  # what the ledger did not have: the screen warns the cook
    value: Decimal  # R$ of the written lines, positive


async def post_order_loss(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    lines: Sequence[LossLine],
    *,
    cause: LossCause,
    justification: str,
    device_id: uuid.UUID | None = None,
) -> OrderLoss:
    """Count decision 158: each raw item leaves as a loss up to the balance it has, with the
    reference of the order. Never commits."""
    items: dict[uuid.UUID, InventoryItem] = {}
    for item_id in sorted({line.item_id for line in lines}):  # id order, as every writer
        item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
        if item is None or item.kind == ItemKind.SEMI_PREPARED:
            raise InventoryContractError("a loss of an order needs a raw item")
        items[item_id] = item
    written: list[LossLine] = []
    short: list[LossLine] = []
    value = Decimal(0)
    for line in lines:
        if line.quantity <= 0:
            raise InventoryContractError("a loss needs a quantity above zero")
        item = items[line.item_id]
        latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
        balance = latest.balance_after if latest else Decimal(0)
        take = min(line.quantity, balance)
        if take < line.quantity:
            short.append(LossLine(item.id, line.quantity - take))
        if take <= 0:
            continue
        assert latest is not None and latest.average_cost_after is not None  # a balance has lines and an average
        movement = ledger.waste_line(item, take, latest.average_cost_after, cause=cause, justification=justification)
        movement.origin, movement.reference_id, movement.reference_code = reference.origin, reference.id, reference.code
        await ledger.append(session, ctx, movement, device_id=device_id)
        await repository.add_declared_loss(
            session,
            StockDeclaredLoss(
                company_id=ctx.company_id,
                created_by=ctx.user_id,
                item_id=item.id,
                quantity=take,
                input_quantity=to_display(take, Unit(item.unit)),
                input_unit=item.unit,
                cause=cause,
                occurred_at=movement.effective_at,
                notes=justification,
                actor_name=ctx.name,
                device_id=str(device_id) if device_id else None,
                reference_id=reference.id,
                reference_code=reference.code,
                movement_id=movement.id,
            ),
        )
        written.append(LossLine(item.id, take))
        value += -movement.total_value
    return OrderLoss(written=written, short=short, value=value)


# --- the losses tab (Inventory 35) -------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LossRowFilters:
    search: str | None = None  # part of the item name, accents and case ignored
    item_id: uuid.UUID | None = None
    actor_id: uuid.UUID | None = None
    cause: LossCause | None = None
    occurred_from: datetime | None = None  # inclusive
    occurred_to: datetime | None = None  # exclusive
    include_cancelled: bool = False


@dataclass(frozen=True, slots=True)
class DeclaredLossRow:
    loss_id: uuid.UUID
    item_id: uuid.UUID
    item_name: str
    item_unit: Unit  # display unit of the item
    category_name: str
    quantity: Decimal  # as typed, 3 places
    unit: Unit  # as typed
    base_quantity: Decimal  # base unit
    cause: LossCause
    occurred_at: datetime
    notes: str | None
    actor_id: uuid.UUID
    actor_name: str
    from_device: bool  # declared on an operational device (Operational 09)
    reference_id: uuid.UUID | None
    reference_code: str | None  # the order cancelled with a loss (decision 92)
    created_at: datetime
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    can_edit: bool  # always False since Inventory 39: only the admin undoes a loss, by reversal (160)
    estimated_value: Decimal | None  # at the average cost of now, 2 places; the caller decides who sees it


async def list_declared_loss_rows(
    session: AsyncSession,
    ctx: SecurityContext,
    filters: LossRowFilters,
    *,
    offset: int | None = None,
    limit: int | None = None,
) -> tuple[list[DeclaredLossRow], int]:
    """Newest first (occurred_at desc, id). Without offset and limit, every matching row: the summary
    of a week or a month. Never commits."""
    found, total = await repository.declared_loss_rows(
        session,
        company_id=ctx.company_id,
        search=filters.search,
        item_id=filters.item_id,
        actor_id=filters.actor_id,
        cause=filters.cause.value if filters.cause is not None else None,
        occurred_from=filters.occurred_from,
        occurred_to=filters.occurred_to,
        include_cancelled=filters.include_cancelled,
        offset=offset,
        limit=limit,
    )
    averages = await _averages(session, ctx, [item for _, item, _ in found]) if found else {}
    return [
        DeclaredLossRow(
            loss_id=loss.id,
            item_id=item.id,
            item_name=item.name,
            item_unit=Unit(item.unit),
            category_name=category,
            quantity=loss.input_quantity.quantize(QUANTITY_PLACES),
            unit=Unit(loss.input_unit),
            base_quantity=loss.quantity,
            cause=LossCause(loss.cause),
            occurred_at=loss.occurred_at,
            notes=loss.notes,
            actor_id=loss.created_by,
            actor_name=loss.actor_name,
            from_device=loss.device_id is not None,
            reference_id=loss.reference_id,
            reference_code=loss.reference_code,
            created_at=loss.created_at,
            cancelled_at=loss.cancelled_at,
            cancelled_by_name=loss.cancelled_by_name,
            can_edit=False,
            estimated_value=_estimated(loss, averages.get(item.id)),
        )
        for loss, item, category in found
    ], total


async def list_declared_loss_actors(session: AsyncSession, ctx: SecurityContext) -> list[tuple[uuid.UUID, str]]:
    """Who declared at least one loss, cancelled ones included, by name. The name is the most recent
    one the person declared with."""
    return await repository.declared_loss_actors(session, company_id=ctx.company_id)


# --- contract (§6.3) -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LossWindow:
    start: datetime | None  # exclusive; None = since ever
    end: datetime  # inclusive


@dataclass(frozen=True, slots=True)
class DeclaredLossInfo:
    loss_id: uuid.UUID
    item_id: uuid.UUID
    quantity: Decimal  # base unit
    cause: LossCause
    occurred_at: datetime
    actor_name: str
    reference_code: str | None


async def declare_losses(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    lines: Sequence[LossLine],
    *,
    cause: LossCause,
    occurred_at: datetime,
    notes: str | None,
    device_id: uuid.UUID | None = None,
) -> int:
    """The raw items of a document cancelled with a loss (decision 92); how many were declared. No
    commit; a window counted meanwhile does not refuse it (D2)."""
    items = {
        item.id: item
        for item in await repository.get_items_by_ids(
            session, company_id=ctx.company_id, item_ids=[line.item_id for line in lines]
        )
    }
    for line in lines:
        item = items.get(line.item_id)
        if item is None or item.kind == ItemKind.SEMI_PREPARED or line.quantity <= 0:
            raise InventoryContractError("a declared loss needs a raw item and a quantity above zero")
        unit = Unit(item.unit)
        await repository.add_declared_loss(
            session,
            StockDeclaredLoss(
                company_id=ctx.company_id,
                created_by=ctx.user_id,
                item_id=item.id,
                quantity=line.quantity,
                input_quantity=to_display(line.quantity, unit),
                input_unit=unit,
                cause=cause,
                occurred_at=occurred_at,
                notes=notes,
                actor_name=ctx.name,
                device_id=str(device_id) if device_id else None,
                reference_id=reference.id,
                reference_code=reference.code,
            ),
        )
    return len(lines)


async def get_declared_losses(
    session: AsyncSession, ctx: TenantContext, windows: Mapping[uuid.UUID, LossWindow]
) -> dict[uuid.UUID, list[DeclaredLossInfo]]:
    """The losses of each item inside its window, by date; every item asked gets an entry."""
    result: dict[uuid.UUID, list[DeclaredLossInfo]] = {item_id: [] for item_id in windows}
    if not windows:
        return result
    losses = await repository.declared_losses_until(
        session, company_id=ctx.company_id, item_ids=list(windows), end=max(window.end for window in windows.values())
    )
    for loss in losses:
        window = windows[loss.item_id]
        if loss.occurred_at > window.end or (window.start is not None and loss.occurred_at <= window.start):
            continue
        result[loss.item_id].append(
            DeclaredLossInfo(
                loss_id=loss.id,
                item_id=loss.item_id,
                quantity=loss.quantity,
                cause=LossCause(loss.cause),
                occurred_at=loss.occurred_at,
                actor_name=loss.actor_name,
                reference_code=loss.reference_code,
            )
        )
    return result
