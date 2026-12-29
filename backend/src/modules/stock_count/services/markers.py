"""The marker of an item: the stock at its first save (decision 108, Stock-Count 15 §6.2).

Balance, cost, ledger entry, "Sem lote" and the labels in stock are read with the stock item
locked, so they are of one moment. No commit here.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    CountLabel,
    ItemKind,
    PortioningKind,
    get_count_labels,
    get_stock_markers,
    get_unlotted_balances,
    lock_stock_items,
)
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import StockCountItem, StockCountLabel, StockCountRound


def is_semi_prepared(item: StockCountItem) -> bool:
    return item.kind == ItemKind.SEMI_PREPARED.value


def new_label(company_id: uuid.UUID, round_id: uuid.UUID, label: CountLabel, *, expected: bool) -> StockCountLabel:
    return StockCountLabel(
        company_id=company_id, round_id=round_id, portion_id=label.portion_id, lot_id=label.lot_id, lot_code=label.lot_code,
        number=label.number, label=label.label, label_code=label.label_code, portioning=label.portioning.value,
        quantity=label.lot_balance if label.portioning is PortioningKind.WHOLE else label.quantity, expected=expected,
    )  # fmt: skip


async def _unlotted(session: AsyncSession, ctx: SecurityContext, item: StockCountItem) -> Decimal:
    return (await get_unlotted_balances(session, ctx, [item.item_id])).get(item.item_id, Decimal(0))


async def _take(session: AsyncSession, ctx: SecurityContext, item: StockCountItem, round_: StockCountRound) -> None:
    await lock_stock_items(session, ctx, [item.item_id])
    marker = (await get_stock_markers(session, ctx, [item.item_id])).get(item.item_id)
    unlotted, labels = None, []
    if is_semi_prepared(item):
        unlotted = await _unlotted(session, ctx, item)
        labels = (await get_count_labels(session, ctx, [item.item_id]))[item.item_id]
    round_.marker_balance = marker.balance if marker else Decimal(0)
    round_.marker_average_cost = marker.average_cost if marker else None
    round_.marker_entry = marker.entry_number if marker else 0
    round_.marker_unlotted = unlotted
    round_.marked_at = datetime.now(UTC)
    session.add_all(new_label(ctx.company_id, round_.id, label, expected=True) for label in labels)
    await session.flush()


async def _require_unchanged(session: AsyncSession, ctx: SecurityContext, item: StockCountItem, round_: StockCountRound) -> None:
    """The readings of labels move a semi-prepared item during the count and are settled label by
    label (decision 111): only its "Sem lote" counts (D2)."""
    if is_semi_prepared(item):
        changed = await _unlotted(session, ctx, item) != round_.marker_unlotted
    else:
        marker = (await get_stock_markers(session, ctx, [item.item_id])).get(item.item_id)
        changed = (marker.entry_number if marker else 0) != round_.marker_entry
    if changed:
        raise errors.item_moved_while_measuring()


async def ensure_marker(
    session: AsyncSession,
    ctx: SecurityContext,
    item: StockCountItem,
    round_: StockCountRound,
    *,
    parts: bool = False,
    restart: bool = False,
) -> None:
    """Take the marker at the first save of the round. A later save of `parts` refuses when the book
    changed since; `restart` drops everything measured and takes another marker."""
    if restart:
        await repository.clear_round(session, company_id=ctx.company_id, round_id=round_.id)
    if restart or round_.marked_at is None:
        await _take(session, ctx, item, round_)
    elif parts:
        await _require_unchanged(session, ctx, item, round_)
