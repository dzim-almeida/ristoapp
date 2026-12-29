"""The "Insumos importantes" of the new purchase (Purchasing 03): the raw items that are running out,
by the consumption of the validated count cycles, with the projected balance, the coverage in days and
the suggested supplier. Never a quantity or a value (Revision 1). Reads only: nothing is locked or written.

The numeric rules are pure functions (`evaluate`); the reads are a fixed number of queries."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    StockItemInfo,
    Unit,
    get_item_supplier_links,
    get_last_purchases,
    get_stock_items,
    normalize_name,
    to_display,
)
from src.modules.purchasing.constants import (
    RECOMMENDATION_TARGET_DAYS,
    RECOMMENDATION_WINDOW_MIN_DAYS,
    RECOMMENDATIONS_MAX,
)
from src.modules.purchasing.schemas.purchases import ItemRefOut, SupplierRefOut
from src.modules.purchasing.schemas.recommendations import (
    ConsumptionBase,
    RecommendationOut,
    RecommendationReason,
    RecommendationsOut,
    RecommendationWindowOut,
)
from src.modules.purchasing.services import pricing, stock_projection
from src.modules.stock_count.public import ItemConsumption, get_item_consumption

_ZERO = Decimal(0)
_COVERAGE_PLACES = Decimal("0.1")
_TARGET = Decimal(RECOMMENDATION_TARGET_DAYS)


@dataclass(frozen=True, slots=True)
class Evaluation:
    """An item that enters the list, in the base unit and without rounding."""

    item: StockItemInfo
    cycle: ItemConsumption
    daily: Decimal
    projected: Decimal
    coverage: Decimal
    reasons: list[RecommendationReason]


def evaluate(item: StockItemInfo, cycle: ItemConsumption, now: datetime) -> Evaluation | None:
    """Purchasing 03 §6.2. None = the item stays out: no consumption (d <= 0, even below the minimum, V2 §8),
    already covered for the target days with a balance over the minimum, or already at the maximum."""
    daily = stock_projection.daily_consumption(cycle.consumed, cycle.days)
    if daily <= _ZERO:
        return None
    projected = stock_projection.projected_balance(item.balance, daily, stock_projection.days_since(now, cycle.window_end))
    coverage = stock_projection.coverage_days(projected, daily)
    reasons = []
    if coverage < _TARGET:
        reasons.append(RecommendationReason.COVERAGE)
    if item.min_stock is not None and projected < item.min_stock:
        reasons.append(RecommendationReason.BELOW_MIN)
    if not reasons:
        return None
    if item.max_stock is not None and projected >= item.max_stock:  # D4: already full, noise
        return None
    return Evaluation(item=item, cycle=cycle, daily=daily, projected=projected, coverage=coverage, reasons=reasons)


@dataclass(frozen=True, slots=True)
class DisplayNumbers:
    """The quantities of an item that enters, in its display unit (3 places) and the coverage (1 place)."""

    balance: Decimal
    projected_balance: Decimal
    daily_consumption: Decimal
    coverage_days: Decimal
    min_stock: Decimal | None
    max_stock: Decimal | None


def display_numbers(each: Evaluation) -> DisplayNumbers:
    unit = Unit(each.item.unit)
    return DisplayNumbers(
        balance=to_display(each.item.balance, unit),
        projected_balance=to_display(each.projected, unit),
        daily_consumption=to_display(each.daily, unit),
        coverage_days=each.coverage.quantize(_COVERAGE_PLACES, rounding=ROUND_HALF_UP),
        min_stock=to_display(each.item.min_stock, unit) if each.item.min_stock is not None else None,
        max_stock=to_display(each.item.max_stock, unit) if each.item.max_stock is not None else None,
    )


async def list_recommendations(session: AsyncSession, ctx: TenantContext) -> RecommendationsOut:
    now = datetime.now(UTC)
    consumption = await get_item_consumption(session, ctx, min_window_days=RECOMMENDATION_WINDOW_MIN_DAYS)
    stock = await get_stock_items(session, ctx, list(consumption))
    # Raw and active only: a semi-prepared item is not bought and an inactive one is not wanted (decision 19)
    counted = [stock[item_id] for item_id in consumption if item_id in stock and stock[item_id].kind == ItemKind.RAW and stock[item_id].is_active]
    entering = [
        evaluation for info in counted if (evaluation := evaluate(info, consumption[info.id], now)) is not None
    ]
    entering.sort(key=lambda each: (each.coverage, normalize_name(each.item.name), str(each.item.id)))
    shown = entering[:RECOMMENDATIONS_MAX]

    shown_ids: list[uuid.UUID] = [each.item.id for each in shown]
    links = await get_item_supplier_links(session, ctx, shown_ids)
    last_purchases = await get_last_purchases(session, ctx, shown_ids)

    items = []
    for each in shown:
        info, cycle = each.item, each.cycle
        unit = Unit(info.unit)
        numbers = display_numbers(each)
        suggestion = pricing.suggest_supplier(links.get(info.id, []), last_purchases.get(info.id))
        link, source = suggestion if suggestion is not None else (None, None)
        items.append(
            RecommendationOut(
                item=ItemRefOut(id=info.id, name=info.name, sku=info.sku, unit=unit, base_unit=BaseUnit(info.base_unit)),
                category=info.category,
                balance=numbers.balance,
                projected_balance=numbers.projected_balance,
                daily_consumption=numbers.daily_consumption,
                coverage_days=numbers.coverage_days,
                min_stock=numbers.min_stock,
                max_stock=numbers.max_stock,
                reasons=each.reasons,
                suggested_supplier=SupplierRefOut(id=link.supplier_id, name=link.supplier_name) if link is not None else None,
                suggested_supplier_source=source,
                window=RecommendationWindowOut(
                    start=cycle.window_start,
                    end=cycle.window_end,
                    days=cycle.days,
                    cycles=cycle.cycles,
                    last_count_code=cycle.last_execution_code,
                ),
            )
        )
    return RecommendationsOut(
        generated_at=now,
        window_min_days=RECOMMENDATION_WINDOW_MIN_DAYS,
        target_days=RECOMMENDATION_TARGET_DAYS,
        consumption_base=ConsumptionBase.READY if counted else ConsumptionBase.NONE,
        total=len(entering),
        items=items,
    )
