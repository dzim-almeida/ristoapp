"""GET /dashboard/items (Dashboard 03): the same accounts GET /cmv adds up by group, one row per item. The cycles
bring every item anyway, so the filter, the order and the page are taken in memory."""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.common import RefOut
from src.modules.dashboard.schemas.items import ItemRowOut, ItemsQuery, ItemsSort
from src.modules.dashboard.services import periods
from src.modules.dashboard.services.cmv import Reading, read_again_if_reversed, read_cycles
from src.modules.dashboard.services.groups import Flow, flow_out, item_flows
from src.modules.dashboard.services.numbers import page_of, total
from src.modules.inventory.public import normalize_name

_ORDER = {
    ItemsSort.CMV_DESC: lambda flow: -flow.cmv,
    ItemsSort.CMV: lambda flow: flow.cmv,
    ItemsSort.CLOSING_DESC: lambda flow: -flow.closing,
    ItemsSort.PURCHASES_DESC: lambda flow: -flow.purchases,
    ItemsSort.NAME: lambda flow: 0,  # the name decides every tie
}


def _asked(
    flows: Mapping[uuid.UUID, Flow], names: Mapping[uuid.UUID, str], reading: Reading, query: ItemsQuery
) -> list[uuid.UUID]:
    """The items of the group and of the search, in the order asked."""
    keys = {item_id: normalize_name(names[item_id]) for item_id in flows}
    text = normalize_name(query.search) if query.search else ""
    found = [
        item_id for item_id, key in keys.items()
        if text in key and query.group_id in (None, reading.group_of[item_id].id)
    ]  # fmt: skip
    return sorted(found, key=lambda item_id: (_ORDER[query.sort](flows[item_id]), keys[item_id], item_id))


async def list_items(session: AsyncSession, ctx: SecurityContext, query: ItemsQuery) -> tuple[list[ItemRowOut], int]:
    """The rows of the page and how many there are. Without a complete cycle, none."""
    return await read_again_if_reversed(lambda: _list_items(session, ctx, query))


async def _list_items(session: AsyncSession, ctx: SecurityContext, query: ItemsQuery) -> tuple[list[ItemRowOut], int]:
    selection = (await periods.resolve(session, ctx, query)).selection
    if not selection.cycles:
        return [], 0
    reading = await read_cycles(session, ctx, selection, with_sales=False)
    cycles = [reading.of(cycle) for cycle in selection.cycles]
    flows = item_flows(cycles)
    names = {item.item_id: item.name for cycle in cycles for item in cycle.items}
    period_cmv = total(flow.cmv for flow in flows.values())
    found = _asked(flows, names, reading, query)
    rows = [
        ItemRowOut(
            **flow_out(flows[item_id], period_cmv, preparations=reading.group_of[item_id].kind == "preparations").model_dump(),
            item=RefOut(id=item_id, name=names[item_id]), group=reading.group_of[item_id],
        )
        for item_id in page_of(found, query)
    ]  # fmt: skip
    return rows, len(found)
