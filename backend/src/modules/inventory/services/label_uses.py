"""Reading, returning and labelling the leftover of a label (Inventory 30; count decisions 83, 94 to
100, 120, 121, 123 to 125, 139 and 140).

A reading takes the label out of the stock at once; a return or a labelled leftover puts it back, at
the average cost of the moment. Both stay in the history, with their authors. Every write locks the
item, then the lot, then its labels, as the other writes of the module. The functions named after
the contract (use_label) never commit; the ones the routes and the device call do.
"""

import logging
import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.core.errors import AppError
from src.core.schemas import PaginationParams
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.public import CompanyRole, SecurityContext, verify_user_password
from src.modules.inventory import errors
from src.modules.inventory.constants import LABEL_RETURN_HOURS, LABEL_USES_SHOWN, MONEY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    LabelReturnKind,
    LotPortionKind,
    MovementType,
    PortioningKind,
    PortionStatus,
    StockLabelReturn,
    StockLabelUse,
    StockLot,
    StockLotPortion,
    StockMovement,
    StockOrigin,
)
from src.modules.inventory.schemas.items import BaseUnit, Unit
from src.modules.inventory.schemas.label_uses import (
    LabelInfoOut,
    LabelLeftoverOut,
    LabelLeftoverRequest,
    LabelQuery,
    LabelReturnEntryOut,
    LabelReturnOut,
    LabelReturnRequest,
    LabelUseOut,
    LabelUseRequest,
)
from src.modules.inventory.schemas.lots import LotItemOut, LotPortionOut, LotRefOut, LotStatus
from src.modules.inventory.schemas.movements import MovementReferenceOut
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.reservations import StockReference
from src.modules.inventory.units import factor_to_base, is_exact_in_base, to_base, to_display
from src.modules.inventory.valuation import round_half_up

logger = logging.getLogger(__name__)

_ZERO = Decimal(0)


def label_code(lot: StockLot, portion: StockLotPortion) -> str:
    """What a person types instead of reading the QR (D2): the lot and the number of the label."""
    return f"{lot.code}-{portion.number}"


def _ref(lot: StockLot, item: InventoryItem) -> LotRefOut:
    return LotRefOut(id=lot.id, code=lot.code, item_name=item.name, expires_at=lot.expires_at)


# --- locks ---------------------------------------------------------------------------------------


@dataclass(slots=True)
class _Locked:
    item: InventoryItem
    lot: StockLot
    portions: list[StockLotPortion]

    def by_number(self, number: int) -> StockLotPortion:
        for portion in self.portions:
            if portion.number == number:
                return portion
        raise errors.portion_not_found()

    def by_id(self, portion_id: uuid.UUID) -> StockLotPortion:
        return next(portion for portion in self.portions if portion.id == portion_id)

    @property
    def is_whole(self) -> bool:
        return self.lot.portioning == PortioningKind.WHOLE


async def _lock(session: AsyncSession, ctx: SecurityContext, lot_id: uuid.UUID) -> _Locked:
    found = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
    if found is None:
        raise errors.lot_not_found()
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=found.item_id, for_update=True)
    lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True)
    portions = await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot_id)
    assert item is not None and lot is not None
    return _Locked(item, lot, portions)


async def _separated(session: AsyncSession, ctx: TenantContext, lot: StockLot) -> Decimal:
    """What the old separation still holds of the lot (until Inventory 31)."""
    return (await repository.separated_by_lot(session, company_id=ctx.company_id, lot_ids=[lot.id])).get(lot.id, _ZERO)


def _used_error(label: str, last: StockLabelUse | None, open_last: bool) -> AppError:
    if last is None or not open_last:
        return errors.label_gone()
    return errors.label_already_used(
        label, use_id=str(last.id), by=last.actor_name, at_iso=last.created_at.isoformat()
    )


