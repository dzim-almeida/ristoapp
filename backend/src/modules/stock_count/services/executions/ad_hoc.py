"""Ad hoc counts: preview, create and start."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import hold_item_references
from src.modules.stock_count import errors
from src.modules.stock_count.constants import DEFAULT_TIMEZONE
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    ExecutionKind,
    ExecutionStatus,
    Modality,
    StockCountExecution,
)
from src.modules.stock_count.schemas.common import RefOut
from src.modules.stock_count.schemas.executions import (
    CardResponsibleIn,
    CreateExecutionRequest,
    ExecutionOut,
    PreviewGroupOut,
    PreviewOut,
    SelectionBody,
)
from src.modules.stock_count.services import access
from src.modules.stock_count.services.composition import Composition, check_size, compose, covers_cmv
from src.modules.stock_count.services.executions.common import _log
from src.modules.stock_count.services.executions.reading import execution_out, get_or_404
from src.modules.stock_count.services.executions.writing import (
    _guarded,
    _start,
    card_responsible_name,
    freeze,
    responsible_name,
)


async def preview(session: AsyncSession, ctx: SecurityContext, body: SelectionBody) -> PreviewOut:
    """The deduplicated summary before opening (decision 22). Writes nothing."""
    composition = await compose(session, ctx, body)
    return PreviewOut(
        item_count=len(composition.items),
        skipped_inactive=composition.skipped_inactive,
        groups=[
            PreviewGroupOut(
                id=group.group_id or group.inventory_group_id, name=group.name, item_count=len(group.item_ids),
                responsible=RefOut(id=ctx.user_id, name=ctx.name),
            )  # fmt: skip
            for group in composition.groups
        ],
        too_large=composition.too_large,
        closing=await covers_cmv(session, ctx, composition),
    )


async def _card_responsibles(
    session: AsyncSession,
    ctx: SecurityContext,
    cards: list[CardResponsibleIn],
    composition: Composition,
) -> dict[uuid.UUID, tuple[uuid.UUID, str]]:
    """The responsible each card of the body chose, by item group (decision 199). A group that is not a card of
    this count, or repeated: SELECTION_INVALID; the stockist names only himself (decision 13)."""
    known = {group.inventory_group_id for group in composition.groups}
    chosen_groups = [card.item_group_id for card in cards]
    if len(set(chosen_groups)) != len(chosen_groups) or any(group_id not in known for group_id in chosen_groups):
        raise errors.selection_invalid("cards")
    if not access.is_admin(ctx) and any(card.responsible_id != ctx.user_id for card in cards):
        raise errors.execution_action_forbidden()
    names: dict[uuid.UUID, str] = {}
    for card in cards:
        if card.responsible_id not in names:
            names[card.responsible_id] = await card_responsible_name(
                session, ctx, card.responsible_id, invalid=lambda: errors.card_responsible_invalid("cards")
            )
    return {card.item_group_id: (card.responsible_id, names[card.responsible_id]) for card in cards}


async def create_ad_hoc(
    session: AsyncSession, ctx: SecurityContext, body: CreateExecutionRequest, *, corrects: StockCountExecution | None = None,
    late_of: StockCountExecution | None = None,
) -> ExecutionOut:
    """A draft with the frozen composition, or in progress with `start` (D1 and D2). The stockist
    only creates for himself and blind (decisions 13 and 17)."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    if not access.is_admin(ctx):
        if body.modality is Modality.OPEN or (body.responsible_id is not None and body.responsible_id != ctx.user_id):
            raise errors.execution_action_forbidden()
    responsible_id = body.responsible_id or ctx.user_id
    name = await responsible_name(session, ctx, responsible_id)
    composition = await compose(session, ctx, body)
    check_size(composition)
    card_responsibles = await _card_responsibles(session, ctx, body.cards or [], composition)
    execution = StockCountExecution(
        id=uuid.uuid4(), company_id=ctx.company_id, created_by=ctx.user_id, name=body.name, scope=body.scope,
        timezone=DEFAULT_TIMEZONE, modality=(body.modality or Modality.BLIND).value, instructions=body.instructions,
        status=ExecutionStatus.DRAFT.value, responsible_id=responsible_id, responsible_name=name,
        created_by_name=ctx.name, corrects_execution_id=corrects.id if corrects else None,
        kind=ExecutionKind.LATE.value if late_of else ExecutionKind.REGULAR.value,
        closing_execution_id=late_of.id if late_of else None,
    )  # fmt: skip

    async def write() -> None:
        execution.code_number = await repository.next_code_number(session, company_id=ctx.company_id)
        await repository.add_execution(session, execution)
        items = await freeze(session, ctx, execution, composition, card_responsibles)
        if body.start:
            await _start(session, ctx, execution, items)

    await _guarded(session, ctx, write)
    await session.commit()
    _log("stock_count_execution_created", ctx, execution_id=str(execution.id), items=len(composition.items))
    return await execution_out(session, ctx, execution)


async def start(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> ExecutionOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.IN_PROGRESS.value:
        return await execution_out(session, ctx, execution)  # a resend never duplicates (D3)
    if execution.status != ExecutionStatus.DRAFT.value:
        raise errors.execution_status_invalid(execution.status)
    access.require_responsible_or_admin(execution, ctx)
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    await _guarded(session, ctx, lambda: _start(session, ctx, execution, items))
    await session.commit()
    _log("stock_count_execution_started", ctx, execution_id=str(execution.id))
    return await execution_out(session, ctx, execution)
