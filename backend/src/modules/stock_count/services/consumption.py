"""What left the stock of an item over its last validated count cycles (Stock-Count 39).

The first reader of the module's `public.py`: the purchasing module (decisions 4 and 19). The
consumption is the ledger's "real consumption" of the count report (Stock-Count 18 D1), summed over
a window of cycles, with the losses taken out (Q1 C). Reads only: no lock, no commit.
"""

import logging
import uuid
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import EntryWindow, LedgerTotal, MovementType, get_item_ledger_totals, get_item_lineage
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.services.lineage import merge_quantities, spread

logger = logging.getLogger(__name__)

_ZERO = Decimal(0)
_DAY_SECONDS = Decimal(86400)
_DAYS_PLACES = Decimal("0.0001")
_MIN_DAYS = Decimal(1)
# What enters the stock: never a consumption (count decision 85)
ENTRY_TYPES = frozenset({MovementType.PURCHASE, MovementType.INITIAL_BALANCE, MovementType.PRODUCTION_OUTPUT})
# Neither entries nor consumption: a cost adjustment changes the value, and a change of unit passes the
# stock to the new item; nothing leaves (Stock-Count 42 and 44)
_NOT_CONSUMED = ENTRY_TYPES | {MovementType.COST_ADJUSTMENT, MovementType.UNIT_CHANGE}


@dataclass(frozen=True, slots=True)
class ItemConsumption:
    """What left the stock of an item over its last validated count cycles (Stock-Count 39)."""

    item_id: uuid.UUID
    window_start: datetime  # marked_at of the count that opens the window
    window_end: datetime  # marked_at of the last validated count of the item: the last cut
    days: Decimal  # (window_end - window_start) in days, 4 places
    consumed: Decimal  # base unit, signed: what the ledger took out, entries left out; negative = net surplus
    cycles: int  # cycles in the window (counts - 1), >= 1
    last_execution_id: uuid.UUID
    last_execution_code: str  # "CT-0042"


def consumed_quantity(lines: Iterable[LedgerTotal], *, without_losses: bool = False) -> Decimal:
    """Base quantity the ledger took out, entries and cost adjustments left out; reversals carry the
    original type. without_losses also leaves the waste lines out: the consumption the purchasing reads (Q1 C)."""
    skipped = _NOT_CONSUMED | {MovementType.WASTE} if without_losses else _NOT_CONSUMED
    return -sum((total.quantity for total in lines if total.movement_type not in skipped), _ZERO)


def consumed_value(lines: Iterable[LedgerTotal]) -> Decimal:
    """The same in R$ (the report shows both)."""
    return -sum((total.value for total in lines if total.movement_type not in _NOT_CONSUMED), _ZERO)


def window_days(start: datetime, end: datetime) -> Decimal:
    """Days between two instants, 4 places; no local date enters, so the time zone never matters."""
    return (Decimal(str((end - start).total_seconds())) / _DAY_SECONDS).quantize(_DAYS_PLACES, rounding=ROUND_HALF_UP)


async def get_item_consumption(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    min_window_days: int,
    item_ids: Collection[uuid.UUID] | None = None,
) -> dict[uuid.UUID, ItemConsumption]:
    """The consumption of each item over its most recent validated cycles adding up to at least
    min_window_days (all of them when the history is shorter). None = every item of the company with
    a cycle. Items without a cycle (never counted, or counted once) are absent. Reads only: no lock,
    no commit. A fixed number of queries, whatever the number of items.
    An item whose unit changed and the one it came from are one item: under the newest id, in its base unit
    (Stock-Count 44 §6.6), so the suggestion does not wait for two new counts."""
    lineage = await get_item_lineage(session, ctx)
    if item_ids is not None:
        item_ids = {member for item_id in item_ids for member in lineage.family(item_id)}
    windows = await repository.consumption_windows(
        session, company_id=ctx.company_id, min_window_days=min_window_days, item_ids=item_ids, newest=lineage.replaced()
    )
    spans = {window.item_id: window_days(window.start_marked_at, window.end_marked_at) for window in windows}
    windows = [window for window in windows if spans[window.item_id] >= _MIN_DAYS]
    entries = {w.item_id: EntryWindow(after=w.start_ledger_marker, until=w.end_ledger_marker) for w in windows}
    totals = (
        merge_quantities(await get_item_ledger_totals(session, ctx, spread(entries, lineage)), lineage, entries)
        if windows
        else {}
    )
    logger.debug("Consumption read: %d items with a window", len(windows))
    return {
        w.item_id: ItemConsumption(
            item_id=w.item_id,
            window_start=w.start_marked_at,
            window_end=w.end_marked_at,
            days=spans[w.item_id],
            consumed=consumed_quantity(totals.get(w.item_id, []), without_losses=True),
            cycles=w.rounds - 1,
            last_execution_id=w.end_execution_id,
            last_execution_code=format_code(w.end_code_number),
        )
        for w in windows
    }
