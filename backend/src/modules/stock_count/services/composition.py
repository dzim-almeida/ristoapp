"""The composition of an execution: which items, in which order, in which groups (Stock-Count 04
§6.1). Items are read only through the inventory's public contract."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    StockItemInfo,
    get_stock_items,
    has_cmv_group,
    list_active_item_ids,
    list_category_options,
    list_cmv_countable_item_ids,
    list_countable_item_ids,
)
from src.modules.stock_count import errors
from src.modules.stock_count.constants import EXECUTION_ITEMS_MAX
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import StockCountGroup, StockCountRoutine
from src.modules.stock_count.schemas.executions import SelectionBody


@dataclass
class FrozenGroup:
    group_id: uuid.UUID
    name: str
    item_ids: list[uuid.UUID]  # active items of the group, in the group's order


@dataclass
class Composition:
    groups: list[FrozenGroup] = field(default_factory=list)
    items: list[StockItemInfo] = field(default_factory=list)  # one per item, first appearance first
    skipped_inactive: int = 0

    @property
    def too_large(self) -> bool:
        return len(self.items) > EXECUTION_ITEMS_MAX


async def _from_ids(session: AsyncSession, ctx: SecurityContext, item_ids: list[uuid.UUID], *, unknown_is_invalid: bool) -> Composition:
    """The items in the given order, without repetition; inactive (and, from groups, absent) ones
    are skipped and counted."""
    unique = list(dict.fromkeys(item_ids))
    stock = await get_stock_items(session, ctx, unique)
    composition = Composition()
    for item_id in unique:
        info = stock.get(item_id)
        if info is None and unknown_is_invalid:
            raise errors.selection_invalid("item_ids")
        if info is None or not info.is_active:
            composition.skipped_inactive += 1
            continue
        composition.items.append(info)
    return composition


async def _from_groups(session: AsyncSession, ctx: SecurityContext, groups: list[StockCountGroup]) -> Composition:
    """An item in several groups is one count item, at its first appearance (decision 16); each
    group keeps the list of its own items."""
    links = await repository.get_links_of_groups(session, company_id=ctx.company_id, group_ids=[group.id for group in groups])
    ordered = [link.item_id for group in groups for link in links[group.id]]
    composition = await _from_ids(session, ctx, ordered, unknown_is_invalid=False)
    kept = {info.id for info in composition.items}
    composition.groups = [
        FrozenGroup(group_id=group.id, name=group.name, item_ids=[link.item_id for link in links[group.id] if link.item_id in kept])
        for group in groups
    ]
    return composition


async def cmv_item_ids(session: AsyncSession, ctx: SecurityContext) -> list[uuid.UUID]:
    """The items a complete count holds now (decision 180): the active ones and the inactive ones with
    a balance, of the groups that count in the CMV. The limit plus one means "too many"."""
    return await list_cmv_countable_item_ids(session, ctx, limit=EXECUTION_ITEMS_MAX + 1)


async def _of_all(session: AsyncSession, ctx: SecurityContext) -> Composition:
    """What a complete count holds (decisions 115 and 136, revised by 180; L3)."""
    if not await has_cmv_group(session, ctx):
        raise errors.count_no_cmv_groups()
    ids = await cmv_item_ids(session, ctx)
    stock = await get_stock_items(session, ctx, ids)
    return Composition(items=[stock[item_id] for item_id in ids])


async def count_all(session: AsyncSession, ctx: SecurityContext) -> int:
    """How many items a complete count would have now; 0 without a CMV group."""
    return len(await cmv_item_ids(session, ctx))


async def covers_all_ids(session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]) -> bool:
    """Count decision 142 (Q1A): a count of every countable item closes a cycle, whatever its scope
    and day. Countable: the active items and the inactive ones with a balance (150)."""
    countable = await list_countable_item_ids(session, ctx, limit=EXECUTION_ITEMS_MAX + 1)
    return set(countable) <= set(item_ids)


async def covers_all(session: AsyncSession, ctx: SecurityContext, composition: Composition) -> bool:
    return await covers_all_ids(session, ctx, [item.id for item in composition.items])


async def _categories_exist(session: AsyncSession, ctx: SecurityContext, category_ids: list[uuid.UUID]) -> None:
    known = {option.id for option in await list_category_options(session, ctx)}
    if any(category_id not in known for category_id in category_ids):
        raise errors.selection_invalid("category_ids")


async def compose(session: AsyncSession, ctx: SecurityContext, body: SelectionBody) -> Composition:
    """The composition of an ad hoc selection. Unknown or another company's ids and inactive groups
    are SELECTION_INVALID; inactive items are skipped. Size limits are the caller's."""
    if body.scope == "all":
        return await _of_all(session, ctx)
    if body.scope == "categories":
        await _categories_exist(session, ctx, body.category_ids)
        ids = await list_active_item_ids(session, ctx, category_ids=body.category_ids, limit=EXECUTION_ITEMS_MAX + 1)
        return await _from_ids(session, ctx, ids, unknown_is_invalid=False)
    if body.scope == "items":
        return await _from_ids(session, ctx, body.item_ids, unknown_is_invalid=True)
    wanted = list(dict.fromkeys(body.group_ids))
    found = {group.id: group for group in await repository.get_groups_by_ids(session, company_id=ctx.company_id, group_ids=wanted)}
    if any(group_id not in found or not found[group_id].is_active for group_id in wanted):
        raise errors.selection_invalid("group_ids")
    return await _from_groups(session, ctx, [found[group_id] for group_id in wanted])


async def compose_routine(session: AsyncSession, ctx: SecurityContext, routine: StockCountRoutine) -> Composition:
    """The active groups of the routine, in its order (decision 16), or every item (decision 136)."""
    if routine.all_items:
        composition = await _of_all(session, ctx)
        if composition.too_large:
            raise errors.count_too_many_items()
        return composition
    groups = await repository.get_routines_groups(session, company_id=ctx.company_id, routine_ids=[routine.id])
    active = [group for group in groups[routine.id] if group.is_active]
    if not active:
        raise errors.routine_no_active_groups(field=None)
    return await _from_groups(session, ctx, active)


def check_size(composition: Composition) -> None:
    if composition.too_large:
        raise errors.selection_too_large()
    if not composition.items:
        raise errors.selection_empty()
