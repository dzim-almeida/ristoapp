"""Lots of semi-prepared items (Inventory 17; production decisions 43 to 51, 54, 58, 66, 69 to 71).

Every ledger line of a semi-prepared item is allocated to the lots it touched, right after
`ledger.append`, in the same transaction and with the item locked (§6.5). Two invariants hold
and are checked by the tests: the balance of a lot is the sum of its allocations, and the
allocations of a line add up to its quantity. "Sem lote" is never stored: it is the item
balance minus the sum of its lots (decision 45), and its allocations have lot_id null.
"""

import logging
import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import EXPIRED_LOSS_REASON, EXPIRING_SOON_HOURS, MONEY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    LotPortionKind,
    MovementType,
    PortioningKind,
    PortionStatus,
    StockDeclaredLoss,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockMovement,
)
from src.modules.inventory.schemas.conservation_modes import shelf_life_out
from src.modules.inventory.schemas.items import ItemKind, Unit
from src.modules.inventory.schemas.lots import (
    DiscardRequest,
    ListLotsQuery,
    LotCookListOut,
    LotCookOut,
    LotPortionCookOut,
    LotItemOut,
    LotListOut,
    LotModeOut,
    LotOut,
    LotPortionOut,
    LotLossRequest,
    LotRefOut,
    LotsSummaryOut,
    LotStatus,
)
from src.modules.inventory.services import ledger
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.units import factor_to_base, to_display
from src.modules.inventory.valuation import round_half_up

logger = logging.getLogger(__name__)


def now_utc() -> datetime:
    """The server clock: lot statuses are computed on read (decision 58)."""
    return datetime.now(UTC)


def lot_status(lot: StockLot, now: datetime) -> LotStatus:
    if lot.balance == 0:
        return LotStatus.DEPLETED
    if now >= lot.expires_at:
        return LotStatus.EXPIRED
    if lot.expires_at - now < timedelta(hours=EXPIRING_SOON_HOURS):
        return LotStatus.EXPIRING
    return LotStatus.VALID


# --- allocation (§6.5) --------------------------------------------------------------------------


class AllocationOrder(StrEnum):
    OUTGOING = "outgoing"  # Saída (manual or of an order): "Sem lote", then valid lots; never expired
    LOSS = "loss"  # Perda and Ajuste negativo: expired lots, "Sem lote", then valid lots
    INCOMING = "incoming"  # Ajuste positivo, saldo inicial: "Sem lote" (or the lot given)


@dataclass(frozen=True, slots=True)
class LotAllocationInfo:
    """What one ledger line took from (or put into) one lot; lot_id None = "Sem lote"."""

    lot_id: uuid.UUID | None
    code: str | None
    expires_at: datetime | None
    quantity: Decimal  # base unit, positive


Part = tuple[StockLot | None, Decimal]  # (lot or "Sem lote", signed quantity in the base unit)


def _info(lot: StockLot | None, quantity: Decimal) -> LotAllocationInfo:
    return LotAllocationInfo(
        lot_id=lot.id if lot else None,
        code=lot.code if lot else None,
        expires_at=lot.expires_at if lot else None,
        quantity=abs(quantity),
    )


async def _unlotted(session: AsyncSession, ctx: TenantContext, balance: Decimal, lots: list[StockLot]) -> Decimal:
    unlotted = balance - sum((lot.balance for lot in lots), Decimal(0))
    if unlotted < 0:
        # Decision 44 (production decision 93 B): the lots never hold more than the item
        raise InventoryContractError("the lots of the item hold more than its balance")
    return unlotted


async def _outgoing_parts(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    *,
    need: Decimal,
    balance_before: Decimal,
    order: AllocationOrder,
    now: datetime,
) -> list[Part]:
    """The lots in order: the expired ones first in a loss (decision 73), then "Sem lote", then
    the valid ones by PVPS."""
    lots = await repository.lots_with_balance(session, company_id=ctx.company_id, item_id=item.id, for_update=True)
    unlotted = await _unlotted(session, ctx, balance_before, lots)
    expired = [lot for lot in lots if lot.expires_at <= now]
    valid = [lot for lot in lots if lot.expires_at > now]
    ordered: list[StockLot | None] = [*(expired if order is AllocationOrder.LOSS else []), None, *valid]

    parts: list[Part] = []
    for lot in ordered:
        if need == 0:
            break
        take = min(need, unlotted if lot is None else lot.balance)
        if take > 0:
            parts.append((lot, -take))
            need -= take
    if need > 0:
        raise InventoryContractError("the lots do not cover the outgoing quantity")
    return parts