def _use_refusal(
    lot: StockLot, portion: StockLotPortion, label: str, last: StockLabelUse | None, open_last: bool
) -> AppError | None:
    """Why this label cannot be read now; None when it can (decision 97). `open_last`: the last
    reading still has something to return (else the label left by a discard or a count)."""
    match portion.status:
        case PortionStatus.USED:
            return _used_error(label, last, open_last)
        case PortionStatus.REPLACED:
            return errors.portion_replaced()
        case PortionStatus.LABEL_PENDING:
            return errors.portion_label_pending()
        case PortionStatus.SEPARATED if lot.portioning == PortioningKind.PORTIONS:
            return errors.portion_already_separated(label, "", "")
    if lot.balance == 0:
        return _used_error(label, last, open_last)
    if lots.lot_status(lot, lots.now_utc()) is LotStatus.EXPIRED:
        return errors.label_lot_expired()
    return None


async def _last_use(
    session: AsyncSession, ctx: TenantContext, portion_id: uuid.UUID
) -> tuple[StockLabelUse | None, bool]:
    """The last reading of a label and whether it still has something to return."""
    last = await repository.last_use_of_portion(session, company_id=ctx.company_id, portion_id=portion_id)
    if last is None:
        return None, False
    returns = await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[last.id])
    return last, last.quantity > sum((entry.quantity for entry in returns), _ZERO)


def _whole_quantity(quantity: Decimal, item: InventoryItem) -> Decimal:
    base = to_base(quantity, factor_to_base(Unit(item.unit)))
    if not is_exact_in_base(base, BaseUnit(item.base_unit)):
        raise errors.label_quantity_invalid()
    return base


async def _append(
    session: AsyncSession,
    ctx: SecurityContext,
    locked: _Locked,
    portion: StockLotPortion,
    *,
    movement_type: MovementType,
    quantity: Decimal,
    reference: StockReference | None,
    device_id: uuid.UUID | None,
    reason: str | None = None,
) -> StockMovement:
    """The ledger line of a reading or a return, all on the lot of the label, at the average cost of
    the moment, which does not change (decision 83; agreement C23)."""
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=locked.item.id)
    if latest is None or latest.average_cost_after is None:
        raise InventoryContractError("a lot always has an average cost")
    average = latest.average_cost_after
    unit = Unit(locked.item.unit)
    movement = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=locked.item.id,
            movement_type=movement_type,
            input_quantity=to_display(quantity, unit),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=quantity,
            total_value=round_half_up(quantity * average, MONEY_PLACES),
            unit_cost=average,
            average_cost_after=average,
            reason=reason,
            origin=reference.origin if reference else None,
            reference_id=reference.id if reference else None,
            reference_code=reference.code if reference else None,
        ),
        device_id=device_id,
    )
    await lots.write_parts(
        session,
        ctx,
        movement,
        [(locked.lot, quantity)],
        portion_id=None if locked.is_whole else portion.id,
    )
    return movement


# --- read (§6.3) ---------------------------------------------------------------------------------


async def _correction(
    session: AsyncSession, ctx: SecurityContext, locked: _Locked, use_id: uuid.UUID
) -> tuple[StockLabelUse, bool]:
    """The corrected reading and whether the admin must be warned: the right label expires before the
    lot of the order, whose printed period would be longer than the safe one (decisions 125 and 140)."""
    corrected = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id)
    if corrected is None or corrected.item_id != locked.item.id or corrected.reference_id is None:
        raise errors.label_correction_invalid()
    returns = await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[corrected.id])
    if not any(entry.kind == LabelReturnKind.RETURN for entry in returns):
        raise errors.label_correction_invalid()
    made = await repository.lot_of_reference(
        session, company_id=ctx.company_id, reference_id=corrected.reference_id
    )
    return corrected, made is not None and locked.lot.expires_at < made.expires_at


