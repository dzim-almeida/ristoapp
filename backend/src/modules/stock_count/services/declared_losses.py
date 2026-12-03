"""The declared losses seen by the count: the losses tab of Movements (Stock-Count 27; count
decisions 105 to 107 and 138). Read only; declaring, correcting and cancelling stay in the
inventory routes (Inventory 29).

A loss is explained by the first validated count of its item marked at or after it. It is larger
than what left (decision 107) when the losses of that item in that count window add up to more than
the real consumption of the window: the same rule as the report (`consumption_and_losses`).
"""

import uuid
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    DeclaredLossRow,
    LossCause,
    LossRowFilters,
    list_declared_loss_actors,
    list_declared_loss_rows,
)
from src.modules.stock_count.constants import DEFAULT_TIMEZONE, format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import ItemStatus, StockCountExecution
from src.modules.stock_count.database.repository import CountedRound
from src.modules.stock_count.schemas.common import CodeRefOut
from src.modules.stock_count.schemas.declared_losses import (
    DeclaredLossViewAdminOut,
    DeclaredLossViewOut,
    ListDeclaredLossesQuery,
    LossActorOut,
    LossesSummaryAdminOut,
    LossesSummaryOut,
    LossItemViewOut,
    LossSituation,
)
from src.modules.stock_count.services import access
from src.modules.stock_count.services.divergence import CENTS
from src.modules.stock_count.services.report import ItemWindow, consumption_and_losses

_ZERO = Decimal(0)
type _Windows = dict[uuid.UUID, dict[uuid.UUID, ItemWindow]]  # execution id -> item id -> window


def _by_item(rounds: Iterable[CountedRound]) -> dict[uuid.UUID, list[CountedRound]]:
    """Already ordered by item and marker."""
    found: dict[uuid.UUID, list[CountedRound]] = defaultdict(list)
    for round_ in rounds:
        found[round_.item_id].append(round_)
    return found


def _window(rounds: list[CountedRound], index: int) -> ItemWindow:
    """From the previous counted round of the item (or since ever) to this one."""
    previous = rounds[index - 1] if index else None
    return ItemWindow(
        start=previous.marked_at if previous else None, end=rounds[index].marked_at,
        ledger_after=previous.ledger_marker_end if previous else 0, ledger_until=rounds[index].ledger_marker_end,
    )  # fmt: skip


async def _exceeding(session: AsyncSession, ctx: SecurityContext, windows: _Windows) -> set[tuple[uuid.UUID, uuid.UUID]]:
    """(execution id, item id) whose declared losses are larger than what left. One call per
    execution (§6.1 item 3)."""
    found = set()
    for execution_id, items in windows.items():
        for item_id, (real, lost) in (await consumption_and_losses(session, ctx, items)).items():
            if lost > _ZERO and lost > real:
                found.add((execution_id, item_id))
    return found


def _out(
    row: DeclaredLossRow, admin: bool, situation: LossSituation, count: CountedRound | None
) -> DeclaredLossViewOut | DeclaredLossViewAdminOut:
    fields = dict(
        id=row.loss_id,
        item=LossItemViewOut(id=row.item_id, name=row.item_name, unit=row.item_unit, category_name=row.category_name),
        quantity=row.quantity, unit=row.unit, cause=row.cause, occurred_at=row.occurred_at, notes=row.notes,
        actor_id=row.actor_id, actor_name=row.actor_name, from_device=row.from_device,
        reference=CodeRefOut(id=row.reference_id, code=row.reference_code) if row.reference_id else None,
        created_at=row.created_at, can_edit=row.can_edit, situation=situation,
        count=CodeRefOut(id=count.execution_id, code=format_code(count.code_number)) if count else None,
        cancelled_at=row.cancelled_at, cancelled_by_name=row.cancelled_by_name,
    )  # fmt: skip
    if admin:
        return DeclaredLossViewAdminOut(**fields, estimated_value=row.estimated_value)
    return DeclaredLossViewOut(**fields)