async def write_parts(
    session: AsyncSession,
    ctx: SecurityContext,
    movement: StockMovement,
    parts: list[Part],
    *,
    portion_id: uuid.UUID | None = None,
) -> list[LotAllocationInfo]:
    """One allocation row per lot touched; the lot balances change in the same flush. `portion_id`:
    the label of a portioned lot the line is about, with a single part (Inventory 28 D4)."""
    merged: dict[uuid.UUID | None, tuple[StockLot | None, Decimal]] = {}
    for lot, quantity in parts:
        key = lot.id if lot else None
        previous = merged.get(key, (lot, Decimal(0)))[1]
        merged[key] = (lot, previous + quantity)
    rows = []
    for lot, quantity in merged.values():
        if lot is not None:
            lot.balance += quantity
            if lot.balance < 0:
                raise InventoryContractError("a lot balance would go below zero")
        rows.append(
            StockLotAllocation(
                company_id=ctx.company_id,
                movement_id=movement.id,
                lot_id=lot.id if lot else None,
                portion_id=portion_id,
                quantity=quantity,
            )
        )
    await repository.add_allocations(session, rows)
    return [_info(lot, quantity) for lot, quantity in merged.values()]


def check_portioned_lot(lot: StockLot, portions: list[StockLotPortion]) -> None:
    """Count decision 121: the balance of a portioned lot is the sum of its labels in stock (stored
    or waiting for their print). Called before every write that touches labels ends; a mismatch
    undoes the caller's transaction."""
    if lot.portioning != PortioningKind.PORTIONS:
        return
    in_stock = (PortionStatus.STORED, PortionStatus.LABEL_PENDING)
    total = sum((p.quantity for p in portions if p.lot_id == lot.id and p.status in in_stock), Decimal(0))
    if lot.balance != total:
        raise InventoryContractError("the balance of the lot is not the sum of its labels")


async def allocate(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    movement: StockMovement,
    *,
    order: AllocationOrder,
    lot: StockLot | None = None,
    now: datetime | None = None,
) -> list[LotAllocationInfo]:
    """Allocate a line just appended. Raw items get nothing (D4). With `lot`, the whole line goes
    to it (the lot is checked and locked by the caller)."""
    if item.kind != ItemKind.SEMI_PREPARED:
        return []
    quantity = movement.quantity
    if lot is not None:
        parts: list[Part] = [(lot, quantity)]
    elif quantity > 0:
        parts = [(None, quantity)]
    else:
        parts = await _outgoing_parts(
            session,
            ctx,
            item,
            need=-quantity,
            balance_before=movement.balance_after - quantity,
            order=order,
            now=now or now_utc(),
        )
    return await write_parts(session, ctx, movement, parts)


async def check_unlotted_exit(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, balance: Decimal, need: Decimal
) -> None:
    """A manual Saída, Perda or negative Ajuste of a semi-prepared item leaves only the "Sem lote"
    (count decision 152): `need` (base unit, positive) above it is refused, whatever the lots hold.
    Called before the line is written, with the item locked."""
    lots = await repository.lots_with_balance(session, company_id=ctx.company_id, item_id=item.id, for_update=True)
    if need > await _unlotted(session, ctx, balance, lots):
        raise errors.semi_lot_manual_not_allowed()


async def allocate_unlotted(session: AsyncSession, ctx: SecurityContext, movement: StockMovement) -> None:
    """The whole line goes to the "Sem lote": no manual movement touches a lot (decision 152), so the
    balance of a portioned lot stays the sum of its labels (decision 121)."""
    await write_parts(session, ctx, movement, [(None, movement.quantity)])


