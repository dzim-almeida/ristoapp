"""The suppliers of the period and what was paid above the lowest price (Dashboard 05 §10, cases 06 to 10). Pure."""

import uuid
from datetime import date
from decimal import Decimal as D

import pytest

from src.modules.dashboard.services.suppliers import Names, rank_suppliers, suppliers_block, without_supplier_row
from tests.modules.dashboard.purchase_rows import bought, last, stock_item

CHEESE, BEEF = stock_item("Muçarela"), stock_item("Filé mignon")
VALE, NORTE, SUL = uuid.UUID(int=1), uuid.UUID(int=2), uuid.UUID(int=3)
SUPPLIERS = {VALE: "Laticínios Vale", NORTE: "Distribuidora Norte", SUL: "Sul"} | {uuid.UUID(int=n): f"F{n}" for n in range(10, 60)}
NAMES = Names({CHEESE.id: CHEESE, BEEF.id: BEEF}, SUPPLIERS)


def overpaid(ranking) -> dict:
    return {row.supplier.name: row.overpaid_value for row in ranking.rows}


def test_two_suppliers_of_one_item():
    """Case 06: 40 kg at R$ 39 against R$ 36."""
    ranking = rank_suppliers([bought(CHEESE, 40, 39, supplier=VALE), bought(CHEESE, 20, 36, supplier=NORTE)], [], NAMES)

    assert {name: str(value) for name, value in overpaid(ranking).items()} == {"Laticínios Vale": "120.00", "Distribuidora Norte": "0.00"}
    block = suppliers_block(ranking, NAMES)
    top = block.top_overpaid
    assert (str(block.overpaid_value), block.overpaid_items_total) == ("120.00", 1)
    assert (top.item.name, top.supplier.name, str(top.price), str(top.quantity), top.purchases) == ("Muçarela", "Laticínios Vale", "39.0000", "40.000", 1)
    assert (top.reference_supplier.name, str(top.reference_price), top.reference_date) == ("Distribuidora Norte", "36.0000", None)
    assert [row.overpaid_items_total for row in block.rows] == [1, 0]


def test_the_other_one_sold_only_before():
    """Case 07: the lowest of the last purchases, with its day; one in the period wins over them."""
    older = [
        last(CHEESE, 35, date(2026, 10, 20), supplier=NORTE), last(CHEESE, 37, date(2026, 10, 2), supplier=SUL),
        last(CHEESE, 1, date(2026, 10, 2), supplier=VALE), last(CHEESE, 1, date(2026, 10, 2)),
    ]  # fmt: skip

    [case] = rank_suppliers([bought(CHEESE, 10, 39, supplier=VALE)], older, NAMES).cases
    inside = rank_suppliers([bought(CHEESE, 10, 39, supplier=VALE), bought(CHEESE, 1, 38, supplier=SUL)], older, NAMES)

    assert (case.reference_id, case.reference_day, case.overpaid) == (NORTE, date(2026, 10, 20), 40)
    assert overpaid(inside) == {"Laticínios Vale": 10, "Sul": 0}


def test_nobody_to_compare_with():
    """Case 08: a purchase without a supplier is no reference."""
    ranking = rank_suppliers([bought(CHEESE, 10, 39, supplier=VALE), bought(CHEESE, 10, 20)], [], NAMES)
    block = suppliers_block(ranking, NAMES)

    assert overpaid(ranking) == {"Laticínios Vale": None}
    assert (block.overpaid_value, block.top_overpaid, block.overpaid_items_total) == (None, None, 0)
    assert (str(block.without_supplier.purchases_value), str(block.without_supplier.percent)) == ("200.00", "33.9")
    assert without_supplier_row(ranking).supplier is None


@pytest.mark.parametrize(("count", "others"), [(5, None), (6, (1, 1)), (42, (37, 703))])
def test_the_largest_ones_and_the_others(count, others):
    """Case 09."""
    rows = [bought(BEEF, 1, n + 1, supplier=uuid.UUID(int=10 + n)) for n in range(count)]

    block = suppliers_block(rank_suppliers(rows, [], NAMES), NAMES)

    assert [row.purchases_value for row in block.rows] == [count, count - 1, count - 2, count - 3, count - 4]
    assert ((block.others.suppliers, block.others.purchases_value) if block.others else None) == others
    assert sum(row.purchases_value for row in block.rows) + (block.others.purchases_value if block.others else 0) == block.total


def test_three_suppliers():
    """Case 10: each one against the lowest of the others."""
    rows = [bought(CHEESE, 1, price, supplier=supplier) for supplier, price in ((VALE, 39), (NORTE, 36), (SUL, 37))]

    assert overpaid(rank_suppliers(rows, [], NAMES)) == {"Laticínios Vale": 3, "Sul": 1, "Distribuidora Norte": 0}


def test_an_item_dearer_at_two_suppliers_counts_once():
    """Revision 1: the block counts items; each supplier, its own; the value is still of both."""
    rows = [bought(CHEESE, 1, price, supplier=supplier) for supplier, price in ((VALE, 39), (NORTE, 36), (SUL, 37))]
    rows += [bought(BEEF, 1, 70, supplier=VALE), bought(BEEF, 1, 60, supplier=NORTE)]

    block = suppliers_block(rank_suppliers(rows, [], NAMES), NAMES)

    assert (block.overpaid_items_total, block.overpaid_value) == (2, D(14))
    assert {row.supplier.name: row.overpaid_items_total for row in block.rows} == {"Laticínios Vale": 2, "Sul": 1, "Distribuidora Norte": 0}


def test_a_reversal_of_another_period():
    """D4: it shows with its sign, so the ring adds up; a supplier with nothing stays out."""
    rows = [bought(BEEF, 1, 100, supplier=VALE), bought(CHEESE, 0, 1, supplier=NORTE, received=-30), bought(CHEESE, 0, 1, supplier=SUL, received=0)]

    block = suppliers_block(rank_suppliers(rows, [], NAMES), NAMES)

    assert [(row.supplier.name, row.purchases_value) for row in block.rows] == [("Laticínios Vale", D(100)), ("Distribuidora Norte", D(-30))]
    assert block.total == 70
