"""The composition of an execution: which items, in which order, in which groups (Stock-Count 04
§6.1). Items are read only through the inventory's public contract."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    StockItemInfo,
    get_group_refs,
    get_item_groups,
    get_stock_items,
    has_cmv_group,
    list_cmv_countable_item_ids,
    list_countable_item_ids_of_groups,
)
from src.modules.stock_count import errors
from src.modules.stock_count.constants import EXECUTION_ITEMS_MAX
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import StockCountGroup, StockCountRoutine
from src.modules.stock_count.schemas.executions import SelectionBody


@dataclass
class FrozenGroup:
    """A group of the frozen composition: a count group, or an item group of the inventory in a complete count."""

    group_id: uuid.UUID | None
    name: str
    item_ids: list[uuid.UUID]  # active items of the group, in the group's order
    inventory_group_id: uuid.UUID | None = None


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


async def _by_item_group(session: AsyncSession, ctx: SecurityContext, item_ids: list[uuid.UUID]) -> list[FrozenGroup]:
    """A complete count is divided by the item groups (Stock-Count 38): one group per item group that has items,
    by name; each keeps its items in the order of the count. An item is in one group only."""
    refs = await get_item_groups(session, ctx, item_ids)
    items_of: dict[uuid.UUID, list[uuid.UUID]] = {}
    for item_id in item_ids:
        items_of.setdefault(refs[item_id].id, []).append(item_id)
    named = sorted(((refs[members[0]].name, group_id) for group_id, members in items_of.items()), key=lambda pair: (pair[0].casefold(), pair[1]))
    return [FrozenGroup(group_id=None, inventory_group_id=group_id, name=name, item_ids=items_of[group_id]) for name, group_id in named]


async def _of_all(session: AsyncSession, ctx: SecurityContext) -> Composition:
    """What a complete count holds (decisions 115 and 136, revised by 180; L3)."""
    if not await has_cmv_group(session, ctx):
        raise errors.count_no_cmv_groups()
    ids = await cmv_item_ids(session, ctx)
    stock = await get_stock_items(session, ctx, ids)
    return Composition(items=[stock[item_id] for item_id in ids], groups=await _by_item_group(session, ctx, ids))


async def count_all(session: AsyncSession, ctx: SecurityContext) -> int:
    """How many items a complete count would have now; 0 without a CMV group."""
    return len(await cmv_item_ids(session, ctx))


async def covers_cmv_ids(session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]) -> bool:
    """Count decision 142, revised by 181: a count that holds every item of the CMV groups closes a
    cycle, whatever its scope and day. No CMV item: never a closing."""
    required = await cmv_item_ids(session, ctx)
    return bool(required) and set(required) <= set(item_ids)


async def covers_cmv(session: AsyncSession, ctx: SecurityContext, composition: Composition) -> bool:
    return await covers_cmv_ids(session, ctx, [item.id for item in composition.items])


async def _of_item_groups(session: AsyncSession, ctx: SecurityContext, group_ids: list[uuid.UUID]) -> Composition:
    """The countable items of the chosen item groups, CMV or not (decision 186): active ones and inactive ones with
    a balance (decisions 115 and 150). A group without countable items makes no card (198)."""
    wanted = list(dict.fromkeys(group_ids))
    known = await get_group_refs(session, ctx, wanted)
    if any(group_id not in known for group_id in wanted):
        raise errors.selection_invalid("item_group_ids")
    ids = await list_countable_item_ids_of_groups(session, ctx, wanted, limit=EXECUTION_ITEMS_MAX + 1)
    stock = await get_stock_items(session, ctx, ids)
    return Composition(items=[stock[item_id] for item_id in ids], groups=await _by_item_group(session, ctx, ids))


async def compose(session: AsyncSession, ctx: SecurityContext, body: SelectionBody) -> Composition:
    """The composition of a new count (remodeling decision 186): every scope is divided by the item groups, one
    card per group that has a countable item, by group name (Stock-Count 38). Unknown or another company's ids
    are SELECTION_INVALID; inactive items chosen one by one are skipped. Size limits are the caller's."""
    if body.scope == "all":
        return await _of_all(session, ctx)  # COUNT_NO_CMV_GROUPS without a CMV group (L3, 198)
    if body.scope == "item_groups":
        return await _of_item_groups(session, ctx, body.item_group_ids)
    composition = await _from_ids(session, ctx, body.item_ids, unknown_is_invalid=True)
    composition.groups = await _by_item_group(session, ctx, [info.id for info in composition.items])
    return composition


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
