"""The result of a count, its lots, rounds and trail (Stock-Count 06 §6.2). Read only.

Each item is compared with the marker of its live round (D7, decision 108). The admin gets the money fields;
the stockist gets another schema without them (D9).
"""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    ListLotsQuery,
    LotListOut,
    LotStatus,
    PortionStatus,
    Unit,
    list_lots as inventory_lots,
    normalize_name,
    resolve_label,
    to_display,
)
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import EventType, ExecutionStatus, ItemStatus, StockCountExecution, StockCountItem, StockCountRound
from src.modules.stock_count.schemas.common import RefOut
from src.modules.stock_count.schemas.items import MeasurementOut
from src.modules.stock_count.schemas.results import (
    EventOut,
    ResultItemInfoOut,
    ResultItemOut,
    ResultItemReadOut,
    ResultQuery,
    ResultSummaryOut,
    ResultSummaryReadOut,
    RoundOut,
)
from src.modules.stock_count.services import access, divergence
from src.modules.stock_count.services.executions import get_or_404
from src.modules.stock_count.services.measurements import FACTOR_PLACES, QUANTITY_PLACES

RESULT_STATUSES = (ExecutionStatus.AWAITING_VALIDATION.value, ExecutionStatus.COMPLETED.value)
LOTS_PAGE = 100
LOT_STATUSES_WITH_BALANCE = (LotStatus.VALID, LotStatus.EXPIRING, LotStatus.EXPIRED)


@dataclass(frozen=True, slots=True)
class ResultRow:
    item: StockCountItem
    round: StockCountRound
    expected: Decimal  # base unit
    physical: Decimal
    difference: Decimal
    value: Decimal | None  # R$; None without cost

    @property
    def search_key(self) -> str:
        return normalize_name(f"{self.item.item_name} {self.item.item_sku or ''}")


