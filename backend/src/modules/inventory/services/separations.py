"""Separation of semi-prepared stock (Inventory 18; production decisions 59 to 64, 69, 73, 80, 93 D).

The balance of each lot (and of "Sem lote") has a stored part and a separated part. Separating
and returning write no ledger line: the item balance does not change (D1). Every write locks
the item first, then the lot and its portions, so it runs in series with the movements and the
completion of the orders (decision 20 of the inventory).
"""

import logging
import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import EXPIRED_LOSS_REASON, MONEY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    LotPortionKind,
    MovementType,
    PortioningKind,
    PortionStatus,
    SeparationStatus,
    StockLot,
    StockLotPortion,
    StockMovement,
    StockSeparation,
)
from src.modules.inventory.schemas.items import ItemKind, Unit
from src.modules.inventory.schemas.lots import LotItemOut, LotRefOut, LotStatus
from src.modules.inventory.schemas.separations import (
    ExpiredLossRequest,
    ListSeparationsQuery,
    ReturnRequest,
    ReturnResultOut,
    SeparateRequest,
    SeparationEntryOut,
    SeparationGroupOut,
    SeparationResultOut,
    SeparationsSummaryOut,
)
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.lots import LotAllocationInfo, close_separation
from src.modules.inventory.thresholds import load_thresholds
from src.modules.inventory.units import factor_to_base, to_base, to_display
from src.modules.inventory.valuation import round_half_up

logger = logging.getLogger(__name__)

_ZERO = Decimal(0)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _base(quantity: Decimal, item: InventoryItem) -> Decimal:
    return to_base(quantity, factor_to_base(Unit(item.unit)))


async def _lock_item(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> InventoryItem:
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
    if item is None:
        raise errors.item_not_found()
    if item.kind != ItemKind.SEMI_PREPARED:
        raise errors.item_not_semi_prepared()
    return item


async def _lock_lot(session: AsyncSession, ctx: SecurityContext, lot_id: uuid.UUID) -> tuple[InventoryItem, StockLot]:
    found = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
    if found is None:
        raise errors.lot_not_found()
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=found.item_id, for_update=True)
    lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True)
    assert item is not None and lot is not None
    return item, lot


async def _lot_separated(session: AsyncSession, ctx: SecurityContext, lot: StockLot) -> Decimal:
    return (await repository.separated_by_lot(session, company_id=ctx.company_id, lot_ids=[lot.id])).get(lot.id, _ZERO)


async def _unlotted_stored(session: AsyncSession, ctx: SecurityContext, item: InventoryItem) -> Decimal:
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    balance = latest.balance_after if latest else _ZERO
    figures = (
        await repository.lot_figures_by_item(session, company_id=ctx.company_id, item_ids=[item.id], now=lots.now_utc())
    ).get(item.id)
    separated = (
        await repository.separated_figures(session, company_id=ctx.company_id, item_ids=[item.id], now=lots.now_utc())
    ).get(item.id)
    return balance - (figures.lotted if figures else _ZERO) - (separated.unlotted if separated else _ZERO)


def _new_separation(ctx: SecurityContext, item: InventoryItem, lot: StockLot | None, portion, quantity: Decimal) -> StockSeparation:
    return StockSeparation(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        item_id=item.id,
        lot_id=lot.id if lot else None,
        portion_id=portion.id if portion else None,
        quantity=quantity,
        remaining=quantity,
        status=SeparationStatus.ACTIVE,
        created_by_name=ctx.name,
    )


def _current_label(portions: list[StockLotPortion]) -> StockLotPortion | None:
    """The label on the pot of a whole lot: the one neither replaced nor used (93 D)."""
    live = [p for p in portions if p.status not in (PortionStatus.REPLACED, PortionStatus.USED)]
    return live[-1] if live else None


# --- separate (§6.4) -----------------------------------------------------------------------------


async def _check_portion(session: AsyncSession, ctx: SecurityContext, lot: StockLot, portion: StockLotPortion, labels: dict) -> None:
    match portion.status:
        case PortionStatus.SEPARATED:
            last = (await repository.last_separation_of_portions(session, company_id=ctx.company_id, portion_ids=[portion.id])).get(portion.id)
            raise errors.portion_already_separated(
                labels[portion.id], last.created_by_name if last else "", last.created_at.isoformat() if last else ""
            )
        case PortionStatus.USED:
            raise errors.portion_used()
        case PortionStatus.REPLACED:
            raise errors.portion_replaced()
        case PortionStatus.LABEL_PENDING:
            raise errors.portion_label_pending()


