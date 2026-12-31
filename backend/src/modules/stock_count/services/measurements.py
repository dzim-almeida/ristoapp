"""Measure, exclude and submit (Stock-Count 05 §6.1 to §6.3).

Only the effective responsible measures (decision 12); the item version stops silent losses
between two tabs (decision 26); the blind count never carries the expected balance (decision 8).
"""

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    BaseUnit,
    Unit,
    factor_to_base,
    get_item_packages,
    hold_item_references,
    is_compatible,
    normalize_name,
    to_base,
    to_display,
)
from src.modules.stock_count import errors
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EventType,
    ExecutionStatus,
    ItemStatus,
    Modality,
    RoundStatus,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountItem,
    StockCountMeasurement,
    StockCountRound,
)
from src.modules.stock_count.schemas.common import RefOut
from src.modules.stock_count.schemas.executions import ExecutionOut, FinalizeRequest
from src.modules.stock_count.schemas.items import (
    CookItemOut,
    ExcludedOut,
    ExcludeItemRequest,
    ExecutionStatusRefOut,
    ItemInfoOut,
    ItemOpenOut,
    ItemOut,
    ListItemsQuery,
    MeasurementOut,
    PackageOut,
    SaveMeasurementsRequest,
)
from src.modules.stock_count.services import (
    access,
    cards,
    markers,
    movement_check,
    review_draft,
    sales_day,
)
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions import execution_out, get_or_404

logger = logging.getLogger(__name__)

QUANTITY_PLACES = Decimal("0.001")
FACTOR_PLACES = Decimal("0.0001")
EXCLUDABLE_STATUSES = (ExecutionStatus.IN_PROGRESS.value, ExecutionStatus.AWAITING_VALIDATION.value)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _unit_label(unit: Unit) -> str:
    return "L" if unit is Unit.L else unit.value


def _is_exact_in_base(quantity: Decimal, base: BaseUnit) -> bool:
    """Whole grams and milliliters; units with up to 3 places (the ledger's rule, decision 28)."""
    if base is BaseUnit.UN:
        return quantity == quantity.quantize(QUANTITY_PLACES)
    return quantity == quantity.to_integral_value()


def require_exact(quantity: Decimal, base: BaseUnit, field: str) -> None:
    if not _is_exact_in_base(quantity, base):
        message = "Use até 3 casas decimais." if base is BaseUnit.UN else "Use gramas ou mililitros inteiros."
        raise errors.measurement_invalid(message, field)


def shows_expected(execution: StockCountExecution) -> bool:
    """Only an open count, while it is being measured, shows the expected balance (decision 8)."""
    return execution.modality == Modality.OPEN.value and execution.status == ExecutionStatus.IN_PROGRESS.value


# --- reading ----------------------------------------------------------------------------------