async def plan_reversal(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, original: StockMovement, balance: Decimal
) -> list[Part] | None:
    """The opposite of the original allocations, in the same lots (decision 71). None when a lot
    (or the "Sem lote") does not hold what would leave it. A line from before the lots has no
    allocation: it was all "Sem lote" (decision 48)."""
    if item.kind != ItemKind.SEMI_PREPARED:
        return []
    allocations = (
        await repository.allocations_of_movements(session, company_id=ctx.company_id, movement_ids=[original.id])
    ).get(original.id, [])
    lot_ids = sorted({a.lot_id for a in allocations if a.lot_id is not None})
    locked = {lot_id: await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True) for lot_id in lot_ids}
    pairs = [(a.lot_id, a.quantity) for a in allocations] or [(None, original.quantity)]
    parts: list[Part] = [(locked[lot_id] if lot_id else None, -quantity) for lot_id, quantity in pairs]

    lots = await repository.lots_with_balance(session, company_id=ctx.company_id, item_id=item.id, for_update=True)
    unlotted = await _unlotted(session, ctx, balance, lots)
    for lot, quantity in parts:
        available = unlotted if lot is None else lot.balance
        if quantity < 0 and available + quantity < 0:
            return None
    return parts


# --- creation at the completion of an order (§6.6) ---------------------------------------------


@dataclass(frozen=True, slots=True)
class LotRequest:
    """The lot an Entrada de produção creates (decisions 43, 46 and 54)."""

    conservation_mode_id: uuid.UUID
    conservation_mode_name: str  # as copied by the order (decision 55)
    temperature_range: str
    shelf_life_hours: int
    portioning: PortioningKind
    portion_quantity: Decimal | None  # base unit
    portion_count: int | None
    produced_at: datetime  # the order's closed_at: one instant for order, lot and label (D2)


@dataclass(frozen=True, slots=True)
class CreatedLot:
    id: uuid.UUID
    code: str
    expires_at: datetime
    limited_by: LotAllocationInfo | None  # the consumed lot that set the expiry
    origin_unlotted: bool  # a semi-prepared line took from "Sem lote" (decision 54)


def _portions(request: LotRequest, output_quantity: Decimal) -> tuple[list[StockLotPortion], Decimal | None]:
    """N portions and the remainder, or one "Lote inteiro". Only the coherence of the numbers is
    checked here; the order's rules (yield, 50 labels) are Production 07's."""
    if request.portioning is PortioningKind.WHOLE:
        if request.portion_quantity is not None or request.portion_count is not None:
            raise InventoryContractError("a whole lot has no portion quantity nor count")
        return [StockLotPortion(number=1, kind=LotPortionKind.WHOLE, quantity=output_quantity)], None
    quantity, count = request.portion_quantity, request.portion_count
    if quantity is None or count is None or quantity <= 0 or count < 1:
        raise InventoryContractError("portions need a quantity above zero and a count of at least one")
    remainder = output_quantity - quantity * count
    if remainder < 0:
        raise InventoryContractError("the portions add up to more than the output")
    portions = [StockLotPortion(number=n, kind=LotPortionKind.PORTION, quantity=quantity) for n in range(1, count + 1)]
    if remainder > 0:
        portions.append(StockLotPortion(number=count + 1, kind=LotPortionKind.REMAINDER, quantity=remainder))
    return portions, remainder or None  # no "Restante" when the portions fill the lot


async def create_lot(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    item: InventoryItem,
    origin: str,
    reference_id: uuid.UUID,
    code: str,
    request: LotRequest,
    output_quantity: Decimal,
    consumed: list[LotAllocationInfo],
) -> tuple[StockLot, CreatedLot]:
    """The lot of an order, born with balance zero: the Entrada fills it through its allocation
    (D1). Expiry: the shortest of the mode period and the consumed lots (decision 54, D3)."""
    if request.shelf_life_hours < 1:
        raise InventoryContractError("the shelf life must be at least one hour")
    portions, remainder = _portions(request, output_quantity)
    expires_at = request.produced_at + timedelta(hours=request.shelf_life_hours)
    limited_by = None
    for allocation in consumed:
        if allocation.lot_id is not None and allocation.expires_at is not None and allocation.expires_at < expires_at:
            expires_at, limited_by = allocation.expires_at, allocation
    lot = StockLot(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        item_id=item.id,
        code=code,
        origin=origin,
        reference_id=reference_id,
        conservation_mode_id=request.conservation_mode_id,
        conservation_mode_name=request.conservation_mode_name,
        temperature_range=request.temperature_range,
        shelf_life_hours=request.shelf_life_hours,
        produced_at=request.produced_at,
        expires_at=expires_at,
        limited_by_lot_id=limited_by.lot_id if limited_by else None,
        origin_unlotted=any(allocation.lot_id is None for allocation in consumed),
        initial_quantity=output_quantity,
        balance=Decimal(0),
        portioning=request.portioning,
        portion_quantity=request.portion_quantity,
        portion_count=request.portion_count,
        remainder_quantity=remainder,
        created_by_name=ctx.name,
    )
    for portion in portions:
        portion.company_id = ctx.company_id
    await repository.add_lot(session, lot, portions)
    return lot, CreatedLot(
        id=lot.id, code=lot.code, expires_at=lot.expires_at, limited_by=limited_by, origin_unlotted=lot.origin_unlotted
    )