async def list_losses(
    session: AsyncSession, ctx: SecurityContext, query: ListDeclaredLossesQuery
) -> tuple[list[DeclaredLossViewOut], int]:
    filters = LossRowFilters(
        search=query.search, item_id=query.item_id, actor_id=query.actor_id, cause=query.cause,
        occurred_from=query.occurred_from, occurred_to=query.occurred_to, include_cancelled=True,
    )  # fmt: skip
    rows, total = await list_declared_loss_rows(session, ctx, filters, offset=query.offset, limit=query.page_size)
    live = [row for row in rows if row.cancelled_at is None]
    rounds = _by_item(
        await repository.counted_rounds_of_items(session, company_id=ctx.company_id, item_ids={row.item_id for row in live})
    )
    explained: dict[uuid.UUID, CountedRound] = {}
    windows: _Windows = defaultdict(dict)
    for row in live:
        item_rounds = rounds.get(row.item_id, [])
        index = bisect_left([round_.marked_at for round_ in item_rounds], row.occurred_at)  # first marker >= the loss
        if index < len(item_rounds):
            explained[row.loss_id] = round_ = item_rounds[index]
            windows[round_.execution_id][row.item_id] = _window(item_rounds, index)
    exceeding = await _exceeding(session, ctx, windows)
    admin = access.is_admin(ctx)
    outs = []
    for row in rows:
        count = explained.get(row.loss_id)
        if row.cancelled_at is not None:
            situation = LossSituation.CANCELLED
        elif count is None:
            situation = LossSituation.OPEN
        elif (count.execution_id, row.item_id) in exceeding:
            situation = LossSituation.EXCEEDS
        else:
            situation = LossSituation.COUNTED
        outs.append(_out(row, admin, situation, count))
    return outs, total


def _month(now: datetime) -> tuple[datetime, datetime]:
    """The current month, local time: [first day, first day of the next one)."""
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    following = start.replace(year=start.year + 1, month=1) if start.month == 12 else start.replace(month=start.month + 1)
    return start, following


def _top_cause(rows: Iterable[DeclaredLossRow]) -> LossCause | None:
    """The most frequent; a tie goes to the first of LossCause."""
    counts = Counter(row.cause for row in rows)
    best = max(counts.values(), default=0)
    return next((cause for cause in LossCause if counts[cause] == best), None) if best else None


async def _exceeding_count(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> int:
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    counted = {item.item_id for item in items if item.status == ItemStatus.COUNTED.value}
    rounds = _by_item(await repository.counted_rounds_of_items(session, company_id=ctx.company_id, item_ids=counted))
    windows: dict[uuid.UUID, ItemWindow] = {}
    for item_id, item_rounds in rounds.items():
        index = next((i for i, round_ in enumerate(item_rounds) if round_.execution_id == execution.id), None)
        if index is not None:  # a round of a count validated before the markers has no window
            windows[item_id] = _window(item_rounds, index)
    return len(await _exceeding(session, ctx, {execution.id: windows}))


async def get_summary(session: AsyncSession, ctx: SecurityContext) -> LossesSummaryOut:
    last = await repository.last_completed_execution(session, company_id=ctx.company_id)
    since = last.cut if last is not None else None
    rows, _ = await list_declared_loss_rows(session, ctx, LossRowFilters(occurred_from=since))
    opened = [row for row in rows if since is None or row.occurred_at > since]  # occurred_from is inclusive
    start, end = _month(datetime.now(ZoneInfo(DEFAULT_TIMEZONE)))
    month, _ = await list_declared_loss_rows(session, ctx, LossRowFilters(occurred_from=start, occurred_to=end))
    fields = dict(
        since=since, open_count=len(opened), open_items=len({row.item_id for row in opened}),
        top_cause=_top_cause(month), month=start.strftime("%Y-%m"),
        exceeding_count=await _exceeding_count(session, ctx, last) if last is not None else 0,
        last_count=CodeRefOut(id=last.id, code=format_code(last.code_number)) if last is not None else None,
        actors=[LossActorOut(id=actor_id, name=name) for actor_id, name in await list_declared_loss_actors(session, ctx)],
    )  # fmt: skip
    if access.is_admin(ctx):
        value = sum((row.estimated_value or _ZERO for row in opened), _ZERO).quantize(CENTS)
        return LossesSummaryAdminOut(**fields, open_value=value)
    return LossesSummaryOut(**fields)
