"""Cards of a count (remodeling decisions 189 and 194): the card of each item and the submission and reopening of a card
(Stock-Count 50 §6.5 and §6.6, Stock-Count 71). A card is the group frozen in the execution."""

import logging
import uuid
from collections.abc import Collection
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EventType,
    ExecutionStatus,
    ItemStatus,
    RoundStatus,
    StockCountExecution,
    StockCountExecutionGroup,
)
from src.modules.stock_count.schemas.executions import AssignCardRequest, CookExecutionOut, ExecutionOut
from src.modules.stock_count.services import access, movement_check
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions import (
    WORKING_STATUSES,
    card_responsible_name,
    execution_out,
    execution_out_for,
    get_or_404,
)

logger = logging.getLogger(__name__)


async def home_cards(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, count_item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockCountExecutionGroup]:
    """The card of each item: the one of the lowest position that holds it (§6.1). An item of no card
    (a count by items or categories) is absent."""
    return await repository.home_cards(
        session, company_id=ctx.company_id, execution_id=execution_id, count_item_ids=count_item_ids
    )


async def cards_of_user(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID
) -> list[StockCountExecutionGroup]:
    """The caller's cards in the execution, in the frozen order."""
    cards = await repository.cards_of_execution(session, company_id=ctx.company_id, execution_id=execution_id)
    return [card for card in cards if card.responsible_id == ctx.user_id]


async def submit_card(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, card_id: uuid.UUID
) -> ExecutionOut | CookExecutionOut:
    """Close the open rounds of the card's items with the marker of now and record the submission
    (decision 194). The execution stays in progress; the cut is the admin's finalization (Stock-Count 51)."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    card = await repository.get_card(
        session, company_id=ctx.company_id, execution_id=execution.id, card_id=card_id, for_update=True
    )
    if card is None:
        raise errors.card_not_found()
    access.require_can_submit_card(card, ctx)
    if execution.status != ExecutionStatus.IN_PROGRESS.value:
        raise errors.execution_status_invalid(execution.status)
    if card.submitted_at is not None:
        return await execution_out_for(session, ctx, execution)  # a resend writes nothing
    items = await repository.items_of_home_card(
        session, company_id=ctx.company_id, execution_id=execution.id, card_id=card.id
    )
    countable = [item for item in items if item.status != ItemStatus.EXCLUDED.value]
    pending = [item.item_name for item in countable if item.status == ItemStatus.PENDING.value]
    if pending:
        raise errors.items_pending(pending)
    rounds = await repository.live_rounds(
        session, company_id=ctx.company_id, count_item_ids=[item.id for item in countable], for_update=True
    )
    by_item = {item.id: item for item in countable}
    opened = [
        (round_, by_item[round_.count_item_id].item_id) for round_ in rounds.values() if round_.status == RoundStatus.OPEN.value
    ]
    checks = await movement_check.check(session, ctx, opened)
    now = datetime.now(UTC)
    # All or nothing: a failure leaves every round open and the card unsent
    async with session.begin_nested():
        for round_, _ in opened:
            result = checks[round_.id]
            round_.ledger_marker_end, round_.moved_during_count = result.marker_now, result.moved
            round_.status, round_.submitted_at = RoundStatus.SUBMITTED.value, now
        card.submitted_at, card.submitted_by, card.submitted_by_name = now, ctx.user_id, ctx.name
        await record_event(
            session, ctx, execution_id=execution.id, event_type=EventType.SUBMITTED,
            details={"card": card.group_name, "items": len(countable)},
        )  # fmt: skip
    await session.commit()
    logger.info(
        "stock_count_card_submitted",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id), "card_id": str(card.id)},
    )
    return await execution_out_for(session, ctx, execution)


async def reopen_card(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, card_id: uuid.UUID
) -> ExecutionOut | CookExecutionOut:
    """Take a submitted card back while the count is not finalized (Stock-Count 71). Only the rounds closed by
    its last submission open again: they carry the card's `submitted_at`, so what a recount did not ask for
    stays closed. Measurements, labels and stock markers stay. Same lock order as the submission."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    card = await repository.get_card(
        session, company_id=ctx.company_id, execution_id=execution.id, card_id=card_id, for_update=True
    )
    if card is None:
        raise errors.card_not_found()
    access.require_can_submit_card(card, ctx)
    if execution.status != ExecutionStatus.IN_PROGRESS.value:
        raise errors.execution_status_invalid(execution.status)
    if card.submitted_at is None:
        return await execution_out_for(session, ctx, execution)  # a resend writes nothing
    items = await repository.items_of_home_card(
        session, company_id=ctx.company_id, execution_id=execution.id, card_id=card.id
    )
    rounds = await repository.live_rounds(
        session,
        company_id=ctx.company_id,
        count_item_ids=[item.id for item in items if item.status != ItemStatus.EXCLUDED.value],
        for_update=True,
    )
    for round_ in rounds.values():
        if round_.submitted_at == card.submitted_at:
            round_.status, round_.submitted_at = RoundStatus.OPEN.value, None
            round_.ledger_marker_end, round_.moved_during_count = None, False
    clear_submission([card])
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.CARD_REOPENED,
        details={"card": card.group_name},
    )  # fmt: skip
    await session.commit()
    logger.info(
        "stock_count_card_reopened",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id), "card_id": str(card.id)},
    )
    return await execution_out_for(session, ctx, execution)


async def reassign_cards(
    session: AsyncSession,
    ctx: SecurityContext,
    execution: StockCountExecution,
    cards: Collection[StockCountExecutionGroup],
    responsible_id: uuid.UUID,
    *,
    invalid=errors.card_responsible_invalid,
) -> None:
    """Give each card to the responsible (an able admin, stockist or cook), with one `assigned` event per card
    that changes; a card that already belongs to him changes nothing. The measurements already written keep
    their author (decision 12)."""
    name = await card_responsible_name(session, ctx, responsible_id, invalid=invalid)
    for card in cards:
        if card.responsible_id == responsible_id:
            continue
        previous = card.responsible_name
        card.responsible_id, card.responsible_name = responsible_id, name
        await record_event(
            session, ctx, execution_id=execution.id, event_type=EventType.ASSIGNED,
            details={"card": card.group_name, "from": previous, "to": name},
        )  # fmt: skip
        logger.info(
            "stock_count_card_assigned",
            extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id), "card_id": str(card.id)},
        )


def clear_submission(cards: Collection[StockCountExecutionGroup]) -> None:
    """The card goes back to its responsible: the three columns together (CHECK `submitted_triple`). Used by the
    recount (decision 195), which leaves the other cards as they are, and by the reopening."""
    for card in cards:
        card.submitted_at = card.submitted_by = card.submitted_by_name = None


async def assign_card(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, card_id: uuid.UUID, body: AssignCardRequest
) -> ExecutionOut:
    """The admin gives a card that is not submitted to someone, or takes it with his own id (decision 196)."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)  # serializes with the finalization
    card = await repository.get_card(
        session, company_id=ctx.company_id, execution_id=execution.id, card_id=card_id, for_update=True
    )
    if card is None:
        raise errors.card_not_found()
    if execution.status not in WORKING_STATUSES:
        raise errors.execution_status_invalid(execution.status)
    if card.submitted_at is not None:
        raise errors.card_already_submitted()
    await reassign_cards(session, ctx, execution, [card], body.responsible_id)
    await session.commit()
    return await execution_out(session, ctx, execution)