async def item_outs(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, items: list[StockCountItem]
) -> list[CookItemOut]:
    """The items with their live round, parts, groups, packages and other open counts, in a fixed
    number of queries. The cook gets `CookItemOut` always (decision 190)."""
    ids = [item.id for item in items]
    rounds = await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=ids)
    parts = await repository.measurements_of_rounds(
        session, company_id=ctx.company_id, round_ids=[round_.id for round_ in rounds.values()]
    )
    groups = await repository.groups_of_items(session, company_id=ctx.company_id, count_item_ids=ids)
    inventory_ids = [item.item_id for item in items]
    packages = await get_item_packages(session, ctx, inventory_ids)
    cook = access.is_cook(ctx)
    # The cook never sees the other open counts (decision 190); his items name only his own cards
    others = (
        {}
        if cook
        else await repository.other_open_executions(
            session, company_id=ctx.company_id, inventory_item_ids=inventory_ids, except_execution_id=execution.id
        )
    )
    own_cards = {card.id for card in await cards.cards_of_user(session, ctx, execution.id)} if cook else set()
    round_ids = [round_.id for round_ in rounds.values()]
    labels_read = await repository.labels_read_counts(session, company_id=ctx.company_id, round_ids=round_ids)
    pots_weighed = await repository.pots_weighed_counts(session, company_id=ctx.company_id, round_ids=round_ids)
    open_count = shows_expected(execution)
    result: list[CookItemOut] = []
    for item in items:
        round_ = rounds.get(item.id)
        own_parts = parts.get(round_.id, []) if round_ else []
        display = Unit(item.unit)
        fields = {
            "id": item.id,
            "position": item.position,
            "item": ItemInfoOut(
                id=item.item_id, name=item.item_name, sku=item.item_sku, category=item.category_name, kind=item.kind,
                unit=item.unit, base_unit=item.base_unit,
                packages=[
                    PackageOut(id=package.id, name=package.name, factor=package.factor.quantize(FACTOR_PLACES))
                    for package in packages.get(item.item_id, [])
                    if package.is_active
                ],
            ),  # fmt: skip
            "status": item.status,
            "version": item.version,
            "groups": [RefOut(id=group_id, name=name) for group_id, name in groups[item.id] if not cook or group_id in own_cards],
            "measurements": [
                MeasurementOut(
                    id=part.id, position=part.position, quantity=part.input_quantity.quantize(QUANTITY_PLACES),
                    unit=part.input_unit, package=RefOut(id=part.package_id, name=part.package_name) if part.package_id else None,
                    applied_factor=part.applied_factor.quantize(FACTOR_PLACES), created_by_name=part.created_by_name,
                    created_at=part.created_at,
                )  # fmt: skip
                for part in own_parts
            ],
            "total": to_display(sum((part.base_quantity for part in own_parts), Decimal(0)), display) if own_parts else None,
            "excluded": ExcludedOut(reason=item.excluded_reason, by=item.excluded_by_name, at=item.excluded_at)
            if item.status == ItemStatus.EXCLUDED.value
            else None,
            "measured_at": round_.marked_at if round_ else None,
            "labels_read": labels_read.get(round_.id, 0) if round_ else 0,
            "pots_weighed": pots_weighed.get(round_.id, 0) if round_ else 0,
            "moved_during_count": bool(round_ and round_.moved_during_count),
        }
        if cook:
            result.append(CookItemOut(**fields))
            continue
        fields["other_executions"] = [
            ExecutionStatusRefOut(id=other.id, code=format_code(other.code_number), status=other.status)
            for other in others.get(item.item_id, [])
        ]
        if open_count and round_ is not None:
            expected = round_.reference_balance if round_.marker_balance is None else round_.marker_balance
            result.append(ItemOpenOut(**fields, expected=to_display(expected, display)))
        else:
            result.append(ItemOut(**fields))
    return result


async def list_items(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, query: ListItemsQuery
) -> tuple[list[CookItemOut], int]:
    execution = await get_or_404(session, ctx, execution_id)
    own_item_ids = None
    if access.is_cook(ctx):
        mine = await cards.cards_of_user(session, ctx, execution.id)
        if query.group_id is not None and query.group_id not in {card.id for card in mine}:
            raise errors.card_not_yours()
        own_item_ids = await repository.items_of_home_cards_of(
            session, company_id=ctx.company_id, execution_id=execution.id, user_id=ctx.user_id
        )
    items, total = await repository.list_items(
        session,
        company_id=ctx.company_id,
        execution_id=execution.id,
        group_id=query.group_id,
        status=query.status.value if query.status else None,
        normalized_search=normalize_name(query.search) if query.search else None,
        raw_search=query.search,
        moved=query.moved,
        offset=query.offset,
        limit=query.page_size,
        count_item_ids=own_item_ids,
    )
    return await item_outs(session, ctx, execution, items), total


async def item_or_404(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, item_id: uuid.UUID, *, for_update: bool = False
) -> StockCountItem:
    item = await repository.get_item(
        session, company_id=ctx.company_id, execution_id=execution.id, item_id=item_id, for_update=for_update
    )
    if item is None:
        raise errors.item_not_found()
    return item


async def home_card_of(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, item: StockCountItem
) -> StockCountExecutionGroup | None:
    return (await cards.home_cards(session, ctx, execution.id, [item.id])).get(item.id)


async def get_item(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID
) -> CookItemOut:
    execution = await get_or_404(session, ctx, execution_id)
    item = await item_or_404(session, ctx, execution, item_id)
    access.require_can_read_card(await home_card_of(session, ctx, execution, item), ctx)
    return (await item_outs(session, ctx, execution, [item]))[0]


