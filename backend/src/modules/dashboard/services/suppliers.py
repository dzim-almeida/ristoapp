"""How much was bought from each supplier and what was paid above the lowest price of the others (Dashboard 05 §6.3).
Pure."""

import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from src.modules.dashboard.schemas.common import RefOut
from src.modules.dashboard.schemas.purchases import OtherSuppliersOut, OverpaidItemOut, SupplierRowOut, SuppliersOut
from src.modules.dashboard.services.numbers import ZERO, money, percent, total
from src.modules.dashboard.services.prices import Bought, price_out, quantity_out
from src.modules.inventory.public import PurchaseTotal, StockItemInfo, SupplierLastPurchase
from src.modules.stock_count.public import operational_day

BLOCK_ROWS = 5  # suppliers of the ring, and items of an open supplier


@dataclass(frozen=True, slots=True)
class Case:
    """An item from one supplier against the lowest price of another one."""

    item_id: uuid.UUID
    supplier_id: uuid.UUID
    bought: Bought
    reference_id: uuid.UUID
    reference_price: Decimal
    reference_day: date | None  # when the other one sold only before the period

    @property
    def overpaid(self) -> Decimal:
        return max(ZERO, self.bought.value - self.reference_price * self.bought.quantity)


def compare_suppliers(rows: Iterable[PurchaseTotal], last: Iterable[SupplierLastPurchase]) -> list[Case]:
    """Every item of a supplier that has whom to compare with. Without a supplier, a purchase neither compares nor
    is a reference. `last`: the last purchases before the period, used when nobody else sold the item in it."""
    period: dict[uuid.UUID, dict[uuid.UUID, Bought]] = {}
    for row in rows:
        if row.supplier_id is not None and row.priced_quantity > 0:
            suppliers = period.setdefault(row.item_id, {})
            suppliers[row.supplier_id] = suppliers.get(row.supplier_id, Bought()).plus(row)
    older: dict[uuid.UUID, list[tuple[Decimal, uuid.UUID, date | None]]] = {}
    for each in last:
        if each.supplier_id is not None:
            older.setdefault(each.item_id, []).append((each.unit_cost, each.supplier_id, operational_day(each.received_at)))
    cases = []
    for item_id, suppliers in period.items():
        inside = [(bought.price, supplier_id, None) for supplier_id, bought in suppliers.items()]
        for supplier_id, bought in suppliers.items():
            others = [offer for offer in inside if offer[1] != supplier_id]
            others = others or [offer for offer in older.get(item_id, []) if offer[1] != supplier_id]
            if others:
                price, reference_id, day = min(others, key=lambda offer: (offer[0], offer[1]))
                cases.append(Case(item_id, supplier_id, bought, reference_id, price, day))
    return cases


@dataclass(frozen=True, slots=True)
class Ranking:
    """The suppliers of the period, the largest purchases first, and what had no supplier."""

    total: Decimal
    rows: Sequence[SupplierRowOut]
    without_supplier: Decimal
    cases: Sequence[Case] = field(default_factory=tuple)  # above the lowest price, the largest first
    compared: bool = False


@dataclass(frozen=True, slots=True)
class Names:
    items: Mapping[uuid.UUID, StockItemInfo]
    suppliers: Mapping[uuid.UUID, str]

    def supplier(self, supplier_id: uuid.UUID) -> RefOut:
        return RefOut(id=supplier_id, name=self.suppliers[supplier_id])


def _case_out(case: Case, names: Names) -> OverpaidItemOut:
    item = names.items[case.item_id]
    return OverpaidItemOut(
        item=RefOut(id=case.item_id, name=item.name), unit=item.unit, supplier=names.supplier(case.supplier_id),
        price=price_out(case.bought.price, item), quantity=quantity_out(case.bought.quantity, item),
        purchases=case.bought.purchases, reference_supplier=names.supplier(case.reference_id),
        reference_price=price_out(case.reference_price, item), reference_date=case.reference_day,
        overpaid_value=money(case.overpaid),
    )  # fmt: skip


def rank_suppliers(rows: Sequence[PurchaseTotal], last: Iterable[SupplierLastPurchase], names: Names) -> Ranking:
    values: dict[uuid.UUID | None, Decimal] = {}
    for row in rows:
        values[row.supplier_id] = values.get(row.supplier_id, ZERO) + row.received_value
    whole = total(values.values())
    without = values.pop(None, ZERO)
    order = sorted((each for each in values if values[each] != 0), key=lambda each: (-values[each], each))
    cases = [case for case in compare_suppliers(rows, last) if case.supplier_id in order]
    above = sorted((case for case in cases if money(case.overpaid) > 0), key=lambda case: (-case.overpaid, case.item_id, case.supplier_id))

    def row_of(supplier_id: uuid.UUID) -> SupplierRowOut:
        compared = [case for case in cases if case.supplier_id == supplier_id]
        own = [case for case in above if case.supplier_id == supplier_id]
        return SupplierRowOut(
            supplier=names.supplier(supplier_id), purchases_value=money(values[supplier_id]),
            percent=percent(values[supplier_id], whole),
            overpaid_value=money(total(case.overpaid for case in own)) if compared else None,
            overpaid_items=[_case_out(case, names) for case in own[:BLOCK_ROWS]], overpaid_items_total=len(own),
        )  # fmt: skip

    return Ranking(whole, [row_of(supplier_id) for supplier_id in order], without, above, bool(cases))


def without_supplier_row(ranking: Ranking) -> SupplierRowOut | None:
    if ranking.without_supplier == 0:
        return None
    return SupplierRowOut(
        supplier=None, purchases_value=money(ranking.without_supplier), percent=percent(ranking.without_supplier, ranking.total),
        overpaid_value=None, overpaid_items=[], overpaid_items_total=0,
    )  # fmt: skip


def suppliers_block(ranking: Ranking, names: Names) -> SuppliersOut:
    """The largest ones; the others and what had no supplier, each in one line."""

    def line(suppliers: int, value: Decimal) -> OtherSuppliersOut:
        return OtherSuppliersOut(suppliers=suppliers, purchases_value=money(value), percent=percent(value, ranking.total))

    rest = ranking.rows[BLOCK_ROWS:]
    return SuppliersOut(
        total=money(ranking.total), rows=ranking.rows[:BLOCK_ROWS],
        others=line(len(rest), total(row.purchases_value for row in rest)) if rest else None,
        without_supplier=line(0, ranking.without_supplier) if ranking.without_supplier != 0 else None,
        overpaid_value=money(total(case.overpaid for case in ranking.cases)) if ranking.compared else None,
        overpaid_items_total=len({case.item_id for case in ranking.cases}),
        top_overpaid=_case_out(ranking.cases[0], names) if ranking.cases else None,
    )  # fmt: skip
