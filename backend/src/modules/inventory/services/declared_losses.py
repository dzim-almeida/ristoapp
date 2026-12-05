"""Declared losses of raw items (Inventory 29 §6; count decisions 105 to 107). They explain what a
count found and never write the ledger. The functions other modules use are exposed by public.py."""

import logging
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import MONEY_PLACES, QUANTITY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, LossCause, StockDeclaredLoss
from src.modules.inventory.schemas.declared_losses import (
    DeclaredLossAdminOut,
    DeclaredLossOut,
    DeclareLossRequest,
    ListLossesQuery,
    LossItemOut,
    UpdateLossRequest,
)
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.schemas.movements import MovementReferenceOut
from src.modules.inventory.services.contract import InventoryContractError, StockReference
from src.modules.inventory.services.items import lock_item
from src.modules.inventory.services.lots import now_utc
from src.modules.inventory.units import factor_to_base, is_compatible, is_exact_in_base, to_base, to_display
from src.modules.inventory.valuation import round_half_up

logger = logging.getLogger(__name__)


def _log(event: str, ctx: SecurityContext, loss: StockDeclaredLoss) -> None:
    # No quantities nor typed texts in the log
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "loss_id": str(loss.id)})


def _closed(item: InventoryItem, occurred_at: datetime) -> bool:
    """A validated count already explained the window the loss is in (decision 106)."""
    return item.last_counted_at is not None and occurred_at <= item.last_counted_at


def _refuse_closed(ctx: SecurityContext, item: InventoryItem, *dates: datetime) -> None:
    if ctx.role != CompanyRole.ADMIN and any(_closed(item, date) for date in dates):
        raise errors.declared_loss_closed()


def _base_quantity(item: InventoryItem, quantity: Decimal, unit: Unit) -> Decimal:
    base = BaseUnit(item.base_unit)
    if not is_compatible(unit, base):
        raise errors.unit_not_allowed("unit")
    result = to_base(quantity, factor_to_base(unit))
    if not is_exact_in_base(result, base):
        raise errors.declared_loss_quantity_invalid()
    return result


def _date(occurred_at: datetime | None) -> datetime:
    now = now_utc()
    if occurred_at is not None and occurred_at > now:
        raise errors.declared_loss_in_future()
    return occurred_at or now


# --- reading -----------------------------------------------------------------------------------


async def _costs_of_now(session: AsyncSession, ctx: TenantContext, item_ids: list[uuid.UUID]) -> dict[uuid.UUID, Decimal | None]:
    """The average cost of now of each item, recorded on the declaration (dashboard decision 36)."""
    markers = await repository.get_latest_markers(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    return {item_id: cost for item_id, (_, _, cost) in markers.items()}


def _estimated(loss: StockDeclaredLoss) -> Decimal | None:
    """The value of a loss at the cost recorded when declared (Inventory 39); None without one."""
    return round_half_up(loss.quantity * loss.unit_cost, MONEY_PLACES) if loss.unit_cost is not None else None


def _can_edit(ctx: TenantContext, loss: StockDeclaredLoss, item: InventoryItem) -> bool:
    """Decision 106: the admin, or who declared it while the window is open; never once cancelled."""
    if loss.cancelled_at is not None:
        return False
    return ctx.role == CompanyRole.ADMIN or (loss.created_by == ctx.user_id and not _closed(item, loss.occurred_at))


async def _outs(
    session: AsyncSession, ctx: TenantContext, rows: list[tuple[StockDeclaredLoss, InventoryItem]], *, costs: bool
) -> list[DeclaredLossOut]:
    outs: list[DeclaredLossOut] = []
    for loss, item in rows:
        fields = {
            "id": loss.id,
            "item": LossItemOut(id=item.id, name=item.name, unit=Unit(item.unit)),
            "quantity": loss.input_quantity.quantize(QUANTITY_PLACES),
            "unit": Unit(loss.input_unit),
            "cause": LossCause(loss.cause),
            "occurred_at": loss.occurred_at,
            "notes": loss.notes,
            "actor_id": loss.created_by,
            "actor_name": loss.actor_name,
            "reference": (
                MovementReferenceOut(id=loss.reference_id, code=loss.reference_code) if loss.reference_code else None
            ),
            "created_at": loss.created_at,
            "can_edit": _can_edit(ctx, loss, item),
        }
        if costs:
            outs.append(DeclaredLossAdminOut(**fields, estimated_value=_estimated(loss)))
        else:
            outs.append(DeclaredLossOut(**fields))
    return outs


async def list_losses(
    session: AsyncSession, ctx: SecurityContext, query: ListLossesQuery
) -> tuple[list[DeclaredLossOut], int]:
    """Newest first, cancelled ones out; R$ only for the admin (decision 138)."""
    rows, total = await repository.list_declared_losses(session, company_id=ctx.company_id, query=query)
    return await _outs(session, ctx, rows, costs=ctx.role == CompanyRole.ADMIN), total


# --- declaring, correcting and cancelling --------------------------------------------------------


async def register_declared_loss(
    session: AsyncSession, ctx: SecurityContext, payload: DeclareLossRequest, *, device_id: uuid.UUID | None = None
) -> DeclaredLossOut:
    """Any role; an inactive item too (a loss is a fact). Inside a window already counted, only the
    admin: the item is locked, so a validation under way is waited for."""
    item = await lock_item(session, ctx, payload.item_id)
    if item.kind == ItemKind.SEMI_PREPARED:
        raise errors.declared_loss_raw_only()
    quantity = _base_quantity(item, payload.quantity, payload.unit)
    occurred_at = _date(payload.occurred_at)
    _refuse_closed(ctx, item, occurred_at)
    # The cost of the moment it is declared, also for a past date (Inventory 39 D1)
    unit_cost = (await _costs_of_now(session, ctx, [item.id])).get(item.id)
    loss = await repository.add_declared_loss(
        session,
        StockDeclaredLoss(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=item.id,
            quantity=quantity,
            input_quantity=payload.quantity,
            input_unit=payload.unit,
            unit_cost=unit_cost,
            cause=payload.cause,
            occurred_at=occurred_at,
            notes=payload.notes,
            actor_name=ctx.name,
            device_id=str(device_id) if device_id else None,
        ),
    )
    [out] = await _outs(session, ctx, [(loss, item)], costs=False)
    await session.commit()
    _log("inventory_loss_declared", ctx, loss)
    return out


async def _editable(
    session: AsyncSession, ctx: SecurityContext, loss_id: uuid.UUID
) -> tuple[StockDeclaredLoss, InventoryItem]:
    found = await repository.get_declared_loss(session, company_id=ctx.company_id, loss_id=loss_id)
    if found is None or found.cancelled_at is not None:
        raise errors.declared_loss_not_found()
    if ctx.role != CompanyRole.ADMIN and found.created_by != ctx.user_id:
        raise errors.declared_loss_not_yours()
    item = await lock_item(session, ctx, found.item_id)
    loss = await repository.get_declared_loss(session, company_id=ctx.company_id, loss_id=loss_id, for_update=True)
    if loss is None or loss.cancelled_at is not None:
        raise errors.declared_loss_not_found()
    _refuse_closed(ctx, item, loss.occurred_at)
    return loss, item


async def update_declared_loss(
    session: AsyncSession, ctx: SecurityContext, loss_id: uuid.UUID, payload: UpdateLossRequest
) -> DeclaredLossOut:
    loss, item = await _editable(session, ctx, loss_id)
    sent = payload.model_fields_set
    if payload.occurred_at is not None:
        occurred_at = _date(payload.occurred_at)
        _refuse_closed(ctx, item, occurred_at)
        loss.occurred_at = occurred_at
    if payload.quantity is not None and payload.unit is not None:
        loss.quantity = _base_quantity(item, payload.quantity, payload.unit)
        loss.input_quantity, loss.input_unit = payload.quantity, payload.unit
    if payload.cause is not None:
        loss.cause = payload.cause
    if "notes" in sent:
        loss.notes = payload.notes
    await session.flush()
    [out] = await _outs(session, ctx, [(loss, item)], costs=False)
    await session.commit()
    _log("inventory_loss_updated", ctx, loss)
    return out


async def cancel_declared_loss(session: AsyncSession, ctx: SecurityContext, loss_id: uuid.UUID) -> None:
    loss, _ = await _editable(session, ctx, loss_id)
    loss.cancelled_at, loss.cancelled_by, loss.cancelled_by_name = now_utc(), ctx.user_id, ctx.name
    await session.commit()
    _log("inventory_loss_cancelled", ctx, loss)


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
    can_edit: bool  # for who asks, now (decision 106); False once cancelled
    estimated_value: Decimal | None  # at the cost recorded when declared, 2 places; the caller decides who sees it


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
            can_edit=_can_edit(ctx, loss, item),
            estimated_value=_estimated(loss),
        )
        for loss, item, category in found
    ], total