# --- measuring --------------------------------------------------------------------------------


async def _parts(
    session: AsyncSession, ctx: SecurityContext, item: StockCountItem, round_id: uuid.UUID, body: SaveMeasurementsRequest
) -> list[StockCountMeasurement]:
    """Validate and convert each part (decisions 5 and 28): the first failure answers, with the
    field at its position. No silent rounding."""
    base = BaseUnit(item.base_unit)
    packages = {package.id: package for package in (await get_item_packages(session, ctx, [item.item_id])).get(item.item_id, [])}
    rows = []
    for position, part in enumerate(body.measurements):
        field = f"measurements.{position}"
        package = None
        if part.unit is not None:
            if not is_compatible(part.unit, base):
                raise errors.measurement_invalid(
                    f"A unidade {_unit_label(part.unit)} não combina com o insumo ({base.value}).", f"{field}.unit"
                )
            factor = factor_to_base(part.unit)
        else:
            package = packages.get(part.package_id)
            if package is None:
                raise errors.measurement_invalid("Fardo inválido.", f"{field}.package_id")
            if not package.is_active:
                raise errors.measurement_invalid("Fardo inativo.", f"{field}.package_id")
            factor = package.factor
        base_quantity = to_base(part.quantity, factor)
        require_exact(base_quantity, base, f"{field}.quantity")
        rows.append(
            StockCountMeasurement(
                company_id=ctx.company_id, created_by=ctx.user_id, round_id=round_id, position=position,
                input_quantity=part.quantity, input_unit=part.unit.value if part.unit else None,
                package_id=package.id if package else None, package_name=package.name if package else None,
                applied_factor=factor, base_quantity=base_quantity, created_by_name=ctx.name,
            )  # fmt: skip
        )
    return rows


async def measurable(
    session: AsyncSession,
    ctx: SecurityContext,
    execution_id: uuid.UUID,
    item_id: uuid.UUID,
    *,
    version: int | None = None,
) -> tuple[StockCountItem, StockCountRound]:
    """The item, locked, with its open round, for its responsible to measure (decision 12). The round
    lock serializes with the submission, which locks the same rounds before closing them."""
    execution = await get_or_404(session, ctx, execution_id)
    if execution.status != ExecutionStatus.IN_PROGRESS.value:
        raise errors.execution_status_invalid(execution.status)
    item = await item_or_404(session, ctx, execution, item_id, for_update=True)
    access.require_card_responsible(await home_card_of(session, ctx, execution, item), execution, ctx)
    if item.status == ItemStatus.EXCLUDED.value:
        raise errors.item_excluded()
    if version is not None and version != item.version:
        raise errors.item_version_conflict()
    rounds = await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=[item.id], for_update=True)
    round_ = rounds.get(item.id)
    if round_ is None or round_.status != RoundStatus.OPEN.value:
        raise errors.item_not_editable()
    return item, round_


async def save_measurements(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID, body: SaveMeasurementsRequest
) -> CookItemOut:
    """Replace the parts of the item's open round (D1). A stale version is ITEM_VERSION_CONFLICT;
    the answer carries no current value: the screen reads the item again (D6). The first save takes
    the marker of the item; a book changed since then asks for a restart (decision 108)."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    item, round_ = await measurable(session, ctx, execution_id, item_id, version=body.version)
    if not body.measurements and not markers.is_semi_prepared(item):
        raise errors.measurement_invalid("Informe ao menos uma medição.", "measurements")
    rows = await _parts(session, ctx, item, round_.id, body)
    await markers.ensure_marker(session, ctx, item, round_, parts=True, restart=body.restart)
    await repository.replace_measurements(session, company_id=ctx.company_id, round_id=round_.id, rows=rows)
    item.status = ItemStatus.COUNTED.value
    item.version += 1
    await session.commit()
    execution = await get_or_404(session, ctx, execution_id)
    return (await item_outs(session, ctx, execution, [item]))[0]


async def exclude_item(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID, body: ExcludeItemRequest
) -> ItemOut:
    """The admin excludes an item with a reason (decision 24); parts and rounds stay (D7). The
    execution lock keeps an exclusion and a submission from crossing."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status not in EXCLUDABLE_STATUSES:
        raise errors.execution_status_invalid(execution.status)
    item = await item_or_404(session, ctx, execution, item_id, for_update=True)
    if item.status == ItemStatus.EXCLUDED.value:
        return (await item_outs(session, ctx, execution, [item]))[0]
    if body.version != item.version:
        raise errors.item_version_conflict()
    if execution.status == ExecutionStatus.AWAITING_VALIDATION.value:
        # In the review, the count keeps at least one item: with none left there is nothing to validate
        items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
        if not any(other.id != item.id and other.status != ItemStatus.EXCLUDED.value for other in items):
            raise errors.last_item_cannot_be_excluded()
    # Status and its columns together (exclusion_consistent)
    item.status = ItemStatus.EXCLUDED.value
    item.excluded_at, item.excluded_by, item.excluded_by_name = datetime.now(UTC), ctx.user_id, ctx.name
    item.excluded_reason = body.reason
    item.version += 1
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.ITEM_EXCLUDED, count_item_id=item.id,
        reason=body.reason, details={"name": item.item_name},
    )  # fmt: skip
    await review_draft.drop_items(session, ctx, execution.id, [item.id], new_version=False)
    await session.commit()
    _log("stock_count_item_excluded", ctx, execution_id=str(execution.id), item_id=str(item.id))
    return (await item_outs(session, ctx, execution, [item]))[0]