async def separate(session: AsyncSession, ctx: SecurityContext, payload: SeparateRequest) -> SeparationResultOut:
    """Portions of a lot (each QR reading is one call, V1), a quantity of a whole lot, or a
    quantity of "Sem lote" without QR (decision 63)."""
    if payload.item_id is not None:
        item = await _lock_item(session, ctx, payload.item_id)
        quantity = _base(payload.quantity, item)
        stored = await _unlotted_stored(session, ctx, item)
        if quantity > stored:
            raise errors.insufficient_stored_stock(to_display(max(stored, _ZERO), Unit(item.unit)), Unit(item.unit), in_lot=False)
        rows = [_new_separation(ctx, item, None, None, quantity)]
        lot = None
    else:
        item, lot = await _lock_lot(session, ctx, payload.lot_id)
        status = await lots.current_lot_status(session, ctx.company_id, lot)
        if status is LotStatus.DEPLETED:
            raise errors.lot_depleted()
        if status is LotStatus.EXPIRED:
            raise errors.lot_expired()
        stored = lot.balance - await _lot_separated(session, ctx, lot)
        portions = await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot.id)
        labels = lots.portion_labels(lot, portions)
        unit = Unit(item.unit)
        rows = []
        if payload.portion_numbers is not None:
            by_number = {portion.number: portion for portion in portions}
            chosen = []
            for number in payload.portion_numbers:
                portion = by_number.get(number)
                if portion is None:
                    raise errors.portion_not_found()
                await _check_portion(session, ctx, lot, portion, labels)
                chosen.append(portion)
            # The label of a whole lot (or of its leftover) stands for everything stored in the pot
            amounts = [stored if portion.kind in (LotPortionKind.WHOLE,) or lot.portioning == PortioningKind.WHOLE else portion.quantity for portion in chosen]
            if sum(amounts, _ZERO) > stored or any(amount <= 0 for amount in amounts):
                raise errors.insufficient_stored_stock(to_display(max(stored, _ZERO), unit), unit)
            for portion, amount in zip(chosen, amounts, strict=True):
                rows.append(_new_separation(ctx, item, lot, portion, amount))
                portion.status = PortionStatus.SEPARATED
        else:
            if lot.portioning == PortioningKind.PORTIONS:
                raise errors.portions_required()
            quantity = _base(payload.quantity, item)
            if quantity > stored:
                raise errors.insufficient_stored_stock(to_display(max(stored, _ZERO), unit), unit)
            label = _current_label(portions)
            if label is not None and label.status == PortionStatus.LABEL_PENDING:
                raise errors.portion_label_pending()
            rows.append(_new_separation(ctx, item, lot, label, quantity))
            if label is not None:
                label.status = PortionStatus.SEPARATED  # several separations by quantity (93 D)
    await repository.add_separations(session, rows)
    await session.commit()
    _log("inventory_stock_separated", ctx, item_id=str(item.id), separations=len(rows))
    figures = (
        await repository.separated_figures(session, company_id=ctx.company_id, item_ids=[item.id], now=lots.now_utc())
    ).get(item.id)
    return SeparationResultOut(
        separation_ids=[row.id for row in rows],
        lot=await lots.get_lot_out(session, ctx, lot.id) if lot else None,
        item_separated_quantity=to_display(figures.total if figures else _ZERO, Unit(item.unit)),
    )


# --- return (§6.5; decision 80) --------------------------------------------------------------------


def _leftover(ctx: SecurityContext, lot: StockLot, parent: StockLotPortion, quantity: Decimal, number: int) -> StockLotPortion:
    return StockLotPortion(
        company_id=ctx.company_id,
        lot_id=lot.id,
        number=number,
        kind=LotPortionKind.LEFTOVER,
        quantity=quantity,
        status=PortionStatus.LABEL_PENDING,
        parent_id=parent.id,
    )


