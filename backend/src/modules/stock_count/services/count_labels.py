"""Labels read in a count (decisions 110 to 112 and 120, Stock-Count 15 §6.4)."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    BaseUnit,
    PortioningKind,
    PortionStatus,
    Unit,
    factor_to_base,
    get_stock_items,
    is_compatible,
    lock_stock_items,
    resolve_label,
    to_base,
    to_display,
)
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import StockCountItem, StockCountLabel
from src.modules.stock_count.schemas.items import CountLabelOut, CountLabelRequest
from src.modules.stock_count.services import markers, measurements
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
    round_ = (await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=[item.id])).get(item.id)
    if round_ is None:
        return []
    labels = (await repository.labels_of_rounds(session, company_id=ctx.company_id, round_ids=[round_.id]))[round_.id]
    everything = measurements.shows_expected(execution)
    return [_out(label, Unit(item.unit)) for label in labels if everything or label.read_at is not None]


async def read_label(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID, body: CountLabelRequest
) -> CountLabelOut:
    """Read a label, weighing the pot of a whole lot. Again: the reading (and the weight) is replaced.
    Reading does not conclude the item: that is saving its parts, even none (D1)."""
    item, round_ = await measurements.measurable(session, ctx, execution_id, item_id)
    if not markers.is_semi_prepared(item):
        raise errors.item_without_labels()
    await markers.ensure_marker(session, ctx, item, round_)
    await lock_stock_items(session, ctx, [item.item_id])  # status and balance of one moment
    label = await resolve_label(session, ctx, lot_id=body.lot_id, portion_number=body.portion_number, code=body.code)
    if label.item_id != item.item_id:
        other = await get_stock_items(session, ctx, [label.item_id])
        raise errors.label_of_other_item(other[label.item_id].name)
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
    await session.commit()
    return _out(row, Unit(item.unit))


async def undo_label(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID, portion_id: uuid.UUID
) -> None:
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