async def use_label(
    session: AsyncSession,
    ctx: SecurityContext,
    payload: LabelUseRequest,
    *,
    reference: StockReference | None = None,
    device_id: uuid.UUID | None = None,
) -> LabelUseOut:
    """One reading, one write-off (count decisions 83, 94, 97 and 120). Inside an order the line is a
    production_use with its reference. Inactive items are read too (D5). Never commits."""
    locked = await _lock(session, ctx, payload.lot_id)
    portion = locked.by_number(payload.portion_number)
    label = lots.portion_labels(locked.lot, locked.portions)[portion.id]
    refusal = _use_refusal(locked.lot, portion, label, *await _last_use(session, ctx, portion.id))
    if refusal is not None:
        raise refusal
    if locked.is_whole:
        if payload.quantity is None:
            raise errors.label_quantity_required()
        quantity = _whole_quantity(payload.quantity, locked.item)
        # The refusal never says what is left (decision 122)
        if quantity > locked.lot.balance - await _separated(session, ctx, locked.lot):
            raise errors.label_quantity_exceeds_lot()
    else:
        if payload.quantity is not None:
            raise errors.label_quantity_not_allowed()
        quantity = portion.quantity
    corrected, alert = None, False
    if payload.corrects_use_id is not None:
        corrected, alert = await _correction(session, ctx, locked, payload.corrects_use_id)

    movement = await _append(
        session,
        ctx,
        locked,
        portion,
        movement_type=MovementType.PRODUCTION_USE if reference else MovementType.LABEL_USE,
        quantity=-quantity,
        reference=reference,
        device_id=device_id,
    )
    if not locked.is_whole or locked.lot.balance == 0:
        portion.status = PortionStatus.USED
    lots.check_portioned_lot(locked.lot, locked.portions)
    use = await repository.add_label_use(
        session,
        StockLabelUse(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            item_id=locked.item.id,
            lot_id=locked.lot.id,
            portion_id=portion.id,
            movement_id=movement.id,
            quantity=quantity,
            actor_name=ctx.name,
            device_id=str(device_id) if device_id else None,
            reference_id=reference.id if reference else None,
            reference_code=reference.code if reference else None,
            corrects_use_id=corrected.id if corrected else None,
            expiry_alert=alert,
        ),
    )
    # No quantities in the log
    logger.info(
        "inventory_label_used",
        extra={
            "company_id": str(ctx.company_id),
            "lot_id": str(locked.lot.id),
            "use_id": str(use.id),
            "actor_id": str(ctx.user_id),
        },
    )
    [out] = await build_use_outs(session, ctx, [use])
    return out


async def register_label_use(
    session: AsyncSession, ctx: SecurityContext, payload: LabelUseRequest, *, device_id: uuid.UUID | None = None
) -> LabelUseOut:
    out = await use_label(session, ctx, payload, device_id=device_id)
    await session.commit()
    return out


# --- return (§6.4) -------------------------------------------------------------------------------


def _is_late(use: StockLabelUse, now: datetime) -> bool:
    return now - use.created_at > timedelta(hours=LABEL_RETURN_HOURS)


def _return_refusal(
    use: StockLabelUse,
    lot: StockLot,
    item: InventoryItem,
    portion: StockLotPortion,
    returns: list[StockLabelReturn],
    last_use_id: uuid.UUID | None,
    now: datetime,
) -> AppError | None:
    """The refusals that hold for everyone, admins included, in the order of §6.4."""
    if lots.lot_status(lot, now) is LotStatus.EXPIRED or lot.expires_at <= now:
        return errors.label_lot_expired()
    remaining = use.quantity - sum((entry.quantity for entry in returns), _ZERO)
    if remaining <= 0 or any(entry.kind == LabelReturnKind.LEFTOVER for entry in returns):
        return errors.label_return_not_allowed()
    if lot.portioning == PortioningKind.PORTIONS and (portion.status != PortionStatus.USED or last_use_id != use.id):
        return errors.label_return_not_allowed()
    if item.last_counted_at is not None and use.created_at < item.last_counted_at:
        return errors.label_return_counted()
    return None


async def _password_ok(session: AsyncSession, ctx: SecurityContext, password: str) -> bool:
    return 1 <= len(password) <= PASSWORD_MAX_LENGTH and await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=password
    )