# --- reading (§4) -------------------------------------------------------------------------------


def _of(label: str) -> str:
    return ("da " if label.startswith(("Porção", "Sobra")) else "do ") + label


def portion_labels(lot: StockLot, portions: list[StockLotPortion]) -> dict[uuid.UUID, str]:
    """"Porção 2 de 4", "Restante", "Lote inteiro", "Sobra da Porção 3" (D5: the label and the
    screen speak alike)."""
    by_id = {portion.id: portion for portion in portions}
    labels: dict[uuid.UUID, str] = {}

    def label(portion: StockLotPortion) -> str:
        if portion.id not in labels:
            match portion.kind:
                case LotPortionKind.WHOLE:
                    text = "Lote inteiro"
                case LotPortionKind.PORTION:
                    text = f"Porção {portion.number} de {lot.portion_count}"
                case LotPortionKind.REMAINDER:
                    text = "Restante"
                case _:
                    parent = by_id.get(portion.parent_id) if portion.parent_id else None
                    text = f"Sobra {_of(short(parent))}" if parent else "Sobra"
            labels[portion.id] = text
        return labels[portion.id]

    def short(portion: StockLotPortion) -> str:
        # "Sobra da Porção 2", not "Sobra da Porção 2 de 4"
        return f"Porção {portion.number}" if portion.kind == LotPortionKind.PORTION else label(portion)

    for portion in portions:
        label(portion)
    return labels


def label_count(portions: list[StockLotPortion]) -> int:
    return sum(1 for portion in portions if portion.status != PortionStatus.REPLACED)


async def _limited_refs(
    session: AsyncSession, ctx: TenantContext, lots: list[StockLot]
) -> dict[uuid.UUID, LotRefOut]:
    ids = list({lot.limited_by_lot_id for lot in lots if lot.limited_by_lot_id})
    rows = await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=ids)
    return {
        row.lot.id: LotRefOut(id=row.lot.id, code=row.lot.code, item_name=row.item.name, expires_at=row.lot.expires_at)
        for row in rows
    }


def _list_out(row: repository.LotRow, portions: list[StockLotPortion], now: datetime) -> dict:
    lot, item = row.lot, row.item
    unit = Unit(item.unit)
    return {
        "id": lot.id,
        "code": lot.code,
        "item": LotItemOut(id=item.id, name=item.name, category_name=row.category.name, unit=unit),
        "produced_at": lot.produced_at,
        "expires_at": lot.expires_at,
        "status": lot_status(lot, now),
        "conservation_mode": LotModeOut(
            name=lot.conservation_mode_name,
            temperature_range=lot.temperature_range,
            shelf_life=shelf_life_out(lot.shelf_life_hours),
        ),
        "initial_quantity": to_display(lot.initial_quantity, unit),
        "balance": to_display(lot.balance, unit),
        "label_count": label_count(portions),
        "limited_by_shorter_expiry": lot.limited_by_lot_id is not None,
        "created_by_name": lot.created_by_name,
    }


_IN_STOCK = (PortionStatus.STORED, PortionStatus.LABEL_PENDING)


