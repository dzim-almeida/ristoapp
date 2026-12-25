"""The only way a line enters the stock ledger (Transactions 01). The caller has locked the
item (lock_item, decision 20) or has just inserted it in this transaction."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import MONEY_PLACES, MOVEMENT_CODE_LENGTH
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, LossCause, MovementType, StockMovement
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.units import factor_to_base, to_display
from src.modules.inventory.valuation import round_half_up

# The `reason` of the waste line of a loss, by cause (count decision 105)
CAUSE_LABELS = {
    LossCause.SPOILED: "Estragou",
    LossCause.DROPPED: "Queda ou quebra",
    LossCause.CONTAMINATION: "Contaminação",
    LossCause.PREP_ERROR: "Erro de preparo",
    LossCause.OTHER: "Outro",
}


def movement_code(movement_id: uuid.UUID) -> str:
    """"MV-" + the first 8 hex chars of the id, upper case (decision 29). Depends on random
    ids (uuid4): with uuid7 the first chars are the clock and would repeat (Transactions 02 D7)."""
    return "MV-" + movement_id.hex[:MOVEMENT_CODE_LENGTH].upper()


def reversal_effective_at(item: InventoryItem, original: StockMovement, now: datetime) -> datetime:
    """Count decision 148: a reversal takes the date of its line, unless a validated count measured
    the item after that line (last_counted_at, the marker of Inventory 28 D10); then it is dated now
    and falls in the open cycle. Pure: the caller has locked the item."""
    if item.last_counted_at is not None and original.effective_at < item.last_counted_at:
        return now
    return original.effective_at


def waste_line(
    item: InventoryItem,
    quantity: Decimal,
    average: Decimal,
    *,
    cause: LossCause,
    justification: str,
    typed: Decimal | None = None,
    unit: Unit | None = None,
) -> StockMovement:
    """A `waste` line of `quantity` (base unit, positive) at the average cost of the moment, to be
    appended. `typed` and `unit`: what the person typed; without them, the display unit of the item."""
    unit = unit or Unit(item.unit)
    return StockMovement(
        item_id=item.id,
        movement_type=MovementType.WASTE,
        input_quantity=-(typed if typed is not None else to_display(quantity, unit)),
        input_unit=unit,
        applied_factor=factor_to_base(unit),
        quantity=-quantity,
        total_value=-round_half_up(quantity * average, MONEY_PLACES),
        unit_cost=average,
        average_cost_after=average,
        reason=CAUSE_LABELS[cause],
        notes=justification,
    )


async def append(
    session: AsyncSession,
    ctx: SecurityContext,
    movement: StockMovement,
    *,
    device_id: uuid.UUID | None = None,
    effective_at: datetime | None = None,
) -> StockMovement:
    """Fills company, author, author name, device, date of the fact and balance after, then inserts
    the line. The CHECK balance_after >= 0 is the last defence: the friendly refusal is the use
    case's.

    device_id: the operational device that wrote the line (Transactions 15; operational decision
    30), as text and without a foreign key between modules. None from the web app.

    effective_at: when the fact happened (count decision 130); None = now. A reversal takes the one
    of the line it reverses. It never changes the order of the ledger, the balance nor the average."""
    now = datetime.now(UTC)
    if effective_at is not None and (effective_at.tzinfo is None or effective_at > now):
        raise InventoryContractError("the date of the fact needs a time zone and is never in the future")
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=movement.item_id)
    balance = latest.balance_after if latest else Decimal(0)
    movement.company_id = ctx.company_id
    movement.created_by = ctx.user_id
    movement.actor_name = ctx.name
    movement.device_id = str(device_id) if device_id else None
    movement.effective_at = effective_at or now
    movement.balance_after = balance + movement.quantity
    return await repository.add_movement(session, movement)