async def return_label(
    session: AsyncSession,
    ctx: SecurityContext,
    use_id: uuid.UUID,
    payload: LabelReturnRequest,
    *,
    device_id: uuid.UUID | None = None,
    commit: bool = True,
) -> LabelReturnOut:
    """Any cook or user within the time limit; after it, only the admin, with the password and a
    justification (decisions 123 to 125 and 139). commit=False leaves the transaction to the caller
    (the batch of the device, Operational 09)."""
    found = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id)
    if found is None:
        raise errors.label_use_not_found()
    confirmed = False
    if ctx.role == CompanyRole.ADMIN and payload.password is not None and payload.justification is not None:
        # Before the locks: Argon2 is slow and must not hold the item
        if not await _password_ok(session, ctx, payload.password):
            raise errors.invalid_password()
        confirmed = True
    locked = await _lock(session, ctx, found.lot_id)
    use = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id, for_update=True)
    assert use is not None
    portion = locked.by_id(use.portion_id)
    returns = await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[use.id])
    last = await repository.last_use_of_portion(session, company_id=ctx.company_id, portion_id=portion.id)
    now = lots.now_utc()
    refusal = _return_refusal(use, locked.lot, locked.item, portion, returns, last.id if last else None, now)
    if refusal is not None:
        raise refusal
    if _is_late(use, now) and not confirmed:
        raise errors.label_return_expired()
    remaining = use.quantity - sum((entry.quantity for entry in returns), _ZERO)
    if locked.is_whole:
        if payload.quantity is None:
            raise errors.label_quantity_required()
        quantity = _whole_quantity(payload.quantity, locked.item)
        if quantity > remaining:
            raise errors.label_return_exceeds_use()
    else:
        if payload.quantity is not None:
            raise errors.label_quantity_not_allowed()
        quantity = remaining

    movement = await _append(
        session,
        ctx,
        locked,
        portion,
        movement_type=MovementType.LABEL_RETURN,
        quantity=quantity,
        reference=_reference_of(use),
        device_id=device_id,
        reason=payload.justification,
    )
    if portion.status == PortionStatus.USED:
        portion.status = PortionStatus.STORED
    lots.check_portioned_lot(locked.lot, locked.portions)
    await repository.add_label_return(
        session,
        _return_row(ctx, use, movement, LabelReturnKind.RETURN, quantity, device_id, justification=payload.justification),
    )
    corrected_lot = None
    if use.reference_id is not None:
        made = await repository.lot_of_reference(
            session, company_id=ctx.company_id, reference_id=use.reference_id, for_update=True
        )
        if made is not None:  # the order is completed: its cost and its printed period do not change (decision 125)
            made.origin_corrected = True
            [row] = await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=[made.id])
            corrected_lot = _ref(made, row.item)
    await session.flush()
    out = LabelReturnOut(use=(await build_use_outs(session, ctx, [use]))[0], corrected_lot=corrected_lot)
    if commit:
        await session.commit()  # the transparent password rehash (Auth 16) goes in this commit too
    logger.info(
        "inventory_label_returned",
        extra={"company_id": str(ctx.company_id), "use_id": str(use.id), "actor_id": str(ctx.user_id), "late": confirmed},
    )
    return out


def _reference_of(use: StockLabelUse) -> StockReference | None:
    if use.reference_id is None or use.reference_code is None:
        return None
    return StockReference(origin=StockOrigin.PRODUCTION, id=use.reference_id, code=use.reference_code)


def _return_row(
    ctx: SecurityContext,
    use: StockLabelUse,
    movement: StockMovement,
    kind: LabelReturnKind,
    quantity: Decimal,
    device_id: uuid.UUID | None,
    *,
    justification: str | None = None,
    leftover: StockLotPortion | None = None,
) -> StockLabelReturn:
    return StockLabelReturn(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        use_id=use.id,
        movement_id=movement.id,
        kind=kind,
        quantity=quantity,
        leftover_portion_id=leftover.id if leftover else None,
        justification=justification,
        actor_name=ctx.name,
        device_id=str(device_id) if device_id else None,
    )