async def list_declared_loss_actors(session: AsyncSession, ctx: SecurityContext) -> list[tuple[uuid.UUID, str]]:
    """Who declared at least one loss, cancelled ones included, by name. The name is the most recent
    one the person declared with."""
    return await repository.declared_loss_actors(session, company_id=ctx.company_id)


# --- contract (§6.3) -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LossLine:
    item_id: uuid.UUID
    quantity: Decimal  # base unit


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
    costs = await _costs_of_now(session, ctx, list(items))  # one read for every line (Inventory 39)
    for line in lines:
        item = items[line.item_id]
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
                unit_cost=costs.get(item.id),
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


# --- totals of a period, for the dashboard (Inventory 39 §6.5) --------------------------------------


@dataclass(frozen=True, slots=True)
class CauseTotal:
    cause: LossCause
    value: Decimal  # R$, 2 places: only the declarations with a cost
    count: int  # every valid declaration of the cause
    without_value_count: int  # of those, the ones with no recorded cost


@dataclass(frozen=True, slots=True)
class DeclaredLossTotals:
    total_value: Decimal  # R$, 2 places
    count: int
    without_value_count: int
    by_cause: list[CauseTotal]  # causes with count > 0, highest value first, then the enum order


async def get_declared_loss_totals(
    session: AsyncSession, ctx: TenantContext, *, start: datetime, end: datetime
) -> DeclaredLossTotals:
    """Valid losses with occurred_at in [start, end), the interval of the losses tab (decision 32),
    by cause, each valued at its recorded cost and rounded per loss as the list does. Dates
    without a timezone raise ValueError; start >= end gives zeros. Contract: no role check, no commit."""
    if any(moment.tzinfo is None or moment.utcoffset() is None for moment in (start, end)):
        raise ValueError("start and end must carry a timezone")
    if start >= end:
        return DeclaredLossTotals(total_value=Decimal("0.00"), count=0, without_value_count=0, by_cause=[])
    order = list(LossCause)
    by_cause = sorted(
        (
            CauseTotal(cause=LossCause(row.cause), value=row.value, count=row.count, without_value_count=row.without_value)
            for row in await repository.declared_loss_totals(session, company_id=ctx.company_id, start=start, end=end)
        ),
        key=lambda total: (-total.value, order.index(total.cause)),
    )
    return DeclaredLossTotals(
        total_value=sum((total.value for total in by_cause), Decimal("0.00")),
        count=sum(total.count for total in by_cause),
        without_value_count=sum(total.without_value_count for total in by_cause),
        by_cause=by_cause,
    )
