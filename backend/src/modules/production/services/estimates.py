"""What the stock count reads of the orders (Production 20 §6.5; count decisions 113, 116, 119 and 133).
Read only. Exposed by public.py."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.production.constants import format_code
from src.modules.production.database import repository
from src.modules.production.database.model import ProductionOrder


@dataclass(frozen=True, slots=True)
class EstimateWindow:
    start: datetime | None  # exclusive; None = since ever
    end: datetime  # inclusive


@dataclass(frozen=True, slots=True)
class OrderRefInfo:
    id: uuid.UUID
    code: str
    recipe_name: str


@dataclass(frozen=True, slots=True)
class CountOrders:
    open_at_cut: list[OrderRefInfo]
    completed_while_measuring: list[OrderRefInfo]


def _ref(order: ProductionOrder) -> OrderRefInfo:
    return OrderRefInfo(id=order.id, code=format_code(order.code_year, order.code_number), recipe_name=order.recipe_name)


async def get_item_estimates(
    session: AsyncSession, ctx: TenantContext, windows: Mapping[uuid.UUID, EstimateWindow]
) -> dict[uuid.UUID, Decimal]:
    """By the recipes, what the orders completed inside the window of each item used of it (base unit)."""
    result: dict[uuid.UUID, Decimal] = {item_id: Decimal(0) for item_id in windows}
    if not windows:
        return result
    rows = await repository.completed_requirements(
        session, company_id=ctx.company_id, item_ids=list(windows), end=max(window.end for window in windows.values())
    )
    for item_id, closed_at, required in rows:
        window = windows[item_id]
        if closed_at <= window.end and (window.start is None or closed_at > window.start):
            result[item_id] += required
    return result


async def get_count_orders(
    session: AsyncSession, ctx: TenantContext, *, measuring_from: datetime, cut_at: datetime
) -> CountOrders:
    """Orders open at the cut of a count, and completed while it was measured (count decision 119)."""
    opened = await repository.orders_open_at(session, company_id=ctx.company_id, moment=cut_at)
    completed = await repository.completed_orders(session, company_id=ctx.company_id, start=measuring_from, end=cut_at)
    return CountOrders(open_at_cut=[_ref(o) for o in opened], completed_while_measuring=[_ref(o) for o in completed])


async def get_cancelled_loss_orders(
    session: AsyncSession, ctx: TenantContext, *, start: datetime | None, end: datetime
) -> list[OrderRefInfo]:
    """Orders cancelled with a loss in (start, end]: the labels read in them are a loss (count decision 92)."""
    orders = await repository.cancelled_with_loss(session, company_id=ctx.company_id, start=start, end=end)
    return [_ref(order) for order in orders]