# --- leftover (§6.5) -----------------------------------------------------------------------------


async def label_leftover(
    session: AsyncSession,
    ctx: SecurityContext,
    use_id: uuid.UUID,
    payload: LabelLeftoverRequest,
    *,
    device_id: uuid.UUID | None = None,
    commit: bool = True,
) -> LabelLeftoverOut:
    """A new label of the same lot, with the same dates, for what was left of a read label; the read
    one becomes replaced, so that it never comes back whole (decision 99; D3)."""
    found = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id)
    if found is None:
        raise errors.label_use_not_found()
    locked = await _lock(session, ctx, found.lot_id)
    use = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id, for_update=True)
    assert use is not None
    portion = locked.by_id(use.portion_id)
    if locked.lot.expires_at <= lots.now_utc():
        raise errors.label_lot_expired()
    returns = await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[use.id])
    last = await repository.last_use_of_portion(session, company_id=ctx.company_id, portion_id=portion.id)
    quantity = to_base(payload.quantity, factor_to_base(Unit(locked.item.unit)))
    if (
        locked.is_whole
        or returns
        or portion.status != PortionStatus.USED
        or (last is not None and last.id != use.id)
        or not 0 < quantity < use.quantity
        or not is_exact_in_base(quantity, BaseUnit(locked.item.base_unit))
    ):
        raise errors.label_leftover_invalid()
    leftover = await repository.add_portion(
        session,
        StockLotPortion(
            company_id=ctx.company_id,
            lot_id=locked.lot.id,
            number=max(p.number for p in locked.portions) + 1,
            kind=LotPortionKind.LEFTOVER,
            quantity=quantity,
            status=PortionStatus.LABEL_PENDING,
            parent_id=portion.id,
        ),
    )
    movement = await _append(
        session,
        ctx,
        locked,
        leftover,
        movement_type=MovementType.LABEL_RETURN,
        quantity=quantity,
        reference=_reference_of(use),
        device_id=device_id,
    )
    portion.status = PortionStatus.REPLACED
    locked.portions.append(leftover)
    lots.check_portioned_lot(locked.lot, locked.portions)
    await repository.add_label_return(
        session, _return_row(ctx, use, movement, LabelReturnKind.LEFTOVER, quantity, device_id, leftover=leftover)
    )
    out = LabelLeftoverOut(
        use=(await build_use_outs(session, ctx, [use]))[0],
        portion=LotPortionOut(
            id=leftover.id,
            number=leftover.number,
            kind=LotPortionKind.LEFTOVER,
            label=lots.portion_labels(locked.lot, locked.portions)[leftover.id],
            quantity=to_display(quantity, Unit(locked.item.unit)),
            status=PortionStatus.LABEL_PENDING,
        ),
    )
    if commit:
        await session.commit()
    logger.info(
        "inventory_label_leftover",
        extra={"company_id": str(ctx.company_id), "use_id": str(use.id), "actor_id": str(ctx.user_id)},
    )
    return out


# --- reading (§6.6) ------------------------------------------------------------------------------