async def _rows(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> list[ResultRow]:
    rows = []
    for item, round_, expected, difference in await repository.result_rows(
        session, company_id=ctx.company_id, execution_id=execution.id
    ):
        cost = round_.reference_average_cost if round_.marked_at is None else round_.marker_average_cost
        rows.append(
            ResultRow(
                item=item, round=round_, expected=expected, physical=expected + difference, difference=difference,
                value=divergence.estimated_value(difference, cost),
            )  # fmt: skip
        )
    return rows


async def _reviewable(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> StockCountExecution:
    """The result exists from the submission on, for every role and modality (D1)."""
    execution = await get_or_404(session, ctx, execution_id)
    if execution.status not in RESULT_STATUSES:
        raise errors.result_not_available()
    return execution


def _matches(row: ResultRow, query: ResultQuery) -> bool:
    if query.divergence == "shortage" and not row.difference < 0:
        return False
    if query.divergence == "surplus" and not row.difference > 0:
        return False
    if query.divergence == "zero" and row.difference != 0:
        return False
    if query.divergence == "moved" and not row.round.moved_during_count:
        return False
    if query.divergence == "no_cost" and row.value is not None:
        return False
    return not query.search or normalize_name(query.search) in row.search_key


async def get_result(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, query: ResultQuery
) -> tuple[list[ResultItemReadOut], int]:
    """The counted items (the excluded ones are listed apart, D11), filtered and paginated. At most
    1,000 items per execution, so the filters run over the rows read in one query."""
    admin = access.is_admin(ctx)
    if query.divergence == "no_cost" and not admin:
        raise errors.result_filter_not_allowed()
    execution = await _reviewable(session, ctx, execution_id)
    rows = [row for row in await _rows(session, ctx, execution) if row.item.status == ItemStatus.COUNTED.value]
    groups = await repository.groups_of_items(session, company_id=ctx.company_id, count_item_ids=[row.item.id for row in rows])
    if query.group_id is not None:
        rows = [row for row in rows if any(group_id == query.group_id for group_id, _ in groups[row.item.id])]
    rows = [row for row in rows if _matches(row, query)]
    page = rows[query.offset : query.offset + query.page_size]
    recounts = await repository.recount_counts(session, company_id=ctx.company_id, count_item_ids=[row.item.id for row in page])
    items: list[ResultItemReadOut] = []
    for row in page:
        unit = Unit(row.item.unit)
        fields = {
            "id": row.item.id,
            "position": row.item.position,
            "item": ResultItemInfoOut(
                id=row.item.item_id, name=row.item.item_name, sku=row.item.item_sku, category=row.item.category_name,
                kind=row.item.kind, unit=row.item.unit,
            ),  # fmt: skip
            "groups": [RefOut(id=group_id, name=name) for group_id, name in groups[row.item.id]],
            "expected": to_display(row.expected, unit),
            "physical": to_display(row.physical, unit),
            "difference": to_display(row.difference, unit),
            "percent": divergence.percent(row.difference, row.expected),
            "moved_during_count": row.round.moved_during_count,
            "round_number": row.round.number,
            "recount_count": recounts.get(row.item.id, 0),
            "cause": row.item.cause,
            "written_quantity": to_display(row.item.written_quantity, unit) if row.item.written_quantity is not None else None,
        }
        if admin:
            items.append(
                ResultItemOut(
                    **fields, estimated_value=row.value, cost_missing=row.value is None,
                    written_value=row.item.written_value, surplus_status=row.item.surplus_status,
                )  # fmt: skip
            )
        else:
            items.append(ResultItemReadOut(**fields))
    return items, len(rows)


async def get_summary(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> ResultSummaryReadOut:
    """Totals of the result: shortages and surpluses apart, accuracy without tolerance and its
    coverage (decision 29); money only for the admin."""
    execution = await _reviewable(session, ctx, execution_id)
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    rows = [row for row in await _rows(session, ctx, execution) if row.item.status == ItemStatus.COUNTED.value]
    with_difference = [row for row in rows if row.difference != 0]
    fields = {
        "items_total": len(items),
        "items_counted": len(rows),
        "items_excluded": sum(1 for item in items if item.status == ItemStatus.EXCLUDED.value),
        "items_with_difference": len(with_difference),
        "shortage_count": sum(1 for row in rows if row.difference < 0),
        "surplus_count": sum(1 for row in rows if row.difference > 0),
        "accuracy": divergence.accuracy(len(rows), len(with_difference)),
        "moved_items": sum(1 for row in rows if row.round.moved_during_count),
        # R14: once validated, what was written off without a reading; before, what is still unread
        "labels_missing": await repository.labels_missing(
            session, company_id=ctx.company_id, execution_id=execution.id,
            validated=execution.status == ExecutionStatus.COMPLETED.value,
        ),  # fmt: skip
        "items_without_difference": len(rows) - len(with_difference),
    }
    if not access.is_admin(ctx):
        return ResultSummaryReadOut(**fields)
    totals = divergence.totals(row.value for row in rows if row.value is not None)
    return ResultSummaryOut(
        **fields,
        shortage_value=totals.shortage,
        surplus_value=totals.surplus,
        net_value=totals.net,
        items_without_cost=sum(1 for row in rows if row.value is None),
    )


async def _item(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID) -> StockCountItem:
    execution = await get_or_404(session, ctx, execution_id)
    item = await repository.get_item(session, company_id=ctx.company_id, execution_id=execution.id, item_id=item_id)
    if item is None:
        raise errors.item_not_found()
    return item


async def list_lots(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID) -> list[LotListOut]:
    """The lots of a semi-prepared item, read only and never compared (decision 5)."""
    item = await _item(session, ctx, execution_id, item_id)
    if item.kind != "semi_prepared":
        return []
    # The depleted ones (balance zero, never deleted) stay out: one read per status that still has
    # balance, so they never take the page (Stock-Count 14 §6.2)
    lots: list[LotListOut] = []
    for status in LOT_STATUSES_WITH_BALANCE:
        page, _ = await inventory_lots(session, ctx, ListLotsQuery(item_id=item.item_id, status=status, page_size=LOTS_PAGE))
        lots.extend(page)
    # The order of the inventory (PVPS): expiry, then production, then code
    return sorted(lots, key=lambda lot: (lot.expires_at, lot.produced_at, lot.code))


async def list_rounds(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID) -> list[RoundOut]:
    item = await _item(session, ctx, execution_id, item_id)
    rounds = await repository.rounds_of_item(session, company_id=ctx.company_id, count_item_id=item.id)
    parts = await repository.measurements_of_rounds(session, company_id=ctx.company_id, round_ids=[round_.id for round_ in rounds])
    unit = Unit(item.unit)
    return [
        RoundOut(
            number=round_.number, kind=round_.kind, status=round_.status,
            reference_balance=to_display(round_.reference_balance, unit), reference_taken_at=round_.reference_taken_at,
            moved_during_count=round_.moved_during_count, requested_by_name=round_.requested_by_name,
            request_reason=round_.request_reason, started_at=round_.started_at, submitted_at=round_.submitted_at,
            measurements=[
                MeasurementOut(
                    id=part.id, position=part.position, quantity=part.input_quantity.quantize(QUANTITY_PLACES),
                    unit=part.input_unit, package=RefOut(id=part.package_id, name=part.package_name) if part.package_id else None,
                    applied_factor=part.applied_factor.quantize(FACTOR_PLACES), created_by_name=part.created_by_name,
                    created_at=part.created_at,
                )
                for part in parts[round_.id]
            ],
        )  # fmt: skip
        for round_ in rounds
    ]


async def _pot_label_pending(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, events: list
) -> dict[uuid.UUID, bool]:
    """event id -> whether the new label of the pot waits for its print now (Stock-Count 32 §10.4). Read from
    the label of the lot when the trail is read: the event is written once, the print comes later."""
    pots = [event for event, _ in events if event.event_type == EventType.POT_ACCEPTED.value]
    if not pots:
        return {}
    refs = await repository.pot_labels_of_execution(session, company_id=ctx.company_id, execution_id=execution_id)
    result = {}
    for event in pots:
        ref = refs.get((event.count_item_id, event.details["lot_code"], event.details["label"]))
        result[event.id] = (
            ref is not None
            and (await resolve_label(session, ctx, lot_id=ref[0], portion_number=ref[1])).status is PortionStatus.LABEL_PENDING
        )
    return result


async def list_events(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, params: PaginationParams
) -> tuple[list[EventOut], int]:
    execution = await get_or_404(session, ctx, execution_id)
    # The day of sales is the admin's: it never reaches the stockist, not even in the total (sales decision 227)
    hidden = () if access.is_admin(ctx) else (EventType.SALES_DAY_SET.value,)
    rows, total = await repository.list_events(
        session, company_id=ctx.company_id, execution_id=execution.id, offset=params.offset, limit=params.page_size,
        hidden=hidden,
    )  # fmt: skip
    pending = await _pot_label_pending(session, ctx, execution.id, rows)
    return [
        EventOut(
            id=event.id, event_type=event.event_type,
            item=RefOut(id=event.count_item_id, name=name) if event.count_item_id else None,
            actor_name=event.actor_name, reason=event.reason,
            details={**event.details, "label_pending": pending[event.id]} if event.id in pending else event.details,
            created_at=event.created_at,
        )  # fmt: skip
        for event, name in rows
    ], total