def _cook_list_fields(row: repository.LotRow, portions: list[StockLotPortion], now: datetime) -> dict:
    """"7 de 10 porções de 0,5 kg" and nothing of the kg left (count decision 122)."""
    fields = _list_out(row, portions, now)
    for name in ("initial_quantity", "balance"):
        fields.pop(name)
    lot, unit = row.lot, Unit(row.item.unit)
    portioned = lot.portioning == PortioningKind.PORTIONS
    return fields | {
        "portioning": PortioningKind(lot.portioning),
        "labels_in_stock": sum(1 for p in portions if p.status in _IN_STOCK),
        "portion_count": lot.portion_count if portioned else None,
        "portion_quantity": to_display(lot.portion_quantity, unit) if portioned and lot.portion_quantity is not None else None,
    }


def _cook_lot_out(out: LotOut, row: repository.LotRow, portions: list[StockLotPortion], now: datetime) -> LotCookOut:
    whole = row.lot.portioning == PortioningKind.WHOLE
    return LotCookOut(
        **_cook_list_fields(row, portions, now),
        reference_id=out.reference_id,
        origin_unlotted=out.origin_unlotted,
        origin_corrected=out.origin_corrected,
        limited_by=out.limited_by,
        portions=[
            LotPortionCookOut(**portion.model_dump(exclude={"quantity"}), quantity=None if whole else portion.quantity)
            for portion in out.portions
        ],
    )


async def build_lot_outs(
    session: AsyncSession, ctx: TenantContext, rows: list[repository.LotRow], now: datetime
) -> list[LotOut] | list[LotCookOut]:
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=[row.lot.id for row in rows])
    limited = await _limited_refs(session, ctx, [row.lot for row in rows])
    outs = []
    for row in rows:
        lot, unit = row.lot, Unit(row.item.unit)
        own = portions.get(lot.id, [])
        labels = portion_labels(lot, own)
        outs.append(
            LotOut(
                **_list_out(row, own, now),
                reference_id=lot.reference_id,
                portioning=PortioningKind(lot.portioning),
                portion_quantity=to_display(lot.portion_quantity, unit) if lot.portion_quantity is not None else None,
                portion_count=lot.portion_count,
                remainder_quantity=(
                    to_display(lot.remainder_quantity, unit) if lot.remainder_quantity is not None else None
                ),
                origin_unlotted=lot.origin_unlotted,
                origin_corrected=lot.origin_corrected,
                limited_by=limited.get(lot.limited_by_lot_id) if lot.limited_by_lot_id else None,
                portions=[
                    LotPortionOut(
                        id=portion.id,
                        number=portion.number,
                        kind=LotPortionKind(portion.kind),
                        label=labels[portion.id],
                        quantity=to_display(portion.quantity, unit),
                        status=PortionStatus(portion.status),
                    )
                    for portion in own
                ],
            )
        )
    if ctx.role == CompanyRole.COOK:
        return [_cook_lot_out(out, row, portions.get(row.lot.id, []), now) for out, row in zip(outs, rows, strict=True)]
    return outs


async def list_lots(
    session: AsyncSession, ctx: TenantContext, query: ListLotsQuery
) -> tuple[list[LotListOut] | list[LotCookListOut], int]:
    now = now_utc()
    rows, total = await repository.list_lots(
        session,
        company_id=ctx.company_id,
        search=query.search,
        status=query.status,
        category_id=query.category_id,
        item_id=query.item_id,
        now=now,
        params=query,
    )
    lot_ids = [row.lot.id for row in rows]
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=lot_ids)
    if ctx.role == CompanyRole.COOK:
        return [LotCookListOut(**_cook_list_fields(row, portions.get(row.lot.id, []), now)) for row in rows], total
    return [LotListOut(**_list_out(row, portions.get(row.lot.id, []), now)) for row in rows], total


async def get_lot_out(
    session: AsyncSession, ctx: TenantContext, lot_id: uuid.UUID
) -> LotOut | LotCookOut:
    rows = await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=[lot_id])
    if not rows:
        raise errors.lot_not_found()
    [out] = await build_lot_outs(session, ctx, rows, now_utc())
    return out


async def get_lot_by_code_out(session: AsyncSession, ctx: TenantContext, code: str) -> LotOut | LotCookOut:
    lot = await repository.get_lot_by_code(session, company_id=ctx.company_id, code=code)
    if lot is None:
        raise errors.lot_not_found()
    return await get_lot_out(session, ctx, lot.id)


