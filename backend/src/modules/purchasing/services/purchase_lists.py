"""Create, edit and delete a purchase list (Purchasing 10 §6.5 and §6.6).

The writes lock the list and own their transaction: they commit. A list generates nothing: the calendar is
indicative (D5) and the checks of the items only run for the items that enter the list (D10)."""

import logging
import uuid
from datetime import UTC, date, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import ItemKind, get_stock_items, hold_item_references, normalize_name
from src.modules.purchasing import errors
from src.modules.purchasing.constants import DEFAULT_TIMEZONE, PURCHASE_LISTS_MAX
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import (
    PURCHASE_LIST_UNIQUE_NAME_CONSTRAINT,
    PurchaseList,
    PurchaseListFrequency,
    PurchaseListItem,
    PurchaseListStatus,
)
from src.modules.purchasing.schemas.purchase_lists import (
    CreatePurchaseListRequest,
    PurchaseListDetailOut,
    UpdatePurchaseListRequest,
    calendar_problem,
)
from src.modules.purchasing.services import purchase_list_reads
from src.modules.purchasing.services.purchase_list_calendar import local_today

logger = logging.getLogger(__name__)


def _log(event: str, ctx: SecurityContext, list_id: uuid.UUID, items: int | None = None) -> None:
    # Ids and counts only: never the name, the description or values in R$ (§6.10)
    logger.info(
        event,
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "list_id": str(list_id),
            **({"items": items} if items is not None else {}),
        },
    )


