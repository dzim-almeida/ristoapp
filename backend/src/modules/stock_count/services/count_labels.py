"""Labels read in a count (decisions 110 to 112 and 120, Stock-Count 15 §6.4)."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import (
    BaseUnit,
    PortioningKind,
    PortionStatus,
    Unit,
    factor_to_base,
    get_stock_items,
    hold_item_references,
    is_compatible,
    lock_stock_items,
    resolve_label,
    to_base,
    to_display,
)
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import ItemStatus, StockCountItem, StockCountLabel
from src.modules.stock_count.schemas.items import CountLabelOut, CountLabelReadOut, CountLabelRequest, ItemRefOut
from src.modules.stock_count.services import access, markers, measurements
from src.modules.stock_count.services.executions import get_or_404


def _out(label: StockCountLabel, unit: Unit) -> CountLabelOut:
    return CountLabelOut(
        portion_id=label.portion_id, lot_id=label.lot_id, lot_code=label.lot_code, label=label.label,
        label_code=label.label_code, portioning=label.portioning, read_at=label.read_at, read_by_name=label.read_by_name,
        weight=to_display(label.weight, unit) if label.weight is not None else None, already_used=label.was_used,
    )  # fmt: skip


def _weight(item: StockCountItem, body: CountLabelRequest) -> Decimal:
    base = BaseUnit(item.base_unit)
    if body.weight is None or body.weight_unit is None:
        raise errors.label_weight_required()
    if not is_compatible(body.weight_unit, base):
        raise errors.measurement_invalid("A unidade não combina com o insumo.", "weight_unit")
    weight = to_base(body.weight, factor_to_base(body.weight_unit))
    measurements.require_exact(weight, base, "weight")
    return weight


async def list_labels(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID
) -> list[CountLabelOut]:
    """The labels read; an open count being measured also shows the ones still expected. A blind one
    never says what is missing (decision 8)."""
    execution = await get_or_404(session, ctx, execution_id)
    item = await measurements.item_or_404(session, ctx, execution, item_id)
    access.require_can_read_card(await measurements.home_card_of(session, ctx, execution, item), ctx)
    round_ = (await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=[item.id])).get(item.id)
    if round_ is None:
        return []
    labels = (await repository.labels_of_rounds(session, company_id=ctx.company_id, round_ids=[round_.id]))[round_.id]
    everything = measurements.shows_expected(execution)
    return [_out(label, Unit(item.unit)) for label in labels if everything or label.read_at is not None]


async def read_label(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: CountLabelRequest
) -> CountLabelReadOut:
    """One reading for the whole count (decision 110, revision 6): the label goes to its own item,
    which becomes counted. Again: the reading (and the weight) is replaced."""
    if body.code is not None and ctx.role != CompanyRole.ADMIN:  # the stockist and the cook read by QR only
        raise errors.typed_code_not_for_stockist()
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    execution = await get_or_404(session, ctx, execution_id)
    found = await resolve_label(session, ctx, lot_id=body.lot_id, portion_number=body.portion_number, code=body.code)
    target = await repository.item_of_stock_item(
        session, company_id=ctx.company_id, execution_id=execution.id, stock_item_id=found.item_id
    )
    if target is None:
        name = (await get_stock_items(session, ctx, [found.item_id]))[found.item_id].name
        raise errors.label_item_not_in_count(name)
    item, round_ = await measurements.measurable(session, ctx, execution_id, target.id)
    await markers.ensure_marker(session, ctx, item, round_)
    await lock_stock_items(session, ctx, [item.item_id])  # status and balance of one moment
    label = await resolve_label(session, ctx, lot_id=body.lot_id, portion_number=body.portion_number, code=body.code)
    if label.status is PortionStatus.REPLACED:
        raise errors.portion_replaced()
    whole = label.portioning is PortioningKind.WHOLE
    if not whole and (body.weight is not None or body.weight_unit is not None):
        raise errors.label_weight_not_allowed()
    weight = _weight(item, body) if whole else None
    row = await repository.get_round_label(
        session, company_id=ctx.company_id, round_id=round_.id, portion_id=label.portion_id
    )
    if row is None:
        row = markers.new_label(ctx.company_id, round_.id, label, expected=False)
    row.read_at, row.read_by, row.read_by_name = datetime.now(UTC), ctx.user_id, ctx.name
    row.was_used = label.status is PortionStatus.USED
    # The pot is compared with its lot now: what left or came back before the weighing is in it (D3)
    row.weight, row.pot_reference = weight, label.lot_balance if whole else None
    session.add(row)
    item.status = ItemStatus.COUNTED.value
    item.version += 1
    await session.commit()
    return CountLabelReadOut(
        label=_out(row, Unit(item.unit)),
        item=ItemRefOut(id=item.id, name=item.item_name, status=item.status, version=item.version),
    )


async def undo_label(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID, portion_id: uuid.UUID
) -> None:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    _, round_ = await measurements.measurable(session, ctx, execution_id, item_id)
    row = await repository.get_round_label(session, company_id=ctx.company_id, round_id=round_.id, portion_id=portion_id)
    if row is None or row.read_at is None:
        raise errors.label_not_read()
    if row.expected:
        row.read_at = row.read_by = row.read_by_name = row.weight = row.pot_reference = None
        row.was_used = False
    else:
        await session.delete(row)
    await session.commit()
