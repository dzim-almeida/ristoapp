"""The ledger line that closes a reversal made after a cost adjustment (Transactions 25; agreement of the
unit and the cost, decisions 17 to 21).

The cost a person set keeps holding after the reversal, so taking the old value out of the ledger would
leave it different from the stock value. The difference goes into a line of its own, pointing to the
reversal: the reversal stays the exact opposite of its original."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, MovementType, StockMovement
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.services import ledger
from src.modules.inventory.units import factor_to_base
from src.modules.inventory.valuation import stock_value


def compensation_reason(reversal_id: uuid.UUID) -> str:
    return f"Compensação do estorno {ledger.movement_code(reversal_id)}"


@dataclass(frozen=True, slots=True)
class CostState:
    """Balance (base unit) and average cost of an item at one point of its ledger."""

    balance: Decimal
    average: Decimal | None

    @property
    def value(self) -> Decimal:
        return stock_value(self.balance, self.average)


async def stage_compensation(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    *,
    original_entry: int,
    reversal: StockMovement,
    reversed_value: Decimal,
    before: CostState,
) -> StockMovement | None:
    """Writes what the reversal leaves missing. None when no person adjusted the cost after the reversed
    line, or when nothing is missing. The item is locked; no commit.

    `original_entry`: entry_number of the first reversed line of the item; `reversal`: its last reversal
    line, already in the ledger; `reversed_value`: the sum of the reversal lines; `before`: the item
    right before them."""
    adjusted_at = await repository.last_cost_adjustment_after(
        session, company_id=ctx.company_id, item_id=item.id, entry_number=original_entry
    )
    if adjusted_at is None:
        return None
    after = CostState(reversal.balance_after, reversal.average_cost_after)
    difference = after.value - before.value - reversed_value
    if difference == 0:
        return None
    unit = Unit(item.unit)
    movement = StockMovement(
        item_id=item.id,
        movement_type=MovementType.COST_ADJUSTMENT,
        compensates_id=reversal.id,
        input_quantity=Decimal(0),
        input_unit=unit,
        applied_factor=factor_to_base(unit),
        quantity=Decimal(0),
        total_value=difference,
        # Null when the reversal left the item without balance and without cost
        unit_cost=reversal.average_cost_after,
        average_cost_after=reversal.average_cost_after,
        reason=compensation_reason(reversal.id),
    )
    # Never before the adjustment: an older cycle valued the stock at the cost of that time (D4)
    return await ledger.append(session, ctx, movement, effective_at=max(reversal.effective_at, adjusted_at))
