"""Labels, prints, history and origin of a lot (Inventory 19; decisions 72, 74, 76, 77, 79, 80).

The label data always come from the lot (reprinting never renews the expiry). The company
name and the QR link are put together by the browser (decision 91, D1).
"""

import logging
import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    MovementType,
    PortionStatus,
    StockLot,
    StockLotLabelPrint,
    StockLotPortion,
    StockOrigin,
)
from src.modules.inventory.schemas.items import ItemKind, Unit
from src.modules.inventory.schemas.labels import (
    LabelOut,
    LabelPrintRequest,
    LotInputOut,
    LotLabelsOut,
    LotMovementOut,
    LotSourceOut,
)
from src.modules.inventory.schemas.lots import LotItemOut, LotRefOut, LotStatus
from src.modules.inventory.schemas.movements import MovementReferenceOut
from src.modules.inventory.services import lots
from src.modules.inventory.services.label_uses import label_code
from src.modules.inventory.services.movements import movement_code
from src.modules.inventory.units import to_display

logger = logging.getLogger(__name__)

_GONE = (PortionStatus.USED, PortionStatus.REPLACED)


def _reason_not_printable(lot_status: LotStatus, portion: StockLotPortion) -> str | None:
    """Decision 77: no new label for an expired or depleted lot, nor for a pot no longer in stock."""
    if lot_status is LotStatus.EXPIRED:
        return errors.LOT_EXPIRED_PRINT_MESSAGE
    if lot_status is LotStatus.DEPLETED:
        return "Este lote não tem saldo."
    if portion.status in _GONE:
        return errors.PORTION_NOT_PRINTABLE_MESSAGE
    return None


async def _row(session: AsyncSession, ctx: TenantContext, lot_id: uuid.UUID) -> repository.LotRow:
    rows = await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=[lot_id])
    if not rows:
        raise errors.lot_not_found()
    return rows[0]


async def _labels_out(
    session: AsyncSession, ctx: TenantContext, row: repository.LotRow, only: set[uuid.UUID] | None = None
) -> LotLabelsOut:
    lot, item = row.lot, row.item
    unit = Unit(item.unit)
    portions = (await repository.portions_of(session, company_id=ctx.company_id, lot_ids=[lot.id])).get(lot.id, [])
    texts = lots.portion_labels(lot, portions)
    prints = await repository.label_prints_summary(session, company_id=ctx.company_id, lot_id=lot.id)
    status = lots.lot_status(lot, lots.now_utc())
    ordered = sorted(portions, key=lambda p: (p.status == PortionStatus.REPLACED, p.number))
    labels = []
    for portion in ordered:
        if only is not None and portion.id not in only:
            continue
        reason = _reason_not_printable(status, portion)
        summary = prints.get(portion.id)
        labels.append(
            LabelOut(
                portion_id=portion.id,
                portion_number=portion.number,
                label=texts[portion.id],
                label_code=label_code(lot, portion),
                quantity=to_display(portion.quantity, unit),
                status=PortionStatus(portion.status),
                printable=reason is None,
                not_printable_reason=reason,
                last_printed_at=summary.last_at if summary else None,
                last_printed_by_name=summary.last_by if summary else None,
                print_count=summary.count if summary else 0,
            )
        )
    return LotLabelsOut(
        lot_id=lot.id,
        code=lot.code,
        item_name=item.name,
        unit=unit,
        produced_at=lot.produced_at,
        expires_at=lot.expires_at,
        conservation_mode_name=lot.conservation_mode_name,
        temperature_range=lot.temperature_range,
        responsible_name=lot.created_by_name,
        lot_quantity=to_display(lot.initial_quantity, unit),
        labels=labels,
    )


async def get_lot_labels(session: AsyncSession, ctx: TenantContext, lot_id: uuid.UUID) -> LotLabelsOut:
    return await _labels_out(session, ctx, await _row(session, ctx, lot_id))


async def register_label_prints(
    session: AsyncSession, ctx: SecurityContext, lot_id: uuid.UUID, payload: LabelPrintRequest
) -> LotLabelsOut:
    """Records the request of each label (who and when); a leftover pending its label becomes
    stored (decision 80). Item, then lot, then portions: the lock order of every label write."""
    found = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
    if found is None:
        raise errors.lot_not_found()
    await repository.get_item(session, company_id=ctx.company_id, item_id=found.item_id, for_update=True)
    lot: StockLot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True)
    status = lots.lot_status(lot, lots.now_utc())
    if status is LotStatus.EXPIRED:
        raise errors.lot_expired(errors.LOT_EXPIRED_PRINT_MESSAGE)
    if status is LotStatus.DEPLETED:
        raise errors.lot_depleted()
    portions = {p.id: p for p in await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot.id)}
    wanted = list(dict.fromkeys(payload.portion_ids))
    for portion_id in wanted:
        portion = portions.get(portion_id)
        if portion is None:
            raise errors.portion_not_found()  # also a portion of another lot
        if portion.status in _GONE:
            raise errors.portion_not_printable()
    await repository.add_label_prints(
        session,
        [
            StockLotLabelPrint(
                company_id=ctx.company_id,
                created_by=ctx.user_id,
                lot_id=lot.id,
                portion_id=portion_id,
                printed_by_name=ctx.name,
            )
            for portion_id in wanted
        ],
    )
    for portion_id in wanted:
        if portions[portion_id].status == PortionStatus.LABEL_PENDING:
            portions[portion_id].status = PortionStatus.STORED
    await session.commit()
    logger.info(
        "inventory_lot_labels_printed",
        extra={"company_id": str(ctx.company_id), "lot_id": str(lot.id), "labels": len(wanted), "actor_id": str(ctx.user_id)},
    )
    return await _labels_out(session, ctx, await _row(session, ctx, lot_id), only=set(wanted))


