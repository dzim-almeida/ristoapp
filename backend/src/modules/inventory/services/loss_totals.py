"""The losses of a window by category, read from the ledger (Inventory 45; dashboard decisions 2, 3, 5
and 11). The loss is the `waste` line, at the cost it recorded: the same number as the "losses" part
of the CMV of the cycle (`CyclePartsOut.losses`) and as the lines Movimentações lists for `waste`.
Contract only: no route, no role check, no commit."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.constants import EXPIRED_LOSS_REASON
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import LossCause, StockOrigin

_ZERO = Decimal("0.00")


class LossCategory(StrEnum):
    """The six loss categories of the dashboard (decision 5 of 2026-12-07), in display order."""

    EXPIRED = "expired"  # Vencido
    SPOILED = "spoiled"  # Estragou
    COUNT_DISCARD = "count_discard"  # Descarte da contagem
    DROPPED = "dropped"  # Queda ou quebra
    CANCELLED_ORDER = "cancelled_order"  # OP cancelada
    OTHER = "other"  # Outras causas


_ORDER = {category: index for index, category in enumerate(LossCategory)}


@dataclass(frozen=True, slots=True)
class LossCategoryTotal:
    category: LossCategory
    value: Decimal  # R$ that left, 2 places, net of the reversals dated in the window; may be negative
    lines: int  # waste lines of the category dated in the window (reversals not counted)
    without_value_count: int  # old declared losses of the category, with no ledger line (decision 3)


@dataclass(frozen=True, slots=True)
class LossTotals:
    total_value: Decimal  # sum of the categories' value; equals CyclePartsOut.losses of the same window
    without_value_count: int
    by_category: list[LossCategoryTotal]  # categories with lines, a value or an old loss; highest value first, then enum order


def classify_loss(
    *, origin: str | None, reason: str | None, cause: LossCause | str | None, has_reference: bool = False
) -> LossCategory:
    """The category of a loss; the first rule that matches wins (Inventory 45 §6.2). For a reversal, the
    attributes are the ones of the original."""
    if origin == StockOrigin.STOCK_COUNT:
        return LossCategory.COUNT_DISCARD
    if origin == StockOrigin.PRODUCTION or has_reference:
        return LossCategory.CANCELLED_ORDER
    if reason == EXPIRED_LOSS_REASON:
        return LossCategory.EXPIRED
    if cause == LossCause.SPOILED:
        return LossCategory.SPOILED
    if cause == LossCause.DROPPED:
        return LossCategory.DROPPED
    return LossCategory.OTHER


async def get_loss_totals(session: AsyncSession, ctx: TenantContext, *, after: datetime, until: datetime) -> LossTotals:
    """The losses dated in (after, until] (dashboard decision 11), by the date of the fact: the waste
    lines at the cost they recorded, by category, and the old declared losses without a line, apart
    (decision 3). A reversal counts in the window of its own date, with the category of its original.
    Dates without a time zone raise ValueError; after >= until gives zeros without a query."""
    if any(moment.tzinfo is None or moment.utcoffset() is None for moment in (after, until)):
        raise ValueError("after and until must carry a timezone")
    if after >= until:
        return LossTotals(total_value=_ZERO, without_value_count=0, by_category=[])
    values: dict[LossCategory, list] = {}  # category: [value, lines, without_value_count]

    def slot(category: LossCategory) -> list:
        return values.setdefault(category, [_ZERO, 0, 0])

    for row in await repository.waste_totals(session, company_id=ctx.company_id, after=after, until=until):
        entry = slot(classify_loss(origin=row.origin, reason=EXPIRED_LOSS_REASON if row.is_expired else None, cause=row.cause))
        entry[0] += row.value
        entry[1] += row.lines
    for row in await repository.unlinked_declared_losses(session, company_id=ctx.company_id, after=after, until=until):
        slot(classify_loss(origin=None, reason=None, cause=row.cause, has_reference=row.has_reference))[2] += row.count
    by_category = sorted(
        (LossCategoryTotal(category, value, lines, without) for category, (value, lines, without) in values.items()),
        key=lambda total: (-total.value, _ORDER[total.category]),
    )
    return LossTotals(
        total_value=sum((total.value for total in by_category), _ZERO),
        without_value_count=sum(total.without_value_count for total in by_category),
        by_category=by_category,
    )
