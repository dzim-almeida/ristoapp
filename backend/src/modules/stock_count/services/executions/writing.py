"""Writing helpers: the responsible, the frozen composition, the first rounds, the start and the
guard that turns constraint violations into the module errors."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext, get_active_member_by_user
from src.modules.inventory.public import get_stock_markers
from src.modules.stock_count import errors
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EXECUTION_OPEN_CLOSING_INDEX,
    EventType,
    ExecutionKind,
    ExecutionStatus,
    RoundKind,
    RoundStatus,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountItem,
    StockCountRound,
)
from src.modules.stock_count.services.composition import Composition, covers_cmv_ids
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions.common import CARD_RESPONSIBLE_ROLES, RESPONSIBLE_ROLES, _ITEM_FK, _constraint, _now


async def responsible_name(
    session: AsyncSession, ctx: SecurityContext, user_id: uuid.UUID, *, invalid=errors.responsible_invalid
) -> str:
    """The name of an able admin or stockist of the company; anything else is refused alike."""
    member = await get_active_member_by_user(session, company_id=ctx.company_id, user_id=user_id)
    if member is None or member.role not in RESPONSIBLE_ROLES:
        raise invalid()
    return member.name


async def card_responsible_name(
    session: AsyncSession, ctx: SecurityContext, user_id: uuid.UUID, *, invalid=errors.card_responsible_invalid
) -> str:
    """The name of an able admin, stockist or cook of the company (decision 189)."""
    member = await get_active_member_by_user(session, company_id=ctx.company_id, user_id=user_id)
    if member is None or member.role not in CARD_RESPONSIBLE_ROLES:
        raise invalid()
    return member.name


def _card_responsible(
    execution: StockCountExecution, responsibles: dict[uuid.UUID, tuple[uuid.UUID, str]] | None, frozen
) -> tuple[uuid.UUID, str]:
    chosen = (responsibles or {}).get(frozen.inventory_group_id)
    return chosen or (execution.responsible_id, execution.responsible_name)


async def freeze(
    session: AsyncSession,
    ctx: SecurityContext,
    execution: StockCountExecution,
    composition: Composition,
    responsibles: dict[uuid.UUID, tuple[uuid.UUID, str]] | None = None,
) -> list[StockCountItem]:
    """Write the frozen composition: groups, one item per stock item with its copies (decision 23)
    and which items each group brings. `responsibles` gives the id and name of each card by item group
    (decision 199); a card without an entry takes the execution's responsible."""
    items = [
        StockCountItem(
            id=uuid.uuid4(), company_id=ctx.company_id, execution_id=execution.id, item_id=info.id, position=position,
            item_name=info.name, item_sku=info.sku, category_name=info.category, kind=info.kind.value,
            unit=info.unit.value, base_unit=info.base_unit.value, status="pending",
        )  # fmt: skip
        for position, info in enumerate(composition.items)
    ]
    by_item = {item.item_id: item.id for item in items}
    groups = [
        StockCountExecutionGroup(
            id=uuid.uuid4(), company_id=ctx.company_id, execution_id=execution.id, group_id=frozen.group_id,
            inventory_group_id=frozen.inventory_group_id, group_name=frozen.name, position=position,
            responsible_id=responsible[0], responsible_name=responsible[1],
        )  # fmt: skip
        for position, frozen in enumerate(composition.groups)
        for responsible in [_card_responsible(execution, responsibles, frozen)]
    ]
    links = [
        {"company_id": ctx.company_id, "execution_group_id": group.id, "count_item_id": by_item[item_id], "position": position}
        for group, frozen in zip(groups, composition.groups, strict=True)
        for position, item_id in enumerate(frozen.item_ids)
    ]
    await repository.add_frozen(session, groups=groups, items=items, links=links)
    return items


async def open_first_rounds(session: AsyncSession, ctx: SecurityContext, items: list[StockCountItem]) -> None:
    """Round 1 of each item with the stock reference and the ledger marker of now (decision 6), read
    in one statement."""
    markers = await get_stock_markers(session, ctx, [item.item_id for item in items])
    now = _now()
    rounds = []
    for item in items:
        marker = markers.get(item.item_id)
        rounds.append(
            StockCountRound(
                company_id=ctx.company_id, count_item_id=item.id, number=1, kind=RoundKind.INITIAL.value,
                status=RoundStatus.OPEN.value, reference_balance=marker.balance if marker else 0,
                reference_average_cost=marker.average_cost if marker else None,
                ledger_marker_start=marker.entry_number if marker else 0, reference_taken_at=now, started_at=now,
            )  # fmt: skip
        )
    await repository.add_rounds(session, rounds)


async def _classify(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, items: list[StockCountItem]
) -> None:
    """The kind is set when the count starts (D1): the frozen items against what is countable now.
    A late count keeps its kind. One closing is open per company (D4)."""
    if execution.kind == ExecutionKind.LATE.value:
        return
    if not await covers_cmv_ids(session, ctx, {item.item_id for item in items}):
        execution.kind = ExecutionKind.REGULAR.value
        return
    open_closing = await repository.get_open_closing(session, company_id=ctx.company_id)
    if open_closing is not None and open_closing.id != execution.id:
        raise errors.closing_already_open(format_code(open_closing.code_number))
    execution.kind = ExecutionKind.CLOSING.value


async def _start(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, items: list[StockCountItem]) -> None:
    await _classify(session, ctx, execution, items)
    await open_first_rounds(session, ctx, items)
    # Status and its columns together, after every read (autoflush learning of 2026-10-29)
    execution.status = ExecutionStatus.IN_PROGRESS.value
    execution.started_at = _now()
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.STARTED,
        details={"scope": execution.scope, "modality": execution.modality, "items": len(items), "responsible": execution.responsible_name},
    )  # fmt: skip


async def _guarded(session: AsyncSession, ctx: SecurityContext, write) -> None:
    """Run the writes in a savepoint: an item that vanished meanwhile becomes SELECTION_INVALID, a
    second closing started at the same time becomes CLOSING_ALREADY_OPEN, and the counter number
    goes back with everything else."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        constraint = _constraint(exc)
        if constraint == _ITEM_FK:
            raise errors.selection_invalid() from None
        if constraint == EXECUTION_OPEN_CLOSING_INDEX:
            raced = await repository.get_open_closing(session, company_id=ctx.company_id)
            if raced is not None:
                raise errors.closing_already_open(format_code(raced.code_number)) from None
        raise