async def build_use_outs(session: AsyncSession, ctx: TenantContext, uses: list[StockLabelUse]) -> list[LabelUseOut]:
    """In the order given, with a fixed number of queries."""
    lot_ids = list({use.lot_id for use in uses})
    rows = {row.lot.id: row for row in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=lot_ids)}
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=lot_ids)
    labels = {lot_id: lots.portion_labels(rows[lot_id].lot, portions.get(lot_id, [])) for lot_id in lot_ids}
    by_id = {portion.id: portion for own in portions.values() for portion in own}
    returns: dict[uuid.UUID, list[StockLabelReturn]] = {}
    for entry in await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[use.id for use in uses]):
        returns.setdefault(entry.use_id, []).append(entry)
    last_uses = await repository.last_uses_of_portions(
        session, company_id=ctx.company_id, portion_ids=list({use.portion_id for use in uses})
    )
    now = lots.now_utc()
    outs = []
    for use in uses:
        row, portion, own = rows[use.lot_id], by_id[use.portion_id], returns.get(use.id, [])
        unit = Unit(row.item.unit)
        returned = sum((entry.quantity for entry in own), _ZERO)
        last_id = last_uses.get(use.portion_id)
        refusal = _return_refusal(use, row.lot, row.item, portion, own, last_id, now)
        late = _is_late(use, now)
        if refusal is None and late and ctx.role != CompanyRole.ADMIN:
            refusal = errors.label_return_expired()
        outs.append(
            LabelUseOut(
                id=use.id,
                lot=_ref(row.lot, row.item),
                portion_number=portion.number,
                portion_label=labels[use.lot_id][portion.id],
                unit=unit,
                quantity=to_display(use.quantity, unit),
                returned_quantity=to_display(returned, unit),
                remaining_quantity=to_display(use.quantity - returned, unit),
                actor_name=use.actor_name,
                used_at=use.created_at,
                reference=(
                    MovementReferenceOut(id=use.reference_id, code=use.reference_code)
                    if use.reference_id is not None and use.reference_code is not None
                    else None
                ),
                returns=[
                    LabelReturnEntryOut(
                        kind=entry.kind,
                        quantity=to_display(entry.quantity, unit),
                        actor_name=entry.actor_name,
                        justification=entry.justification,
                        created_at=entry.created_at,
                    )
                    for entry in own
                ],
                can_return=refusal is None,
                needs_password=refusal is None and late,
                return_refusal=refusal.code if refusal else None,
                can_label_leftover=(
                    row.lot.portioning == PortioningKind.PORTIONS
                    and not own
                    and portion.status == PortionStatus.USED
                    and last_id == use.id
                    and row.lot.expires_at > now
                ),
            )
        )
    return outs


async def _find(session: AsyncSession, ctx: TenantContext, query: LabelQuery) -> tuple[StockLot, StockLotPortion]:
    """By the QR (lot and number), by the label code, or by the lot code of a whole lot."""
    lot: StockLot | None
    number = query.portion_number
    if query.lot_id is not None:
        lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=query.lot_id)
    else:
        assert query.code is not None  # guaranteed by LabelQuery
        lot = await repository.get_lot_by_code(session, company_id=ctx.company_id, code=query.code)
        if lot is None:
            prefix, _, suffix = query.code.rpartition("-")
            if prefix and suffix.isascii() and suffix.isdigit():
                lot, number = await repository.get_lot_by_code(session, company_id=ctx.company_id, code=prefix), int(suffix)
    if lot is None:
        raise errors.lot_not_found()
    portions = (await repository.portions_of(session, company_id=ctx.company_id, lot_ids=[lot.id])).get(lot.id, [])
    if number is None and lot.portioning == PortioningKind.WHOLE:
        live = [portion for portion in portions if portion.status != PortionStatus.REPLACED]
        if live:
            return lot, live[-1]
    for portion in portions:
        if portion.number == number:
            return lot, portion
    raise errors.portion_not_found()


async def get_label(session: AsyncSession, ctx: TenantContext, query: LabelQuery) -> LabelInfoOut:
    """What a label is now. Opening one never writes anything off (decision 141)."""
    lot, portion = await _find(session, ctx, query)
    [row] = await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=[lot.id])
    portions = (await repository.portions_of(session, company_id=ctx.company_id, lot_ids=[lot.id])).get(lot.id, [])
    label = lots.portion_labels(lot, portions)[portion.id]
    whole = lot.portioning == PortioningKind.WHOLE
    unit = Unit(row.item.unit)
    uses = await repository.open_uses_of_portion(
        session, company_id=ctx.company_id, portion_id=portion.id, limit=LABEL_USES_SHOWN
    )
    refusal = _use_refusal(lot, portion, label, *await _last_use(session, ctx, portion.id))
    return LabelInfoOut(
        lot=_ref(lot, row.item),
        lot_status=lots.lot_status(lot, lots.now_utc()),
        item=LotItemOut(id=row.item.id, name=row.item.name, category_name=row.category.name, unit=unit),
        portioning=PortioningKind(lot.portioning),
        portion_number=portion.number,
        portion_label=label,
        label_code=label_code(lot, portion),
        status=PortionStatus(portion.status),
        quantity=None if whole else to_display(portion.quantity, unit),
        needs_quantity=whole,
        can_use=refusal is None,
        use_refusal=refusal.code if refusal else None,
        uses=await build_use_outs(session, ctx, uses),
    )