async def return_separated(session: AsyncSession, ctx: SecurityContext, payload: ReturnRequest) -> ReturnResultOut:
    if payload.item_id is not None:
        return await _return_unlotted(session, ctx, payload.item_id, payload.quantity)

    item, lot = await _lock_lot(session, ctx, payload.lot_id)
    unit = Unit(item.unit)
    if await lots.current_lot_status(session, ctx.company_id, lot) is LotStatus.EXPIRED:
        raise errors.separated_expired_not_returnable()
    separations = await repository.active_separations(session, company_id=ctx.company_id, lot_id=lot.id, for_update=True)
    if not separations:
        raise errors.nothing_separated()
    portions = await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot.id)
    by_id = {portion.id: portion for portion in portions}
    of_portion: dict[uuid.UUID, list[StockSeparation]] = {}
    for separation in separations:
        of_portion.setdefault(separation.portion_id, []).append(separation)

    declared = {item_return.portion_id: item_return for item_return in payload.portions}
    for portion_id in declared:
        if portion_id not in by_id or portion_id not in of_portion:
            raise errors.portion_not_found()
    consumed = any(separation.remaining < separation.quantity for separation in separations)
    expected = sum((s.remaining for pid in declared for s in of_portion[pid]), _ZERO)
    returned = _ZERO
    for portion_id, item_return in declared.items():
        if item_return.outcome == "intact":
            returned += sum((s.quantity for s in of_portion[portion_id]), _ZERO)
        elif item_return.outcome == "partial":
            returned += _base(item_return.quantity, item)
    total_separated = sum((s.remaining for s in separations), _ZERO)
    # After a consumption the PVPS does not know which pot was used: the whole lot is declared (D2)
    if (consumed and set(declared) != set(of_portion)) or returned != expected:
        raise errors.return_total_mismatch(to_display(returned, unit), to_display(total_separated if consumed else expected, unit), unit)

    stored_before = lot.balance - total_separated
    next_number = max((portion.number for portion in portions), default=0) + 1
    leftovers = []
    for portion_id, item_return in declared.items():
        portion = by_id[portion_id]
        for separation in of_portion[portion_id]:
            close_separation(separation, SeparationStatus.RETURNED)
        if item_return.outcome == "intact":
            portion.status = PortionStatus.STORED
        elif item_return.outcome == "used":
            portion.status = PortionStatus.USED
        else:
            # The leftover is a new label of the same lot, same dates (decision 80). On a whole lot
            # it also holds what was never separated from that pot (93 D)
            quantity = _base(item_return.quantity, item)
            if lot.portioning == PortioningKind.WHOLE:
                quantity += stored_before
            portion.status = PortionStatus.REPLACED
            leftover = _leftover(ctx, lot, portion, quantity, next_number)
            next_number += 1
            leftovers.append(leftover)
    session.add_all(leftovers)
    await session.flush()
    await session.commit()
    _log("inventory_separated_returned", ctx, lot_id=str(lot.id), portions=len(declared), leftovers=len(leftovers))
    out = await lots.get_lot_out(session, ctx, lot.id)
    leftover_ids = {leftover.id for leftover in leftovers}
    return ReturnResultOut(lot=out, leftovers=[portion for portion in out.portions if portion.id in leftover_ids])


async def _return_unlotted(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, quantity: Decimal) -> ReturnResultOut:
    """"Sem lote" comes back only as a quantity, without a label (decision 80)."""
    item = await _lock_item(session, ctx, item_id)
    unit = Unit(item.unit)
    separations = await repository.active_separations(session, company_id=ctx.company_id, unlotted_of=item.id, for_update=True)
    separated = sum((s.remaining for s in separations), _ZERO)
    left = _base(quantity, item)
    if not separations:
        raise errors.nothing_separated()
    if left > separated:
        raise errors.return_total_mismatch(to_display(left, unit), to_display(separated, unit), unit)
    for separation in reversed(separations):  # the latest separations go back first
        if left == 0:
            break
        take = min(left, separation.remaining)
        separation.remaining -= take
        left -= take
        if separation.remaining == 0:
            close_separation(separation, SeparationStatus.RETURNED)
    await session.flush()
    await session.commit()
    _log("inventory_separated_returned", ctx, item_id=str(item.id), portions=0, leftovers=0)
    return ReturnResultOut(lot=None, leftovers=[])


# --- expired loss (§6.7; decision 64) ------------------------------------------------------------


async def register_expired_loss(
    session: AsyncSession, ctx: SecurityContext, payload: ExpiredLossRequest, *, device_id: uuid.UUID | None = None
):
    """A Perda "Validade vencida" of the separated part of an expired lot, never automatic; the
    only Perda a cook may register (decision 64). device_id: the operational device (Inventory 22)."""
    item, lot = await _lock_lot(session, ctx, payload.lot_id)
    status = await lots.current_lot_status(session, ctx.company_id, lot)
    if status is LotStatus.DEPLETED:
        raise errors.lot_depleted()
    if status is not LotStatus.EXPIRED:
        raise errors.separated_not_expired()
    separations = await repository.active_separations(session, company_id=ctx.company_id, lot_id=lot.id, for_update=True)
    quantity = sum((s.remaining for s in separations), _ZERO)
    if quantity == 0:
        raise errors.nothing_separated()

    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    assert latest is not None and latest.average_cost_after is not None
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
    )
    await ledger.append(session, ctx, movement, device_id=device_id)
    await lots.write_parts(session, ctx, movement, [(lot, -quantity)])
    for separation in separations:
        close_separation(separation, SeparationStatus.LOST)
    await lots.mark_separated_portions(session, ctx, lot, PortionStatus.USED)
    await session.commit()
    _log("inventory_separated_expired_lost", ctx, lot_id=str(lot.id), movement_id=str(movement.id))
    return await lots.get_lot_out(session, ctx, lot.id)


