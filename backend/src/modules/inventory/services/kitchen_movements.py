"""The movements of the kitchen (Inventory 33 §6; count decision 126): readings, returns, leftovers,
completed orders, discards and declared losses, each with the quantity of the action itself."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.core.schemas import PaginationParams
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.constants import MY_MOVEMENTS_DAYS
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import LabelReturnKind, LossCause, MovementType, StockMovement
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.schemas.kitchen_movements import KitchenItemOut, KitchenMovementOut
from src.modules.inventory.services import lots
from src.modules.inventory.units import to_display


async def _line_outs(session: AsyncSession, ctx: TenantContext, rows) -> dict[uuid.UUID, KitchenMovementOut]:
    ids = [movement.id for movement, _ in rows]
    uses = await repository.uses_of_movements(session, company_id=ctx.company_id, movement_ids=ids)
    returns = await repository.returns_of_movements(session, company_id=ctx.company_id, movement_ids=ids)
    returned_uses = await repository.get_label_uses(
        session, company_id=ctx.company_id, use_ids=[entry.use_id for entry in returns.values()]
    )
    allocations = await repository.allocations_of_movements(session, company_id=ctx.company_id, movement_ids=ids)
    lot_ids = {use.lot_id for use in [*uses.values(), *returned_uses.values()]} | {
        movement.lot_id for movement, _ in rows if movement.lot_id
    } | {a.lot_id for parts in allocations.values() for a in parts if a.lot_id}
    lot_rows = {row.lot.id: row for row in await repository.get_lot_rows(session, company_id=ctx.company_id, lot_ids=list(lot_ids))}
    portions = await repository.portions_of(session, company_id=ctx.company_id, lot_ids=list(lot_ids))
    labels = {lot_id: lots.portion_labels(row.lot, portions.get(lot_id, [])) for lot_id, row in lot_rows.items()}
    outs = {}
    for movement, item in rows:
        use = uses.get(movement.id)
        entry = returns.get(movement.id)
        if entry is not None:
            use = returned_uses[entry.use_id]
        if movement.movement_type == MovementType.PRODUCTION_OUTPUT:
            kind, lot_id = "production", movement.lot_id
        elif movement.movement_type == MovementType.WASTE:
            kind, lot_id = "discard", next((a.lot_id for a in allocations.get(movement.id, []) if a.lot_id), None)
        elif entry is not None:
            kind = "label_leftover" if entry.kind == LabelReturnKind.LEFTOVER else "label_return"
            lot_id = use.lot_id
        else:
            kind, lot_id = "label_use", use.lot_id
        label = None
        if use is not None:
            portion = entry.leftover_portion_id if entry is not None and entry.leftover_portion_id else use.portion_id
            label = labels[use.lot_id].get(portion)
        outs[movement.id] = KitchenMovementOut(
            id=movement.id,
            kind=kind,
            occurred_at=movement.created_at,
            actor_name=movement.actor_name,
            item=KitchenItemOut(id=item.id, name=item.name, unit=Unit(item.unit)),
            quantity=to_display(abs(movement.quantity), Unit(item.unit)),
            lot_code=lot_rows[lot_id].lot.code if lot_id in lot_rows else None,
            label=label,
            reference_code=movement.reference_code,
            use_id=use.id if use is not None and entry is None else None,
            loss_id=None,
            cause=None,
            can_edit=None,
        )
    return outs


async def list_kitchen_movements(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    since: datetime,
    params: PaginationParams,
    actor_id: uuid.UUID | None = None,
    actor_name: str | None = None,
) -> tuple[list[KitchenMovementOut], int]:
    """Newest first. Each source brings at most the end of the page; they are merged in memory. A
    context without a user (the device, Operational 09) may edit a loss not yet counted: the
    correction checks the author by the PIN."""
    user_id = getattr(ctx, "user_id", None)
    window = params.offset + params.page_size
    rows, line_total = await repository.kitchen_lines(
        session, company_id=ctx.company_id, since=since, actor_id=actor_id, actor_name=actor_name, limit=window
    )
    losses, loss_total = await repository.kitchen_losses(
        session, company_id=ctx.company_id, since=since, actor_id=actor_id, actor_name=actor_name, limit=window
    )
    lines = await _line_outs(session, ctx, rows)
    entries: list[tuple[datetime, KitchenMovementOut]] = [(movement.created_at, lines[movement.id]) for movement, _ in rows]
    for loss, item in losses:
        closed = item.last_counted_at is not None and loss.occurred_at <= item.last_counted_at
        entries.append(
            (
                loss.created_at,
                KitchenMovementOut(
                    id=loss.id,
                    kind="declared_loss",
                    occurred_at=loss.occurred_at,
                    actor_name=loss.actor_name,
                    item=KitchenItemOut(id=item.id, name=item.name, unit=Unit(item.unit)),
                    quantity=to_display(loss.quantity, Unit(item.unit)),
                    lot_code=None,
                    label=None,
                    reference_code=loss.reference_code,
                    use_id=None,
                    loss_id=loss.id,
                    cause=LossCause(loss.cause),
                    can_edit=ctx.role == CompanyRole.ADMIN or (user_id in (None, loss.created_by) and not closed),
                ),
            )
        )
    entries.sort(key=lambda pair: pair[0], reverse=True)
    return [out for _, out in entries[params.offset : window]], line_total + loss_total


async def list_my_movements(
    session: AsyncSession, ctx: SecurityContext, params: PaginationParams
) -> tuple[list[KitchenMovementOut], int]:
    """"Minhas movimentações": what the person did in the last days (count decision 126)."""
    since = lots.now_utc() - timedelta(days=MY_MOVEMENTS_DAYS)
    return await list_kitchen_movements(session, ctx, since=since, params=params, actor_id=ctx.user_id)


__all__ = ["StockMovement"]