async def list_lot_uses(
    session: AsyncSession, ctx: TenantContext, lot_id: uuid.UUID, params: PaginationParams
) -> tuple[list[LabelUseOut], int]:
    if await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id) is None:
        raise errors.lot_not_found()
    uses, total = await repository.label_uses_of_lot(session, company_id=ctx.company_id, lot_id=lot_id, params=params)
    return await build_use_outs(session, ctx, uses), total


# --- contract: orders (§6.9) ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LabelUseInfo:
    """A reading made inside an order, net of what came back. Base unit."""

    use_id: uuid.UUID
    reference_id: uuid.UUID
    item_id: uuid.UUID
    lot_id: uuid.UUID
    lot_code: str
    expires_at: datetime
    portion_label: str
    quantity: Decimal
    remaining: Decimal
    actor_name: str
    used_at: datetime


async def get_reference_label_uses(
    session: AsyncSession, ctx: TenantContext, reference_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[LabelUseInfo]]:
    """The readings made inside each document, in the order made, returned ones included."""
    uses = await repository.uses_of_references(
        session, company_id=ctx.company_id, reference_ids=list(set(reference_ids))
    )
    returned: dict[uuid.UUID, Decimal] = {}
    for entry in await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[use.id for use in uses]):
        returned[entry.use_id] = returned.get(entry.use_id, _ZERO) + entry.quantity
    lot_ids = list({use.lot_id for use in uses})
    rows = {row.lot.id: row for row in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=lot_ids)}
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=lot_ids)
    labels = {lot_id: lots.portion_labels(rows[lot_id].lot, portions.get(lot_id, [])) for lot_id in lot_ids}
    result: dict[uuid.UUID, list[LabelUseInfo]] = {}
    for use in uses:
        assert use.reference_id is not None  # the query only brings these
        lot = rows[use.lot_id].lot
        result.setdefault(use.reference_id, []).append(
            LabelUseInfo(
                use_id=use.id,
                reference_id=use.reference_id,
                item_id=use.item_id,
                lot_id=lot.id,
                lot_code=lot.code,
                expires_at=lot.expires_at,
                portion_label=labels[lot.id][use.portion_id],
                quantity=use.quantity,
                remaining=use.quantity - returned.get(use.id, _ZERO),
                actor_name=use.actor_name,
                used_at=use.created_at,
            )
        )
    return result


async def list_reference_uses(session: AsyncSession, ctx: TenantContext, reference_id: uuid.UUID) -> list[LabelUseOut]:
    """The readings made inside one document, in the order made, as their reader sees them."""
    uses = await repository.uses_of_references(session, company_id=ctx.company_id, reference_ids=[reference_id])
    return await build_use_outs(session, ctx, uses)


@dataclass(frozen=True, slots=True)
class ExpiryAlert:
    """The right label expires before the lot of the completed order (decision 140)."""

    use_id: uuid.UUID
    item_name: str  # of the label
    label_lot_code: str
    label_expires_at: datetime
    lot_id: uuid.UUID  # the lot of the order
    lot_code: str
    lot_item_name: str
    lot_expires_at: datetime
    actor_name: str
    created_at: datetime