# --- reading (§4) --------------------------------------------------------------------------------


def portions_label(lot: StockLot, portions: list[StockLotPortion], labels: dict[uuid.UUID, str]) -> str | None:
    """"Porções 1 e 2 de 4", "Porção 3 de 5", "Restante"; None when nothing is listed."""
    if not portions:
        return None
    if all(p.kind == LotPortionKind.PORTION for p in portions):
        numbers = [str(p.number) for p in sorted(portions, key=lambda p: p.number)]
        if len(numbers) == 1:
            return f"Porção {numbers[0]} de {lot.portion_count}"
        return f"Porções {', '.join(numbers[:-1])} e {numbers[-1]} de {lot.portion_count}"
    texts = [labels[p.id] for p in sorted(portions, key=lambda p: p.number)]
    return texts[0] if len(texts) == 1 else f"{', '.join(texts[:-1])} e {texts[-1]}"


@dataclass(frozen=True, slots=True)
class _Entry:
    lot: StockLot | None
    status: LotStatus | None
    quantity: Decimal  # base
    separations: list[StockSeparation]
    portions_label: str | None


async def _entries(
    session: AsyncSession, ctx: TenantContext, item_ids: list[uuid.UUID], now: datetime
) -> dict[uuid.UUID, list[_Entry]]:
    """Separated entries per item in PVPS order: "Sem lote" first, then the lots by expiry."""
    separations = await repository.active_separations(session, company_id=ctx.company_id, item_ids=item_ids)
    lot_ids = list({s.lot_id for s in separations if s.lot_id})
    lot_by_id = {lot.id: lot for lot in await repository.get_lots_by_ids(session, company_id=ctx.company_id, lot_ids=lot_ids)}
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=lot_ids)
    expiring_soon = (await load_thresholds(session, ctx.company_id)).expiring_soon
    grouped: dict[tuple[uuid.UUID, uuid.UUID | None], list[StockSeparation]] = {}
    for separation in separations:
        grouped.setdefault((separation.item_id, separation.lot_id), []).append(separation)
    result: dict[uuid.UUID, list[_Entry]] = {}
    for (item_id, lot_id), rows in grouped.items():
        lot = lot_by_id.get(lot_id) if lot_id else None
        label = None
        if lot is not None:
            own = portions.get(lot.id, [])
            labels = lots.portion_labels(lot, own)
            separated_ids = {s.portion_id for s in rows if s.portion_id}
            listed = [p for p in own if p.id in separated_ids]
            label = portions_label(lot, listed, labels) if lot.portioning == PortioningKind.PORTIONS or any(
                p.kind == LotPortionKind.LEFTOVER for p in listed
            ) else None
        result.setdefault(item_id, []).append(
            _Entry(
                lot=lot,
                status=lots.lot_status(lot, now, expiring_soon) if lot else None,
                quantity=sum((s.remaining for s in rows), _ZERO),
                separations=rows,
                portions_label=label,
            )
        )
    for entries in result.values():
        entries.sort(key=lambda e: (e.lot is not None, e.lot.expires_at if e.lot else now, e.lot.produced_at if e.lot else now, e.lot.code if e.lot else ""))
    return result


def _entry_out(entry: _Entry, unit: Unit, item_name: str, use_first: bool) -> SeparationEntryOut:
    oldest = min(entry.separations, key=lambda s: s.created_at)
    return SeparationEntryOut(
        lot=LotRefOut(id=entry.lot.id, code=entry.lot.code, item_name=item_name, expires_at=entry.lot.expires_at) if entry.lot else None,
        portions_label=entry.portions_label,
        quantity=to_display(entry.quantity, unit),
        status=entry.status,
        use_first=use_first,
        separated_at=oldest.created_at,
        created_by_name=oldest.created_by_name,
    )