async def submit(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: FinalizeRequest | None = None
) -> ExecutionOut:
    """The admin's finalization (remodeling decision 193): every card submitted, then the open rounds left
    (items without a card) close with the marker of now and the count goes to validation. The cut is the
    first finalization (204); a recount never moves it (119). A movement marks the item but never blocks
    (decision 6, D8). The body may carry the last day of sales of a closing (sales decision 205)."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.AWAITING_VALIDATION.value:
        return await execution_out(session, ctx, execution)
    if execution.status != ExecutionStatus.IN_PROGRESS.value:
        raise errors.execution_status_invalid(execution.status)
    card_rows = await repository.cards_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    unsent = [card.group_name for card in card_rows if card.submitted_at is None]
    if unsent:
        raise errors.not_all_cards_submitted(unsent)
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    countable = [item for item in items if item.status != ItemStatus.EXCLUDED.value]
    if not countable:
        raise errors.all_items_excluded()
    pending = [item.item_name for item in countable if item.status == ItemStatus.PENDING.value]
    if pending:
        raise errors.items_pending(pending)
    rounds = await repository.live_rounds(
        session, company_id=ctx.company_id, count_item_ids=[item.id for item in countable], for_update=True
    )
    by_item = {item.id: item for item in countable}
    opened = [(round_, by_item[round_.count_item_id].item_id) for round_ in rounds.values() if round_.status == RoundStatus.OPEN.value]
    checks = await movement_check.check(session, ctx, opened)
    now = datetime.now(UTC)
    day = body.last_sales_day if body else None
    suggested = None
    if day is not None:  # refused before any write: the count stays in progress
        marks = [round_.marked_at for round_ in rounds.values() if round_.marked_at is not None]
        first, last = sales_day.measured_span(marks, fallback=execution.cut or now)
        sales_day.check(execution.kind, day, first, now)
        suggested = sales_day.suggested_sales_day(last)
    # All or nothing: a failure leaves every round open and the execution in progress (case 46)
    async with session.begin_nested():
        for round_, _ in opened:
            result = checks[round_.id]
            round_.ledger_marker_end, round_.moved_during_count = result.marker_now, result.moved
            round_.status, round_.submitted_at = RoundStatus.SUBMITTED.value, now
        execution.status, execution.submitted_at = ExecutionStatus.AWAITING_VALIDATION.value, now
        execution.cut_at = execution.cut_at or now  # a recount never moves the cut (decisions 119 and 204)
        await record_event(
            session, ctx, execution_id=execution.id, event_type=EventType.SUBMITTED,
            details={"items": len(countable), "excluded": len(items) - len(countable), "cards": len(card_rows)},
        )  # fmt: skip
        if day is not None:
            await sales_day.record(session, ctx, execution, day, suggested)
    await session.commit()
    _log("stock_count_execution_submitted", ctx, execution_id=str(execution.id), items=len(countable))
    return await execution_out(session, ctx, execution)