def _constraint(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


async def _write(session: AsyncSession, write) -> None:
    """The write inside a savepoint, so that a taken name does not poison the transaction
    (`_shared/2026-10-29-session-rollback-in-service-wipes-test-data`)."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if _constraint(exc) == PURCHASE_LIST_UNIQUE_NAME_CONSTRAINT:
            raise errors.purchase_list_name_taken() from None
        raise


async def _check_entering_items(
    session: AsyncSession, ctx: SecurityContext, entering: list[tuple[int, uuid.UUID]]
) -> None:
    """The items that enter the list, in one batch, stopping at the first error (`item_ids.{i}`): missing
    or of another company, produced, inactive."""
    if not entering:
        return
    stock = await get_stock_items(session, ctx, [item_id for _, item_id in entering])
    for index, item_id in entering:
        info = stock.get(item_id)
        if info is None:
            raise errors.list_item_not_found(index)
        if info.kind != ItemKind.RAW:
            raise errors.list_item_semi_prepared(index)
        if not info.is_active:
            raise errors.list_item_inactive(index)


def _rows(purchase_list: PurchaseList, item_ids: list[uuid.UUID]) -> list[PurchaseListItem]:
    return [
        PurchaseListItem(company_id=purchase_list.company_id, list_id=purchase_list.id, position=position, item_id=item_id)
        for position, item_id in enumerate(item_ids)
    ]


async def create_purchase_list(
    session: AsyncSession, ctx: SecurityContext, payload: CreatePurchaseListRequest
) -> PurchaseListDetailOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    if await repository.count_purchase_lists(session, company_id=ctx.company_id) >= PURCHASE_LISTS_MAX:
        raise errors.purchase_list_limit_reached(PURCHASE_LISTS_MAX)
    today = local_today(DEFAULT_TIMEZONE)
    starts_on = payload.starts_on or today
    if starts_on < today:
        raise errors.purchase_list_starts_in_past()
    await _check_entering_items(session, ctx, list(enumerate(payload.item_ids)))
    purchase_list = PurchaseList(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        created_by_name=ctx.name,
        updated_by_name=ctx.name,
        name=payload.name,
        normalized_name=normalize_name(payload.name),
        description=payload.description,
        frequency=payload.frequency.value,
        weekdays=sorted(payload.weekdays) if payload.weekdays else None,
        month_day=payload.month_day,
        starts_on=starts_on,
        timezone=DEFAULT_TIMEZONE,
        status=PurchaseListStatus.ACTIVE.value,
    )

    async def write() -> None:
        await repository.add_purchase_list(session, purchase_list)
        await repository.add_purchase_list_items(session, _rows(purchase_list, payload.item_ids))

    await _write(session, write)
    await session.commit()
    _log("purchase_list_created", ctx, purchase_list.id, len(payload.item_ids))
    return await purchase_list_reads.get_purchase_list_out(session, ctx, purchase_list.id)


def _resulting_calendar(
    purchase_list: PurchaseList, payload: UpdatePurchaseListRequest
) -> tuple[str, list[int] | None, int | None]:
    """The calendar after the PATCH (the body over the stored one). A new frequency drops the field of the
    old one that was not sent (monthly after weekly loses the weekdays)."""
    sent = payload.model_fields_set
    frequency = payload.frequency.value if "frequency" in sent else purchase_list.frequency
    weekdays = (sorted(payload.weekdays) if payload.weekdays else payload.weekdays) if "weekdays" in sent else purchase_list.weekdays
    month_day = payload.month_day if "month_day" in sent else purchase_list.month_day
    if "frequency" in sent and frequency != purchase_list.frequency:
        if "weekdays" not in sent and frequency != PurchaseListFrequency.WEEKLY.value:
            weekdays = None
        if "month_day" not in sent and frequency != PurchaseListFrequency.MONTHLY.value:
            month_day = None
    problem = calendar_problem(frequency, weekdays, month_day)
    if problem:
        raise errors.purchase_list_calendar_invalid(problem)
    return frequency, weekdays, month_day


async def update_purchase_list(
    session: AsyncSession, ctx: SecurityContext, list_id: uuid.UUID, payload: UpdatePurchaseListRequest
) -> PurchaseListDetailOut:
    """Edit, inactivate or reactivate in one save (D11). A body that changes nothing answers 200 and writes
    nothing. Refusals: not found, PURCHASE_LIST_CHANGED, then the body rules."""
    await hold_item_references(session, ctx)
    purchase_list = await repository.get_purchase_list(session, company_id=ctx.company_id, list_id=list_id, lock=True)
    if purchase_list is None:
        raise errors.purchase_list_not_found()
    if purchase_list.updated_at != payload.expected_updated_at:  # instants, not strings (`_shared/2026-12-16`)
        raise errors.purchase_list_changed()
    sent = payload.model_fields_set
    frequency, weekdays, month_day = _resulting_calendar(purchase_list, payload)
    if "starts_on" in sent and payload.starts_on != purchase_list.starts_on:
        if payload.starts_on < local_today(purchase_list.timezone):
            raise errors.purchase_list_starts_in_past()

    stored_items = await repository.get_purchase_list_items(session, company_id=ctx.company_id, list_ids=[purchase_list.id])
    stored_ids = [row.item_id for row in stored_items]
    items_changed = payload.item_ids is not None and payload.item_ids != stored_ids
    if items_changed:  # only the items that enter are checked: one inactivated later does not lock the list (D10)
        already = set(stored_ids)
        await _check_entering_items(
            session, ctx, [(index, item_id) for index, item_id in enumerate(payload.item_ids) if item_id not in already]
        )

    changes: dict[str, object] = {}
    if "name" in sent and payload.name != purchase_list.name:
        changes |= {"name": payload.name, "normalized_name": normalize_name(payload.name)}
    if "description" in sent and payload.description != purchase_list.description:
        changes["description"] = payload.description
    if (frequency, weekdays, month_day) != (purchase_list.frequency, purchase_list.weekdays, purchase_list.month_day):
        changes |= {"frequency": frequency, "weekdays": weekdays, "month_day": month_day}
    if "starts_on" in sent and payload.starts_on != purchase_list.starts_on:
        changes["starts_on"] = payload.starts_on
    if "status" in sent and payload.status.value != purchase_list.status:
        changes["status"] = payload.status.value

    if changes or items_changed:
        async def write() -> None:
            for field, value in changes.items():
                setattr(purchase_list, field, value)
            purchase_list.updated_at = datetime.now(UTC)  # the items are not columns: the token moves explicitly
            purchase_list.updated_by_name = ctx.name
            await session.flush()
            if items_changed:
                await repository.replace_purchase_list_items(
                    session, company_id=ctx.company_id, list_id=purchase_list.id, items=_rows(purchase_list, payload.item_ids)
                )

        await _write(session, write)
        await session.commit()
        _log("purchase_list_updated", ctx, purchase_list.id, len(payload.item_ids) if items_changed else len(stored_ids))
    return await purchase_list_reads.get_purchase_list_out(session, ctx, purchase_list.id)


async def delete_purchase_list(session: AsyncSession, ctx: SecurityContext, list_id: uuid.UUID) -> None:
    """The list and its items are erased; the purchases made from it stay with the copy of the name (D8).
    FOR UPDATE conflicts with the FOR KEY SHARE of a purchase being created from the list (Purchasing 11
    §6.1): that creation finishes first and the deletion sees it."""
    purchase_list = await repository.get_purchase_list(session, company_id=ctx.company_id, list_id=list_id, exclusive=True)
    if purchase_list is None:
        raise errors.purchase_list_not_found()
    await repository.detach_list_purchases(session, company_id=ctx.company_id, list_id=purchase_list.id)
    items = len(await repository.get_purchase_list_items(session, company_id=ctx.company_id, list_ids=[purchase_list.id]))
    await repository.delete_purchase_list(session, company_id=ctx.company_id, list_id=purchase_list.id)
    await session.commit()
    _log("purchase_list_deleted", ctx, list_id, items)