async def list_expiry_alerts(session: AsyncSession, ctx: TenantContext) -> list[ExpiryAlert]:
    """Not yet seen, oldest first."""
    pairs = await repository.unseen_expiry_alerts(session, company_id=ctx.company_id)
    made = {
        use.id: await repository.lot_of_reference(session, company_id=ctx.company_id, reference_id=corrected.reference_id)
        for use, corrected in pairs
    }
    lot_ids = list({use.lot_id for use, _ in pairs} | {lot.id for lot in made.values() if lot})
    rows = {row.lot.id: row for row in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=lot_ids)}
    alerts = []
    for use, _ in pairs:
        lot = made[use.id]
        if lot is None:
            continue
        label, target = rows[use.lot_id], rows[lot.id]
        alerts.append(
            ExpiryAlert(
                use_id=use.id,
                item_name=label.item.name,
                label_lot_code=label.lot.code,
                label_expires_at=label.lot.expires_at,
                lot_id=lot.id,
                lot_code=lot.code,
                lot_item_name=target.item.name,
                lot_expires_at=lot.expires_at,
                actor_name=use.actor_name,
                created_at=use.created_at,
            )
        )
    return alerts


async def acknowledge_expiry_alert(session: AsyncSession, ctx: SecurityContext, use_id: uuid.UUID) -> bool:
    """False when the alert does not exist for the company; seeing it twice is fine. Never commits."""
    use = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id, for_update=True)
    if use is None or not use.expiry_alert:
        return False
    if use.alert_seen_at is None:
        use.alert_seen_at = lots.now_utc()
        use.alert_seen_by_name = ctx.name
        await session.flush()
    return True


# --- contract: counts (§6.9) ---------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CountLabel:
    """A label as a count sees it. Quantities in the base unit."""

    portion_id: uuid.UUID
    lot_id: uuid.UUID
    lot_code: str
    item_id: uuid.UUID
    number: int
    label: str
    label_code: str
    kind: str  # LotPortionKind
    status: PortionStatus
    quantity: Decimal  # as on the label; the pot of a whole lot holds lot_balance
    portioning: PortioningKind
    lot_balance: Decimal
    expires_at: datetime
    returned_by_name: str | None  # when the last fact of the label is a return (decision 128)


async def _count_labels(
    session: AsyncSession, ctx: TenantContext, pairs: list[tuple[StockLot, StockLotPortion]]
) -> list[CountLabel]:
    lot_ids = list({lot.id for lot, _ in pairs})
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=lot_ids)
    texts = {lot.id: lots.portion_labels(lot, portions.get(lot.id, [])) for lot, _ in pairs}
    returned = await repository.last_return_names(
        session, company_id=ctx.company_id, portion_ids=[portion.id for _, portion in pairs]
    )
    return [
        CountLabel(
            portion_id=portion.id,
            lot_id=lot.id,
            lot_code=lot.code,
            item_id=lot.item_id,
            number=portion.number,
            label=texts[lot.id][portion.id],
            label_code=label_code(lot, portion),
            kind=portion.kind,
            status=PortionStatus(portion.status),
            quantity=portion.quantity,
            portioning=PortioningKind(lot.portioning),
            lot_balance=lot.balance,
            expires_at=lot.expires_at,
            returned_by_name=returned.get(portion.id) if portion.status == PortionStatus.STORED else None,
        )
        for lot, portion in pairs
    ]


async def get_count_labels(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[CountLabel]]:
    """The labels in stock of each item (a pot with balance, or a label stored or waiting for its
    print), by expiry, lot and number. Every item asked gets an entry."""
    ids = list(set(item_ids))
    pairs = await repository.labels_in_stock(session, company_id=ctx.company_id, item_ids=ids)
    result: dict[uuid.UUID, list[CountLabel]] = {item_id: [] for item_id in ids}
    for label in await _count_labels(session, ctx, pairs):
        result[label.item_id].append(label)
    return result


async def resolve_label(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    lot_id: uuid.UUID | None = None,
    portion_number: int | None = None,
    code: str | None = None,
) -> CountLabel:
    """One label, whatever its status, by its QR or its code (decision 110). Refuses as get_label does."""
    query = LabelQuery.model_construct(code=code, lot_id=lot_id, portion_number=portion_number)
    [label] = await _count_labels(session, ctx, [await _find(session, ctx, query)])
    return label
