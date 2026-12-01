"""Was an item moved during the count? (decision 6, Stock-Count 05 §6.4)

A round keeps the ledger marker (entry number of the item's last line) of its first save (decision
108; the one of its opening, for a round without a save); any
line written since changes it, even when the balance comes back to the same value (T21).
Separation, reservation and lots do not touch the ledger and do not count.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import get_stock_markers
from src.modules.stock_count.database.model import StockCountRound


@dataclass(frozen=True, slots=True)
class MarkerCheck:
    marker_now: int
    moved: bool


async def check(
    session: AsyncSession, ctx: SecurityContext, rounds: Collection[tuple[StockCountRound, uuid.UUID]]
) -> dict[uuid.UUID, MarkerCheck]:
    """For each (round, inventory item id), the marker of now and whether it changed, read in one
    statement. An item without a marker counts as moved: its reference no longer exists."""
    markers = await get_stock_markers(session, ctx, {item_id for _, item_id in rounds})
    result = {}
    for round_, item_id in rounds:
        marker = markers.get(item_id)
        now = marker.entry_number if marker else -1
        start = round_.ledger_marker_start if round_.marker_entry is None else round_.marker_entry
        result[round_.id] = MarkerCheck(marker_now=max(now, 0), moved=marker is None or now != start)
    return result