async def _groups(session: AsyncSession, ctx: TenantContext, search: str | None) -> list[SeparationGroupOut]:
    now = lots.now_utc()
    rows = await repository.separation_item_ids(session, company_id=ctx.company_id, search=search)
    item_ids = [item.id for item, _ in rows]
    entries = await _entries(session, ctx, item_ids, now)
    reservations = await repository.active_reservations_by_item(session, company_id=ctx.company_id, item_ids=item_ids)
    groups = []
    for item, category in rows:
        unit = Unit(item.unit)
        own = entries.get(item.id, [])
        valid = sum((e.quantity for e in own if e.status is not LotStatus.EXPIRED), _ZERO)
        held = reservations.get(item.id, [])
        requested = sum((r.quantity for r in held), _ZERO)
        first = next((index for index, e in enumerate(own) if e.status is not LotStatus.EXPIRED), None)
        groups.append(
            SeparationGroupOut(
                item=LotItemOut(id=item.id, name=item.name, category_name=category.name, unit=unit),
                separated_valid=to_display(valid, unit),
                requested=to_display(requested, unit),
                requested_by=[r.reference_code for r in held],
                missing=to_display(max(requested - valid, _ZERO), unit),
                entries=[_entry_out(e, unit, item.name, index == first) for index, e in enumerate(own)],
            )
        )
    return groups


def _matches(group: SeparationGroupOut, status: str | None) -> bool:
    if status is None:
        return True
    if status == "unlotted":
        return any(entry.lot is None for entry in group.entries)
    return any(entry.status == status for entry in group.entries)


async def list_separations(
    session: AsyncSession, ctx: TenantContext, query: ListSeparationsQuery
) -> tuple[list[SeparationGroupOut], int]:
    """One group per semi-prepared item with something separated or requested by a pending
    order (V2). Paged by item after the status filter (few items per company)."""
    groups = [g for g in await _groups(session, ctx, query.search) if _matches(g, query.status)]
    return groups[query.offset : query.offset + query.page_size], len(groups)


async def get_summary(session: AsyncSession, ctx: TenantContext) -> SeparationsSummaryOut:
    groups = await _groups(session, ctx, None)
    return SeparationsSummaryOut(
        items_count=sum(1 for g in groups if g.entries),
        short_items_count=sum(1 for g in groups if g.missing > 0),
        expired_count=sum(1 for g in groups for e in g.entries if e.status is LotStatus.EXPIRED),
    )


# --- contract for the production (§6.8) -----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SeparationCoverage:
    item_id: uuid.UUID
    separated_valid: Decimal  # base unit
    separated_expired: Decimal
    entries: list[LotAllocationInfo]  # valid separated entries in the order an order consumes them (V3)


@dataclass(frozen=True, slots=True)
class SeparationSuggestion:
    item_id: uuid.UUID
    lot: LotAllocationInfo | None  # first stored valid lot by PVPS ("Leia primeiro"); quantity = stored


async def get_separation_coverage(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, SeparationCoverage]:
    """Every requested item gets an entry (zero when nothing is separated). No lock."""
    ids = list(set(item_ids))
    now = lots.now_utc()
    entries = await _entries(session, ctx, ids, now)
    result = {}
    for item_id in ids:
        own = entries.get(item_id, [])
        valid = [e for e in own if e.status is not LotStatus.EXPIRED]
        result[item_id] = SeparationCoverage(
            item_id=item_id,
            separated_valid=sum((e.quantity for e in valid), _ZERO),
            separated_expired=sum((e.quantity for e in own if e.status is LotStatus.EXPIRED), _ZERO),
            entries=[
                LotAllocationInfo(
                    lot_id=e.lot.id if e.lot else None,
                    code=e.lot.code if e.lot else None,
                    expires_at=e.lot.expires_at if e.lot else None,
                    quantity=e.quantity,
                    portions_label=e.portions_label,
                )
                for e in valid
            ],
        )
    return result


async def suggest_lots_to_separate(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, SeparationSuggestion]:
    """The first valid lot with stored stock of each item, by PVPS (decision 60)."""
    now = lots.now_utc()
    result = {}
    for item_id in set(item_ids):
        candidates = await repository.lots_with_balance(session, company_id=ctx.company_id, item_id=item_id)
        separated = await repository.separated_by_lot(session, company_id=ctx.company_id, lot_ids=[lot.id for lot in candidates])
        suggestion = None
        for lot in candidates:
            stored = lot.balance - separated.get(lot.id, _ZERO)
            if lot.expires_at > now and stored > 0:
                suggestion = LotAllocationInfo(lot_id=lot.id, code=lot.code, expires_at=lot.expires_at, quantity=stored)
                break
        result[item_id] = SeparationSuggestion(item_id=item_id, lot=suggestion)
    return result

