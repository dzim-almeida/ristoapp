"""What each item cost now and before (Dashboard 05 §6.2). Pure. Prices per base unit, exact until the answer: the
row shows them by the display unit."""

import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from src.modules.dashboard.schemas.common import PeriodKind, RefOut
from src.modules.dashboard.schemas.periods import PeriodStage
from src.modules.dashboard.schemas.purchases import ComparisonOut, PriceRowOut
from src.modules.dashboard.services.numbers import ZERO, money, percent
from src.modules.dashboard.services.timeline import Selection, months_before
from src.modules.inventory.public import PurchaseTotal, RecentPurchase, StockItemInfo, SupplierLastPurchase, factor_to_base
from src.modules.stock_count.public import operational_day

_PRICE = Decimal("0.0001")
_QUANTITY = Decimal("0.001")


@dataclass(frozen=True, slots=True)
class Before:
    price: Decimal
    day: date | None  # of the last purchase; None when it is the mean of the previous period


@dataclass(frozen=True, slots=True)
class Bought:
    """The Entradas of an item, never reversed."""

    value: Decimal = ZERO
    quantity: Decimal = ZERO  # base unit
    purchases: int = 0

    @property
    def price(self) -> Decimal:
        return self.value / self.quantity

    def plus(self, row: PurchaseTotal) -> "Bought":
        return Bought(self.value + row.priced_value, self.quantity + row.priced_quantity, self.purchases + row.purchases)


def price_out(per_base: Decimal, item: StockItemInfo) -> Decimal:
    return (per_base * factor_to_base(item.unit)).quantize(_PRICE, rounding=ROUND_HALF_UP)


def quantity_out(base: Decimal, item: StockItemInfo) -> Decimal:
    return (base / factor_to_base(item.unit)).quantize(_QUANTITY, rounding=ROUND_HALF_UP)


def bought_by_item(rows: Iterable[PurchaseTotal]) -> dict[uuid.UUID, Bought]:
    """The suppliers and the cycles together: the sum over the sum, never the mean of the means."""
    found: dict[uuid.UUID, Bought] = {}
    for row in rows:
        found[row.item_id] = found.get(row.item_id, Bought()).plus(row)
    return {item_id: each for item_id, each in found.items() if each.quantity > 0}


def before_period(previous: Iterable[PurchaseTotal], last: Iterable[SupplierLastPurchase]) -> dict[uuid.UUID, Before]:
    """The mean of the previous period or, without a purchase in it, the latest one before this period."""
    latest: dict[uuid.UUID, SupplierLastPurchase] = {}
    for each in sorted(last, key=lambda each: (each.received_at, each.entry_number)):
        latest[each.item_id] = each
    dated = {item_id: Before(each.unit_cost, operational_day(each.received_at)) for item_id, each in latest.items()}
    return dated | {item_id: Before(each.price, None) for item_id, each in bought_by_item(previous).items()}


def last_against_the_one_before(
    recent: Mapping[uuid.UUID, tuple[RecentPurchase, ...]]
) -> tuple[dict[uuid.UUID, Bought], dict[uuid.UUID, Before]]:
    """Without any complete count there is no period to compare: the last purchase against the previous one."""
    now = {item_id: Bought(each[0].unit_cost * each[0].quantity_base, each[0].quantity_base, 1) for item_id, each in recent.items()}
    before = {
        item_id: Before(each[1].unit_cost, operational_day(each[1].received_at)) for item_id, each in recent.items() if len(each) > 1
    }
    return now, before


def price_rows(
    now: Mapping[uuid.UUID, Bought], before: Mapping[uuid.UUID, Before], items: Mapping[uuid.UUID, StockItemInfo]
) -> list[PriceRowOut]:
    """The items whose price changed, the largest difference first, up or down. The first purchase of an item, or
    one after a purchase for free, has nothing to compare."""
    rows = []
    for item_id, bought in now.items():
        old = before.get(item_id)
        if old is None:
            continue
        difference = money(bought.value - old.price * bought.quantity)
        change = percent(bought.price - old.price, old.price)
        if difference == 0 or change is None:
            continue
        item = items[item_id]
        rows.append(
            PriceRowOut(
                item=RefOut(id=item_id, name=item.name), unit=item.unit, previous_price=price_out(old.price, item),
                price=price_out(bought.price, item), change_percent=change, quantity=quantity_out(bought.quantity, item),
                difference=difference, previous_date=old.day,
            )  # fmt: skip
        )
    return sorted(rows, key=lambda row: (-abs(row.difference), row.item.name, row.item.id))


def comparison_of(selection: Selection) -> ComparisonOut:
    """What "Antes" is, for the sentence of the block."""
    nothing = {"cycles": 0, "first_month": None, "last_month": None, "year": None, "before_day": None}
    if selection.stage is PeriodStage.NO_COUNT:
        return ComparisonOut(kind="previous_purchase", **nothing)
    if not selection.previous:
        start = selection.cycles[0].start if selection.cycles else selection.open_from
        return ComparisonOut(kind="last_purchase", **(nothing | {"before_day": start.day}))
    if not selection.cycles:
        return ComparisonOut(kind="last_cycle", **nothing)
    if selection.period is PeriodKind.YEAR:
        of = {"year": selection.year - 1}
    elif selection.first_month is not None:
        first, last = months_before(selection.first_month, selection.last_month)
        of = {"first_month": first, "last_month": last}
    else:
        of = {"cycles": len(selection.previous)}
    return ComparisonOut(kind="previous_period", **(nothing | of))
