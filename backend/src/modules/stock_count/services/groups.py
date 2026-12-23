"""Groups of items: list, options, detail, create, edit and status (Stock-Count 02 §6.2).

The items are read only through the inventory's public contract; the module never queries the
inventory tables.
"""

import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    clean_name,
    get_stock_items,
    hold_item_references,
    list_active_item_ids,
    normalize_name,
    search_item_ids,
)
from src.modules.stock_count import errors
from src.modules.stock_count.constants import GROUPS_PER_COMPANY_MAX
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import GROUP_UNIQUE_NAME_CONSTRAINT, StockCountGroup
from src.modules.stock_count.schemas.common import RefOut
from src.modules.stock_count.schemas.groups import (
    CreateGroupRequest,
    GroupItemOut,
    GroupListOut,
    GroupOptionOut,
    GroupOut,
    GroupStatusRequest,
    ListGroupsQuery,
    UpdateGroupRequest,
)

logger = logging.getLogger(__name__)

LIST_ROUTINES_SHOWN = 3  # the list shows up to three routine names (Revision 1)
CATEGORY_FILTER_LIMIT = 2000  # active items of a category read for the filter (§3)
_GROUP_ITEM_FK = "fk_stock_count_group_items_item_id_inventory_items"


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _constraint(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


def _list_out(group: StockCountGroup, item_count: int, routines: list[tuple[uuid.UUID, str]], *, limit: int | None) -> dict:
    shown = routines if limit is None else routines[:limit]
    return {
        "id": group.id,
        "name": group.name,
        "description": group.description,
        "is_active": group.is_active,
        "item_count": item_count,
        "routines": [RefOut(id=routine_id, name=name) for routine_id, name in shown],
        "routine_count": len(routines),
        "last_changed_by_name": group.last_changed_by_name,
        "created_at": group.created_at,
        "updated_at": group.updated_at,
    }


async def list_groups(
    session: AsyncSession, ctx: SecurityContext, query: ListGroupsQuery
) -> tuple[list[GroupListOut], int]:
    item_ids: set[uuid.UUID] = set()
    normalized = normalize_name(query.search) if query.search else None
    if query.search:
        item_ids = await search_item_ids(session, ctx, query.search)
    category_item_ids = None
    if query.category_id is not None:
        # Only active items of the category count (D8); another company's category brings nothing
        category_item_ids = await list_active_item_ids(
            session, ctx, category_ids=[query.category_id], limit=CATEGORY_FILTER_LIMIT
        )
    rows, total = await repository.list_groups(
        session,
        company_id=ctx.company_id,
        normalized_search=normalized,
        raw_search=query.search,
        search_item_ids=item_ids,
        category_item_ids=category_item_ids,
        status=query.status,
        offset=query.offset,
        limit=query.page_size,
    )
    routines = await repository.routines_of_groups(
        session, company_id=ctx.company_id, group_ids=[row.group.id for row in rows]
    )
    items = [
        GroupListOut(**_list_out(row.group, row.item_count, routines[row.group.id], limit=LIST_ROUTINES_SHOWN))
        for row in rows
    ]
    return items, total


async def list_options(session: AsyncSession, ctx: SecurityContext) -> list[GroupOptionOut]:
    rows = await repository.list_group_options(session, company_id=ctx.company_id, limit=GROUPS_PER_COMPANY_MAX)
    return [
        GroupOptionOut(id=row.group.id, name=row.group.name, description=row.group.description, item_count=row.item_count)
        for row in rows
    ]


async def _group_out(session: AsyncSession, ctx: SecurityContext, group: StockCountGroup) -> GroupOut:
    await session.refresh(group)  # server-side timestamps after a write
    links = await repository.get_group_item_links(session, company_id=ctx.company_id, group_id=group.id)
    stock = await get_stock_items(session, ctx, [link.item_id for link in links])
    items: list[GroupItemOut] = []
    for link in links:
        info = stock.get(link.item_id)
        if info is None:  # RESTRICT keeps the item: should not happen
            logger.warning("stock_count_group_item_missing", extra={"group_id": str(group.id), "item_id": str(link.item_id)})
            continue
        items.append(
            GroupItemOut(
                item_id=info.id, position=link.position, name=info.name, sku=info.sku, category=info.category,
                kind=info.kind.value, unit=info.unit.value, is_active=info.is_active,
            )  # fmt: skip
        )
    routines = await repository.routines_of_groups(session, company_id=ctx.company_id, group_ids=[group.id])
    return GroupOut(
        **_list_out(group, len(links), routines[group.id], limit=None),
        active_item_count=sum(1 for item in items if item.is_active),
        items=items,
    )


async def _get_or_404(session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, *, for_update: bool = False) -> StockCountGroup:
    group = await repository.get_group(session, company_id=ctx.company_id, group_id=group_id, for_update=for_update)
    if group is None:
        raise errors.group_not_found()
    return group


async def get_group(session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID) -> GroupOut:
    return await _group_out(session, ctx, await _get_or_404(session, ctx, group_id))


async def _check_items(session: AsyncSession, ctx: SecurityContext, item_ids: list[uuid.UUID]) -> None:
    """Every item exists in the company and is active, with no repetition (decision 36: an inactive
    item is refused, new or already linked)."""
    if len(set(item_ids)) != len(item_ids):
        raise errors.group_item_duplicated()
    stock = await get_stock_items(session, ctx, item_ids)
    if any(item_id not in stock for item_id in item_ids):
        raise errors.group_item_not_found()
    inactive = next((stock[item_id] for item_id in item_ids if not stock[item_id].is_active), None)
    if inactive is not None:
        raise errors.group_item_inactive(inactive.name)


async def _write(session: AsyncSession, write) -> None:
    """Run the writes in a savepoint; a taken name or a vanished item becomes its error."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        constraint = _constraint(exc)
        if constraint == GROUP_UNIQUE_NAME_CONSTRAINT:
            raise errors.group_name_taken() from None
        if constraint == _GROUP_ITEM_FK:
            raise errors.group_item_not_found() from None
        raise


async def create_group(session: AsyncSession, ctx: SecurityContext, body: CreateGroupRequest) -> GroupOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    if await repository.count_groups(session, company_id=ctx.company_id) >= GROUPS_PER_COMPANY_MAX:
        raise errors.group_limit_reached()
    await _check_items(session, ctx, body.item_ids)
    name = clean_name(body.name)
    group = StockCountGroup(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        name=name,
        normalized_name=normalize_name(name),
        description=body.description,
        last_changed_by_name=ctx.name,
    )

    async def write() -> None:
        await repository.add_group(session, group)
        await repository.replace_group_items(
            session, company_id=ctx.company_id, group_id=group.id, item_ids=body.item_ids
        )

    await _write(session, write)
    await session.commit()
    _log("stock_count_group_created", ctx, group_id=str(group.id), items=len(body.item_ids))
    return await _group_out(session, ctx, group)


async def update_group(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, body: UpdateGroupRequest
) -> GroupOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    group = await _get_or_404(session, ctx, group_id, for_update=True)
    sent = body.model_fields_set
    if "item_ids" in sent:
        await _check_items(session, ctx, body.item_ids)

    async def write() -> None:
        if "name" in sent:
            group.name = clean_name(body.name)
            group.normalized_name = normalize_name(group.name)
        if "description" in sent:
            group.description = body.description
        if sent:
            group.last_changed_by_name = ctx.name
        await session.flush()
        if "item_ids" in sent:
            await repository.replace_group_items(
                session, company_id=ctx.company_id, group_id=group.id, item_ids=body.item_ids
            )

    await _write(session, write)
    await session.commit()
    _log("stock_count_group_updated", ctx, group_id=str(group.id), fields=sorted(sent))
    return await _group_out(session, ctx, group)


async def set_status(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, body: GroupStatusRequest
) -> GroupOut:
    group = await _get_or_404(session, ctx, group_id, for_update=True)
    if group.is_active != body.is_active:  # the same value changes nothing (D6)
        group.is_active = body.is_active
        group.last_changed_by_name = ctx.name
        await session.commit()
        _log("stock_count_group_status_changed", ctx, group_id=str(group.id), is_active=body.is_active)
    return await _group_out(session, ctx, group)
