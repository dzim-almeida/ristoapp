"""Reading a label and the admin's reversal of a reading (Inventory 30 and 38; count decisions 83, 94
to 100, 120, 121, 151 to 153).

A reading is a total write-off: the portion, or the whole balance of the pot. A reading made by mistake
is reversed by the admin, with the line of the ledger reversed (as reverse_movement does). Old returns
and leftovers stay in the history, with their authors. Every write locks the item, then the lot, then
its labels, as the other writes of the module. The functions named after the contract (use_label)
never commit; the ones the routes and the device call do.
"""

import logging
import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.core.errors import AppError
from src.core.schemas import PaginationParams
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.public import CompanyRole, SecurityContext, verify_user_password
from src.modules.inventory import errors
from src.modules.inventory.constants import LABEL_USES_SHOWN, MONEY_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    MovementType,
    PortioningKind,
    PortionStatus,
    StockLabelReturn,
    StockLabelUse,
    StockLot,
    StockLotPortion,
    StockMovement,
)
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.schemas.label_uses import (
    LabelInfoOut,
    LabelQuery,
    LabelReturnEntryOut,
    LabelUseOut,
    LabelUseRequest,
    LabelUseReversalRequest,
)
from src.modules.inventory.schemas.lots import LotItemOut, LotRefOut, LotStatus
from src.modules.inventory.schemas.movements import MovementReferenceOut
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.services.contract import (
    InventoryContractError,
    StockReference,
)
from src.modules.inventory.units import factor_to_base, to_display
from src.modules.inventory.valuation import replay_average, round_half_up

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
    reading still stands (else the label left by a discard, a loss or a count)."""
    match portion.status:
        case PortionStatus.USED:
            return _used_error(label, last, open_last)
        case PortionStatus.REPLACED:
            return errors.portion_replaced()
        case PortionStatus.LABEL_PENDING:
            return errors.portion_label_pending()
    if lot.balance == 0:
        return _used_error(label, last, open_last)
    if lots.lot_status(lot, lots.now_utc()) is LotStatus.EXPIRED:
        return errors.label_lot_expired()
    return None


async def _last_use(
    session: AsyncSession, ctx: TenantContext, portion_id: uuid.UUID
) -> tuple[StockLabelUse | None, bool]:
    """The last reading of a label and whether it still stands (not reversed, not given back)."""
    last = await repository.last_use_of_portion(session, company_id=ctx.company_id, portion_id=portion_id)
    if last is None:
        return None, False
    if await repository.is_reversed(session, company_id=ctx.company_id, movement_id=last.movement_id):
        return last, False
    returns = await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[last.id])
    return last, last.quantity > sum((entry.quantity for entry in returns), _ZERO)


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


# --- reading (§6.1) ------------------------------------------------------------------------------


async def use_label(
    session: AsyncSession,
    ctx: SecurityContext,
    payload: LabelUseRequest,
    *,
    reference: StockReference | None = None,
    device_id: uuid.UUID | None = None,
) -> LabelUseOut:
    """One reading, one total write-off (count decisions 83, 94, 97, 151 and 153). Inside an order the
    line is a production_use with its reference. Inactive items are read too (D5). Never commits."""
    locked = await _lock(session, ctx, payload.lot_id)
    portion = locked.by_number(payload.portion_number)
    label = lots.portion_labels(locked.lot, locked.portions)[portion.id]
    refusal = _use_refusal(locked.lot, portion, label, *await _last_use(session, ctx, portion.id))
    if refusal is not None:
        raise refusal
    if locked.is_whole:
        quantity = locked.lot.balance  # the pot is read only when it is finished (count decision 153)
    else:
        quantity = portion.quantity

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
    portion.status = PortionStatus.USED  # always: one reading, the whole label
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


# --- reversal (§6.3) ---------------------------------------------------------------------------

_REVERSAL_UNIQUE_INDEX = "uq_stock_movements_reversal_of_id"


async def _password_ok(session: AsyncSession, ctx: SecurityContext, password: str) -> bool:
    return 1 <= len(password) <= PASSWORD_MAX_LENGTH and await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=password
    )


def _reversal_refusal(
    use: StockLabelUse,
    lot: StockLot,
    portion: StockLotPortion,
    *,
    reversed_: bool,
    returns: list[StockLabelReturn],
    last_use_id: uuid.UUID | None,
) -> AppError | None:
    """Why this reading cannot be reversed now; None when it can (count decision 152). A reading that
    is no longer the last one of its label was superseded by a later reading."""
    if last_use_id is not None and last_use_id != use.id:
        return errors.label_reversal_not_allowed()
    if reversed_:
        return errors.label_use_already_reversed()
    if returns or portion.status != PortionStatus.USED:
        return errors.label_reversal_not_allowed()
    if lot.portioning == PortioningKind.WHOLE and lot.balance != 0:
        return errors.label_reversal_not_allowed()  # the pot got a balance again after the reading
    return None


async def reverse_label_use(
    session: AsyncSession, ctx: SecurityContext, use_id: uuid.UUID, payload: LabelUseReversalRequest
) -> LabelUseOut:
    """The admin reverses a reading made by mistake (count decision 152): a `reversal` line of the
    ledger, at the value of the original and dated by Inventory 37, gives the quantity back to the lot
    and the label to the stock. A reading made inside an order is reversed here too. Order: 404,
    password, locks, rules."""
    found = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id)
    if found is None:
        raise errors.label_use_not_found()
    # Before the locks: Argon2 is slow and must not hold the item
    if not await _password_ok(session, ctx, payload.password):
        logger.warning(
            "inventory_label_reversal_password_rejected",
            extra={"company_id": str(ctx.company_id), "use_id": str(use_id), "actor_id": str(ctx.user_id)},
        )
        raise errors.invalid_password()
    out, reversal = await _reverse_reading(session, ctx, found, payload.reason)
    await session.commit()  # the transparent password rehash (Auth 16) goes in this commit too
    logger.info(
        "inventory_label_use_reversed",
        extra={
            "company_id": str(ctx.company_id),
            "use_id": str(found.id),
            "reversal_id": str(reversal.id),
            "actor_id": str(ctx.user_id),
        },
    )
    return out


async def reverse_label_reading(
    session: AsyncSession, ctx: SecurityContext, use_id: uuid.UUID, *, reason: str
) -> LabelUseOut:
    """The reversal of a reading inside the caller's transaction (Stock-Count 16, Revision 8, D5): the
    same lines and rules as `reverse_label_use`, but it neither checks a password nor commits. The
    caller confirms the password of the admin once and owns the transaction. Order: 404, locks, rules."""
    found = await repository.get_label_use(session, company_id=ctx.company_id, use_id=use_id)
    if found is None:
        raise errors.label_use_not_found()
    out, _ = await _reverse_reading(session, ctx, found, reason)
    return out


async def _reverse_reading(
    session: AsyncSession, ctx: SecurityContext, found: StockLabelUse, reason: str
) -> tuple[LabelUseOut, StockMovement]:
    """Locks, rules and the `reversal` line of a reading. Never commits."""
    locked = await _lock(session, ctx, found.lot_id)
    use = await repository.get_label_use(session, company_id=ctx.company_id, use_id=found.id, for_update=True)
    assert use is not None
    original = await repository.get_movement(session, company_id=ctx.company_id, movement_id=use.movement_id)
    assert original is not None
    portion = locked.by_id(use.portion_id)
    last = await repository.last_use_of_portion(session, company_id=ctx.company_id, portion_id=portion.id)
    refusal = _reversal_refusal(
        use,
        locked.lot,
        portion,
        reversed_=await repository.is_reversed(session, company_id=ctx.company_id, movement_id=original.id),
        returns=await repository.returns_of_uses(session, company_id=ctx.company_id, use_ids=[use.id]),
        last_use_id=last.id if last else None,
    )
    if refusal is not None:
        raise refusal
    if not locked.is_whole and await repository.portions_touched_after(
        session, company_id=ctx.company_id, portion_ids=[portion.id], entry_number=original.entry_number
    ):
        raise errors.label_reversal_not_allowed()
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=locked.item.id)
    assert latest is not None  # the original itself is a line of the item
    parts = await lots.plan_reversal(session, ctx, locked.item, original, latest.balance_after)
    if parts is None:
        raise errors.label_reversal_not_allowed()
    lines = await repository.ledger_for_replay(session, company_id=ctx.company_id, item_id=locked.item.id)
    reversal = StockMovement(
        item_id=locked.item.id,
        movement_type=MovementType.REVERSAL,
        reversal_of_id=original.id,
        input_quantity=-original.input_quantity,
        input_unit=original.input_unit,
        package_id=original.package_id,
        applied_factor=original.applied_factor,
        quantity=-original.quantity,
        total_value=-original.total_value if original.total_value is not None else None,
        unit_cost=original.unit_cost,  # an outgoing line comes back at the cost it left with
        average_cost_after=replay_average(lines, skip=original.id),
        reason=reason,
    )
    try:
        async with session.begin_nested():
            # Count decision 148: the date of the line, or now when a count measured the item after it
            effective_at = ledger.reversal_effective_at(locked.item, original, datetime.now(UTC))
            await ledger.append(session, ctx, reversal, effective_at=effective_at)
            await lots.write_parts(session, ctx, reversal, parts, portion_id=None if locked.is_whole else portion.id)
    except IntegrityError as exc:
        # A race lost on the unique index: same answer as without the race
        if constraint_name(exc) == _REVERSAL_UNIQUE_INDEX:
            raise errors.label_use_already_reversed() from None
        raise
    portion.status = PortionStatus.STORED  # an expired lot is accepted: the next step is the discard (D2)
    lots.check_portioned_lot(locked.lot, locked.portions)
    await session.flush()
    return (await build_use_outs(session, ctx, [use]))[0], reversal


# --- outputs (§6.4) ------------------------------------------------------------------------------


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
    links = await repository.reversal_links(
        session, company_id=ctx.company_id, movement_ids=[use.movement_id for use in uses]
    )
    outs = []
    for use in uses:
        row, portion, own = rows[use.lot_id], by_id[use.portion_id], returns.get(use.id, [])
        unit = Unit(row.item.unit)
        returned = sum((entry.quantity for entry in own), _ZERO)
        refusal = _reversal_refusal(
            use,
            row.lot,
            portion,
            reversed_=use.movement_id in links,
            returns=own,
            last_use_id=last_uses.get(use.portion_id),
        )
        outs.append(
            LabelUseOut(
                id=use.id,
                lot=_ref(row.lot, row.item),
                portion_number=portion.number,
                portion_label=labels[use.lot_id][portion.id],
                unit=unit,
                quantity=to_display(use.quantity, unit),
                returned_quantity=to_display(returned, unit),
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
                reversed=use.movement_id in links,
                can_reverse=ctx.role == CompanyRole.ADMIN and refusal is None,
                reversal_refusal=refusal.code if refusal else None,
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
    """A reading made inside an order, net of what came back or was reversed. Base unit."""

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
    """The readings made inside each document, in the order made, returned or reversed ones included
    (with nothing remaining)."""
    uses = await repository.uses_of_references(
        session, company_id=ctx.company_id, reference_ids=list(set(reference_ids))
    )
    reversed_lines = await repository.reversal_links(
        session, company_id=ctx.company_id, movement_ids=[use.movement_id for use in uses]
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
                remaining=_ZERO if use.movement_id in reversed_lines else use.quantity - returned.get(use.id, _ZERO),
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
