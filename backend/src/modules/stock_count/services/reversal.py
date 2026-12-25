"""Reverse a validated count, as a whole (Stock-Count 17; write-off decisions 56 to 58, count
decision 129).

The inventory undoes every line the validation wrote, with the labels; the count stays completed
and immutable, marked as reversed, and keeps what it wrote as history (D2).
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext, verify_user_password
from src.modules.inventory.public import (
    CountReversalBalanceError,
    CountReversalConflictError,
    CountReversalLabelError,
    CountSupersededError,
    ItemLineage,
    StockOrigin,
    StockReference,
    get_item_lineage,
    hold_item_references,
    lock_stock_items,
    reverse_stock_count,
)
from src.modules.stock_count import errors
from src.modules.stock_count.constants import REASON_MAX_LENGTH, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import EventType, ExecutionStatus, ItemStatus, StockCountItem
from src.modules.stock_count.schemas.executions import ExecutionOut
from src.modules.stock_count.schemas.results import ReversalRequest
from src.modules.stock_count.services import closings
from src.modules.stock_count.services.lineage import latest, spread
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions import execution_out, get_or_404

logger = logging.getLogger(__name__)


def _names(items: list[StockCountItem], stock_item_ids) -> list[str]:
    ids = set(stock_item_ids)
    return [item.item_name for item in items if item.item_id in ids]


def require_same_unit(items: list[StockCountItem], lineage: ItemLineage) -> None:
    """The numbers of the count are in a unit that an item replaced since no longer has (Stock-Count 44 D3)."""
    replaced = [item.item_name for item in items if lineage.newest(item.item_id) != item.item_id]
    if replaced:
        raise errors.count_item_replaced(replaced)


async def reverse(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: ReversalRequest) -> ExecutionOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    execution = await get_or_404(session, ctx, execution_id, for_update=True)  # one reversal at a time
    if execution.status != ExecutionStatus.COMPLETED.value:
        raise errors.execution_status_invalid(execution.status)
    if execution.reversed_at is not None:
        raise errors.count_already_reversed()
    # Before reading the stock: Argon2 is slow and a wrong password reads nothing (D4)
    if not await verify_user_password(session, user_id=ctx.user_id, company_id=ctx.company_id, password=body.password):
        logger.warning(
            "stock_count_reversal_password_rejected",
            extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id)},
        )
        raise errors.invalid_password()
    items = [
        item
        for item in await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
        if item.status == ItemStatus.COUNTED.value
    ]
    stock_item_ids = [item.item_id for item in items]
    lineage = await get_item_lineage(session, ctx)
    require_same_unit(items, lineage)
    # A validation of a later count locks the same items: it either commits before this check sees
    # it, or it waits and then finds this reversal after its marker (a recount)
    await lock_stock_items(session, ctx, stock_item_ids)
    rounds = await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=[item.id for item in items])
    markers = {item.item_id: rounds[item.id].marked_at for item in items if rounds[item.id].marked_at is not None}
    later = await repository.later_counts(session, company_id=ctx.company_id, execution_id=execution.id, markers=markers)
    if later:
        raise errors.count_superseded(_names(items, later))
    # The first count of a new item gives back the last one of the item it came from (Stock-Count 44)
    marked = await repository.previous_marked_at(
        session, company_id=ctx.company_id, stock_item_ids=spread(dict.fromkeys(stock_item_ids), lineage), execution_id=execution.id
    )
    previous = latest(marked, lineage, stock_item_ids, key=lambda moment: moment)
    code = format_code(execution.code_number)
    try:
        reversal = await reverse_stock_count(
            session, ctx, StockReference(origin=StockOrigin.STOCK_COUNT, id=execution.id, code=code),
            reason=f"Estorno da contagem {code}: {body.reason}"[:REASON_MAX_LENGTH],
            previous_counted_at={item_id: previous.get(item_id) for item_id in stock_item_ids},
        )  # fmt: skip
    except CountReversalConflictError:
        raise errors.count_already_reversed() from None
    except CountSupersededError as exc:
        raise errors.count_superseded(_names(items, exc.item_ids)) from None
    except CountReversalBalanceError as exc:
        raise errors.count_reversal_balance(_names(items, exc.item_ids)) from None
    except CountReversalLabelError as exc:
        labels = await repository.label_names(
            session, company_id=ctx.company_id, execution_id=execution.id, portion_ids=exc.portion_ids
        )
        raise errors.count_reversal_labels(labels) from None
    execution.reversed_at, execution.reversed_by, execution.reversed_by_name = datetime.now(UTC), ctx.user_id, ctx.name
    execution.reversal_reason = body.reason
    await closings.on_reversal(session, ctx, execution)
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.REVERSED, reason=body.reason,
        details={"items": len(items), "lines": len(reversal.lines)},
    )  # fmt: skip
    await session.commit()
    logger.info(
        "stock_count_execution_reversed",
        extra={
            "company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id),
            "lines": len(reversal.lines),
        },
    )  # fmt: skip
    return await execution_out(session, ctx, execution)