async def get_summary(session: AsyncSession, ctx: TenantContext) -> LotsSummaryOut:
    counts = await repository.count_lots_by_status(session, company_id=ctx.company_id, now=now_utc())
    return LotsSummaryOut(
        valid_count=counts["valid"],
        expiring_count=counts["expiring"],
        expired_with_balance_count=counts["expired"],
        unlotted_items_count=await repository.unlotted_items_count(session, company_id=ctx.company_id),
    )


# --- "Descartar lote" (§6.8) ---------------------------------------------------------------------


async def discard_lot(
    session: AsyncSession,
    ctx: SecurityContext,
    lot_id: uuid.UUID,
    payload: DiscardRequest,
    *,
    device_id: uuid.UUID | None = None,
) -> LotOut | LotCookOut:
    """A Perda "Validade vencida" of the whole balance of an expired lot, at the average of the
    moment, allocated only to it (decision 69), with the justification of the person (count decision
    163). Admin and stockist in the app, a cook on the device with the PIN; never automatic.
    device_id: the operational device that discards it (Inventory 22), None from the app."""
    found = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
    if found is None:
        raise errors.lot_not_found()
    # Item first, then the lot: the order of every write of the item (decision 20)
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=found.item_id, for_update=True)
    assert item is not None  # the lot holds its item (cascade)
    lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True)
    assert lot is not None
    status = lot_status(lot, now_utc())
    if status is LotStatus.DEPLETED:
        raise errors.lot_depleted()
    if status is not LotStatus.EXPIRED:
        raise errors.lot_not_expired()

    quantity = lot.balance
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    assert latest is not None and latest.average_cost_after is not None  # a lot with balance has lines
    average = latest.average_cost_after
    unit = Unit(item.unit)
    movement = StockMovement(
        item_id=item.id,
        movement_type=MovementType.WASTE,
        input_quantity=-to_display(quantity, unit),
        input_unit=unit,
        applied_factor=factor_to_base(unit),
        quantity=-quantity,
        total_value=-round_half_up(quantity * average, MONEY_PLACES),
        unit_cost=average,
        average_cost_after=average,
        reason=EXPIRED_LOSS_REASON,
        notes=payload.justification,
    )
    await ledger.append(session, ctx, movement, device_id=device_id)
    await allocate(session, ctx, item, movement, order=AllocationOrder.LOSS, lot=lot)
    # Every label still in the stock is spent
    for portion in await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot.id):
        if portion.status not in (PortionStatus.USED, PortionStatus.REPLACED):
            portion.status = PortionStatus.USED
    await session.commit()
    logger.info(
        "inventory_lot_discarded",
        extra={"company_id": str(ctx.company_id), "lot_id": str(lot.id), "movement_id": str(movement.id), "actor_id": str(ctx.user_id)},
    )
    return await get_lot_out(session, ctx, lot.id)


# --- "Perda do lote" (Inventory 39 §6.3) -----------------------------------------------------------

_IN_STOCK = (PortionStatus.STORED, PortionStatus.LABEL_PENDING)


def _lost_portions(lot: StockLot, portions: list[StockLotPortion], numbers: list[int]) -> list[StockLotPortion]:
    """The labels a loss takes: the chosen ones of a portioned lot, the only one of a whole lot. Each
    one is in stock (stored or waiting for its print, decision 121); nothing else is accepted."""
    by_number = {portion.number: portion for portion in portions}
    if lot.portioning == PortioningKind.PORTIONS:
        if not numbers or len(set(numbers)) != len(numbers) or any(n not in by_number for n in numbers):
            raise errors.lot_loss_portions_invalid()
        chosen = [by_number[number] for number in sorted(numbers)]
    else:
        chosen = [portion for portion in portions if portion.status in _IN_STOCK]
        if numbers or len(chosen) != 1:
            raise errors.lot_loss_portions_invalid()
    if any(portion.status not in _IN_STOCK for portion in chosen):
        raise errors.lot_loss_portions_invalid()
    return chosen


