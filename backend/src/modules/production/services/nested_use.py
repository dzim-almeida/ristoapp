"""The semi-prepared items used in other semi-prepared items, for the dashboard (Production 27). A stock
used in a sauce leaves the inventory twice, as itself and inside the sauce: whoever splits the CMV takes
one of them out. Read only: no lock, no commit. Exposed by public.py."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import pairwise

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import ItemKind, get_stock_items
from src.modules.production.database import repository


@dataclass(frozen=True, slots=True)
class NestedSemiUse:
    """What the orders completed inside one segment used of a semi-prepared item, by the recipe."""

    segment: int  # completion in (breaks[segment - 1], breaks[segment]]; 0 = up to the first break
    item_id: uuid.UUID  # the semi-prepared item used, not the one produced
    value: Decimal  # R$, 2 places, never negative


def _checked(breaks: Sequence[datetime]) -> list[datetime]:
    """Wrong dates are the caller's mistake, never the user's (Production 27 §6.1)."""
    if not breaks:
        raise ValueError("at least one date is needed")
    if any(moment.tzinfo is None for moment in breaks):
        raise ValueError("the dates need a time zone")
    if any(later <= earlier for earlier, later in pairwise(breaks)):
        raise ValueError("the dates must be in increasing order")
    return list(breaks)


async def get_nested_semi_use(
    session: AsyncSession, ctx: TenantContext, *, breaks: Sequence[datetime]
) -> list[NestedSemiUse]:
    """The value each semi-prepared item took into other ones, as recorded at the completions, by segment:
    the start is out and the end is in, as in the cycle reads of the inventory. Only the orders completed
    with the labels read: in the older ones the item left the stock another way (§6.2). The same
    number of queries whatever the orders."""
    rows = await repository.completed_item_values(session, company_id=ctx.company_id, breaks=_checked(breaks))
    stock = await get_stock_items(session, ctx, {item_id for _, item_id, _ in rows})
    return [
        NestedSemiUse(segment=segment, item_id=item_id, value=value)
        for segment, item_id, value in rows
        if stock[item_id].kind == ItemKind.SEMI_PREPARED
    ]