_LABELS = {
    MovementType.PRODUCTION_OUTPUT: "Entrada de produção",
    MovementType.SALE_CONSUMPTION: "Consumo por venda",
    MovementType.PRODUCTION_USE: "Saída",
    MovementType.WASTE: "Perda",
    MovementType.STOCK_ADJUSTMENT: "Ajuste",
    MovementType.REVERSAL: "Estorno",
    MovementType.INITIAL_BALANCE: "Saldo inicial",
    MovementType.PURCHASE: "Entrada",
    # Only in the history of a lot, always of a semi-prepared item (Inventory 28 §6.8)
    MovementType.COUNT_CONSUMPTION: "Saída sem leitura",
    MovementType.COUNT_SURPLUS: "Devolução pela contagem",
    MovementType.LABEL_USE: "Leitura de etiqueta",
    MovementType.LABEL_RETURN: "Devolução",
    MovementType.COST_ADJUSTMENT: "Ajuste de custo",  # never in a lot: the map stays whole (Inventory 60)
    MovementType.UNIT_CHANGE: "Troca de unidade",  # never in a lot either (Inventory 62)
}


def movement_label(movement_type: str, origin: str | None) -> str:
    """"Consumo em OP" is the Saída written by an order: a label only, no type (decision 72)."""
    if movement_type == MovementType.PRODUCTION_USE and origin == StockOrigin.PRODUCTION:
        return "Consumo em OP"
    return _LABELS[MovementType(movement_type)]


async def list_lot_movements(
    session: AsyncSession, ctx: TenantContext, lot_id: uuid.UUID, params: PaginationParams
) -> tuple[list[LotMovementOut], int]:
    row = await _row(session, ctx, lot_id)
    unit = Unit(row.item.unit)
    lines, total = await repository.lot_movements(session, company_id=ctx.company_id, lot_id=lot_id, params=params)
    return [
        LotMovementOut(
            created_at=movement.created_at,
            actor_name=movement.actor_name,
            movement_type=MovementType(movement.movement_type),
            label=movement_label(movement.movement_type, movement.origin),
            movement_code=movement_code(movement.id),
            reference=(
                MovementReferenceOut(id=movement.reference_id, code=movement.reference_code) if movement.origin else None
            ),
            reason=movement.reason,
            quantity=to_display(quantity, unit),
            lot_balance_after=to_display(balance, unit),
        )
        for movement, quantity, balance in lines
    ], total


async def list_lot_inputs(session: AsyncSession, ctx: TenantContext, lot_id: uuid.UUID) -> list[LotInputOut]:
    """What the order of the lot used of the stock, by item and net of the labels given back; for a
    semi-prepared input, the lots (or "Sem lote") it came from (D2; Inventory 31 §6.2). An order
    completed since Inventory 31 only has the labels read in it: its raw items leave by the counts."""
    row = await _row(session, ctx, lot_id)
    lines = await repository.lot_input_lines(session, company_id=ctx.company_id, reference_id=row.lot.reference_id)
    allocations = await repository.allocations_of_movements(
        session, company_id=ctx.company_id, movement_ids=[movement.id for movement, _, _ in lines]
    )
    items: dict[uuid.UUID, tuple[InventoryItem, str]] = {}
    totals: dict[uuid.UUID, Decimal] = {}
    parts: dict[uuid.UUID, dict[uuid.UUID | None, Decimal]] = {}
    for movement, item, category_name in lines:
        items[item.id] = (item, category_name)
        totals[item.id] = totals.get(item.id, Decimal(0)) - movement.quantity
        taken = parts.setdefault(item.id, {})
        for a in allocations.get(movement.id, []):
            taken[a.lot_id] = taken.get(a.lot_id, Decimal(0)) - a.quantity
    source_ids = list({lot for taken in parts.values() for lot in taken if lot})
    sources = {r.lot.id: r for r in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=source_ids)}
    inputs = []
    for item_id, (item, category_name) in items.items():
        if totals[item_id] == 0:
            continue
        unit = Unit(item.unit)
        taken = parts[item_id]
        lotted = sorted(
            (lot for lot in taken if lot and taken[lot] != 0), key=lambda lot: (sources[lot].lot.expires_at, sources[lot].lot.code)
        )
        ordered: list[uuid.UUID | None] = [*([None] if taken.get(None) else []), *lotted]
        inputs.append(
            LotInputOut(
                item=LotItemOut(id=item.id, name=item.name, category_name=category_name, unit=unit),
                kind=ItemKind(item.kind),
                quantity=to_display(totals[item_id], unit),
                lots=[
                    LotSourceOut(
                        lot=(
                            LotRefOut(
                                id=lot,
                                code=sources[lot].lot.code,
                                item_name=sources[lot].item.name,
                                expires_at=sources[lot].lot.expires_at,
                            )
                            if lot
                            else None
                        ),
                        quantity=to_display(taken[lot], unit),
                    )
                    for lot in ordered
                ],
            )
        )
    return inputs