async def register_lot_loss(
    session: AsyncSession,
    ctx: SecurityContext,
    lot_id: uuid.UUID,
    payload: LotLossRequest,
    *,
    device_id: uuid.UUID | None = None,
) -> LotOut | LotCookOut:
    """Count decision 162: the labels lost of a portioned lot, or the whole pot of a whole lot, as one
    `waste` line at the average of the moment and the declared loss linked to it. An expired lot has
    the discard (163). Locks item, then lot, then labels (decision 20); commits, as `discard_lot`."""
    found = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
    if found is None:
        raise errors.lot_not_found()
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=found.item_id, for_update=True)
    assert item is not None  # the lot holds its item (cascade)
    lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True)
    assert lot is not None
    status = lot_status(lot, now_utc())
    if status is LotStatus.DEPLETED:
        raise errors.lot_depleted()
    if status is LotStatus.EXPIRED:
        raise errors.lot_expired_use_discard()

    portions = await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot.id)
    chosen = _lost_portions(lot, portions, payload.portion_numbers)
    whole = lot.portioning != PortioningKind.PORTIONS
    quantity = lot.balance if whole else sum((portion.quantity for portion in chosen), Decimal(0))
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    assert latest is not None and latest.average_cost_after is not None  # a lot with balance has lines
    movement = ledger.waste_line(
        item, quantity, latest.average_cost_after, cause=payload.cause, justification=payload.justification
    )
    await ledger.append(session, ctx, movement, device_id=device_id)
    for portion in chosen:
        part = lot.balance if whole else portion.quantity
        await write_parts(session, ctx, movement, [(lot, -part)], portion_id=portion.id)
        portion.status = PortionStatus.USED
    check_portioned_lot(lot, portions)
    await repository.add_declared_loss(
        session,
        StockDeclaredLoss(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=item.id,
            quantity=quantity,
            input_quantity=to_display(quantity, Unit(item.unit)),
            input_unit=item.unit,
            cause=payload.cause,
            occurred_at=movement.effective_at,
            notes=payload.justification,
            actor_name=ctx.name,
            device_id=str(device_id) if device_id else None,
            movement_id=movement.id,
            lot_id=lot.id,
        ),
    )
    await session.commit()
    logger.info(
        "inventory_lot_loss_registered",
        extra={"company_id": str(ctx.company_id), "lot_id": str(lot.id), "movement_id": str(movement.id), "actor_id": str(ctx.user_id)},
    )
    return await get_lot_out(session, ctx, lot.id)


async def loss_labels_to_restore(
    session: AsyncSession, ctx: SecurityContext, original: StockMovement
) -> list[StockLotPortion]:
    """The labels a loss line took (those its allocations name), locked, to be put back by its
    reversal (Inventory 39 §6.5). A label no longer `used`, or touched by a later line, means the
    loss cannot be undone: `LOSS_REVERSAL_NOT_ALLOWED`. Nothing for a line without labels."""
    allocations = (
        await repository.allocations_of_movements(session, company_id=ctx.company_id, movement_ids=[original.id])
    ).get(original.id, [])
    portion_ids = sorted({a.portion_id for a in allocations if a.portion_id is not None})
    if not portion_ids:
        return []
    lot_ids = sorted({a.lot_id for a in allocations if a.lot_id is not None})
    portions: list[StockLotPortion] = []
    for lot_id in lot_ids:
        locked = await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot_id)
        portions += [portion for portion in locked if portion.id in portion_ids]
    touched = await repository.portions_touched_after(
        session, company_id=ctx.company_id, portion_ids=portion_ids, entry_number=original.entry_number
    )
    if touched or any(portion.status != PortionStatus.USED for portion in portions):
        raise errors.loss_reversal_not_allowed()
    return portions


async def restore_loss_labels(session: AsyncSession, ctx: SecurityContext, portions: list[StockLotPortion]) -> None:
    """The labels of a reversed loss are in the stock again, with the balance the reversal gave back."""
    for portion in portions:
        portion.status = PortionStatus.STORED
    for lot_id in sorted({portion.lot_id for portion in portions}):
        lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
        assert lot is not None
        check_portioned_lot(lot, await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot_id))


# --- public reads for the production module (production decision 93 C) ------------------------


@dataclass(frozen=True, slots=True)
class LotRef:
    id: uuid.UUID
    code: str
    item_id: uuid.UUID
    item_name: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class LotInfo:
    """A lot as a production order shows it. Quantities in the base unit."""

    id: uuid.UUID
    code: str
    item_id: uuid.UUID
    item_name: str
    unit: Unit  # display unit of the item
    produced_at: datetime
    expires_at: datetime
    status: LotStatus
    conservation_mode_name: str
    temperature_range: str
    shelf_life_hours: int
    label_count: int
    balance: Decimal
    limited_by: LotRef | None
    origin_unlotted: bool
    origin_corrected: bool


@dataclass(frozen=True, slots=True)
class ReferenceAllocation:
    """One allocation of a ledger line written for a document; lot None = "Sem lote"."""

    item_id: uuid.UUID
    movement_type: str
    lot: LotRef | None
    quantity: Decimal  # base unit, positive


def _lot_ref(row: repository.LotRow) -> LotRef:
    return LotRef(id=row.lot.id, code=row.lot.code, item_id=row.item.id, item_name=row.item.name, expires_at=row.lot.expires_at)


async def get_lots(
    session: AsyncSession, ctx: TenantContext, lot_ids: list[uuid.UUID]
) -> dict[uuid.UUID, LotInfo]:
    """Lots of the context's company by id; unknown ids and other companies' are left out."""
    rows = await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=list(set(lot_ids)))
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=[row.lot.id for row in rows])
    limited = {
        row.lot.id: _lot_ref(row)
        for row in await repository.get_lot_rows(
            session, company_id=ctx.company_id, lot_ids=list({row.lot.limited_by_lot_id for row in rows if row.lot.limited_by_lot_id})
        )
    }
    now = now_utc()
    result = {}
    for row in rows:
        lot = row.lot
        ref = limited.get(lot.limited_by_lot_id) if lot.limited_by_lot_id else None
        result[lot.id] = LotInfo(
            id=lot.id,
            code=lot.code,
            item_id=row.item.id,
            item_name=row.item.name,
            unit=Unit(row.item.unit),
            produced_at=lot.produced_at,
            expires_at=lot.expires_at,
            status=lot_status(lot, now),
            conservation_mode_name=lot.conservation_mode_name,
            temperature_range=lot.temperature_range,
            shelf_life_hours=lot.shelf_life_hours,
            label_count=label_count(portions.get(lot.id, [])),
            balance=lot.balance,
            limited_by=ref,
            origin_unlotted=lot.origin_unlotted,
            origin_corrected=lot.origin_corrected,
        )
    return result


async def get_reference_allocations(
    session: AsyncSession, ctx: TenantContext, reference_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ReferenceAllocation]]:
    """Allocations of the lines written for each document, in ledger order (raw items have none)."""
    pairs = await repository.reference_allocations(session, company_id=ctx.company_id, reference_ids=reference_ids)
    lot_ids = list({allocation.lot_id for _, allocation in pairs if allocation.lot_id})
    refs = {row.lot.id: _lot_ref(row) for row in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=lot_ids)}
    result: dict[uuid.UUID, list[ReferenceAllocation]] = {}
    for movement, allocation in pairs:
        result.setdefault(movement.reference_id, []).append(
            ReferenceAllocation(
                item_id=movement.item_id,
                movement_type=movement.movement_type,
                lot=refs.get(allocation.lot_id) if allocation.lot_id else None,
                quantity=abs(allocation.quantity),
            )
        )
    return result


async def list_lots_to_use(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID], *, limit: int = 3
) -> dict[uuid.UUID, list[LotRef]]:
    """The lots to use first of each item (decision 89), without any quantity; every item asked gets
    an entry."""
    ids = list(set(item_ids))
    result: dict[uuid.UUID, list[LotRef]] = {item_id: [] for item_id in ids}
    chosen = []
    for lot in await repository.valid_lots_of_items(session, company_id=ctx.company_id, item_ids=ids, now=now_utc()):
        own = [other for other in chosen if other.item_id == lot.item_id]
        if len(own) < limit:
            chosen.append(lot)
    rows = {row.lot.id: row for row in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=[lot.id for lot in chosen])}
    for lot in chosen:
        result[lot.item_id].append(_lot_ref(rows[lot.id]))
    return result
