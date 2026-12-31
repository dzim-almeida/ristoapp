"""The November of the specification (ESPECIFICACAO-DO-MODULO §10; Dashboard 06 §6), on fixed dates of 2026: the month of
a cycle depends on the calendar, and every date is past. The ledger is written by hand and the counts go through the
API, as in `cycle_world.py`, whose days are asked here by the distance from its own day zero."""

from datetime import date
from decimal import Decimal as D

import pytest

from src.modules.sales.database.model import SalePostingProduct
from tests.modules.inventory.test_purchase_totals_public import buy  # noqa: F401
from tests.modules.stock_count.cycle_world import D0, at, confirm_sales_day, sales_on


def n(month: int, day: int) -> int:
    return (date(2026, month, day) - D0).days


OCTOBER, FIRST, SECOND = n(10, 19), n(11, 2), n(11, 16)  # a day inside each cycle
COUNTS = (n(10, 12), n(10, 26), n(11, 9), n(12, 3))
GROUPS = {
    "Carnes": ("Filé mignon", "Costela", "Frango"), "Bebidas": ("Cerveja", "Vinho"), "Hortifrúti": ("Tomate", "Alface"),
    "Laticínios": ("Muçarela", "Creme de leite"), "Secos": ("Arroz", "Farinha"),
}  # fmt: skip
SUPPLIERS = (
    "Boi Bom", "Distribuidora Norte", "Hortifrúti Serra", "Laticínios Vale", "Casa dos Grãos", "Aviário", "Adega", "Empório",
)  # fmt: skip

# What was in stock on 26/10 but for the purchases of October, which only give the "Antes" of the prices
OPENING = {
    "Filé mignon": "2380.00", "Costela": "4700.00", "Cerveja": "4100.00", "Tomate": "338.00", "Alface": "1500.00",
    "Muçarela": "455.00", "Creme de leite": "1300.00", "Arroz": "3150.00", "Molho da casa": "1300.00",
}  # fmt: skip
# (item, supplier, kilos, R$ a kilo); 100 kilos where the price does not matter
PURCHASES = {
    OCTOBER: [("Filé mignon", "Boi Bom", 10, "62.00"), ("Muçarela", "Laticínios Vale", 10, "34.50"), ("Tomate", "Hortifrúti Serra", 10, "6.20")],
    FIRST: [
        ("Filé mignon", "Boi Bom", 30, "67.00"), ("Costela", "Boi Bom", 100, "35.90"), ("Frango", "Aviário", 100, "12.00"),
        ("Cerveja", "Distribuidora Norte", 100, "22.00"), ("Vinho", "Adega", 100, "5.00"), ("Tomate", "Hortifrúti Serra", 35, "8.10"),
        ("Alface", "Hortifrúti Serra", 100, "21.165"), ("Muçarela", "Laticínios Vale", 40, "39.00"),
        ("Creme de leite", "Laticínios Vale", 100, "5.40"), ("Arroz", "Casa dos Grãos", 100, "8.00"), ("Farinha", "Empório", 100, "5.00"),
        ("Detergente", None, 100, "8.00"),
    ],
    SECOND: [
        ("Filé mignon", "Boi Bom", 54, "67.00"), ("Costela", "Boi Bom", 100, "79.82"), ("Costela", None, 100, "10.00"),
        ("Cerveja", "Distribuidora Norte", 100, "46.80"), ("Cerveja", None, 100, "2.20"), ("Tomate", "Hortifrúti Serra", 60, "8.10"),
        ("Alface", "Hortifrúti Serra", 100, "39.14"), ("Muçarela", "Distribuidora Norte", 20, "36.00"),
        ("Creme de leite", "Laticínios Vale", 100, "30.00"), ("Creme de leite", None, 100, "0.80"),
        ("Arroz", "Casa dos Grãos", 100, "18.00"), ("Arroz", None, 100, "6.00"), ("Detergente", None, 100, "15.00"),
    ],
}  # fmt: skip
# (item, cause, first cycle, second cycle); without a cause, a manual loss
LOSSES = [
    ("Alface", "spoiled", 170, 350), ("Costela", "prep_error", 110, 230), ("Cerveja", None, 70, 150), ("Cerveja", "dropped", 70, 140),
    ("Arroz", "other", 50, 80), ("Creme de leite", "contamination", 30, 50),
]  # fmt: skip
# What the counts found missing, in the CMV of each group but for the losses
COUNTED = {
    OCTOBER: {"Arroz": "50.00"},
    FIRST: {
        "Filé mignon": "2100.00", "Frango": "1200.00", "Costela": "3790.00", "Vinho": "500.00", "Cerveja": "1960.00", "Tomate": "283.50",
        "Alface": "1946.50", "Muçarela": "1500.00", "Creme de leite": "670.00", "Farinha": "500.00", "Arroz": "850.00",
    },
    SECOND: {
        "Filé mignon": "3528.00", "Costela": "8742.00", "Cerveja": "4310.00", "Tomate": "486.00", "Alface": "3364.00", "Muçarela": "780.00",
        "Creme de leite": "2870.00", "Arroz": "2020.00",
    },
}  # fmt: skip
PREPARED = {FIRST: ("3300.00", "3400.00"), SECOND: ("5800.00", "5900.00")}  # made, left
# days, revenue, expected of raw items and of the preparations
SALES = [((n(10, 27), n(11, 9)), "50160.00", "11210.00", "3386.00"), ((n(11, 10), n(12, 3)), "84480.00", "18390.00", "5900.00")]
# menu price, cost of one, units sold in each cycle
DISHES = {
    "Filé à parmegiana": ("61.90", "21.50", 112, 200), "Picanha na chapa": ("97.90", "38.00", 48, 100),
    "Risoto de camarão": ("78.90", "27.40", 41, 80), "Hambúrguer da casa": ("39.00", "11.20", 100, 186), "Salada Caesar": ("34.00", "8.10", 70, 128),
}  # fmt: skip


@pytest.fixture
async def items(make_item, make_item_group):
    """The items of the restaurant, in place of the ones of the other tests."""
    found = {}
    for group_name, names in GROUPS.items():
        group = await make_item_group(name=group_name)
        found |= {name: await make_item(name=name, group=group) for name in names}
    preparations, cleaning = await make_item_group(name="Preparos", is_system=True), await make_item_group(name="Limpeza")
    cleaning.counts_in_cmv = False
    found["Molho da casa"] = await make_item(name="Molho da casa", kind="semi_prepared", group=preparations)
    return found | {"Detergente": await make_item(name="Detergente", group=cleaning)}


@pytest.fixture
async def november(client, as_admin, db_session, items, make_supplier, make_recipe, make_posting, buy, write, lose, close) -> list[dict]:  # noqa: F811
    """The four complete counts, oldest first; the sales need the comparison on."""
    suppliers = {name: await make_supplier(name=name) for name in SUPPLIERS}
    await write(*((name, "start", value, COUNTS[0]) for name, value in OPENING.items()))
    counts = [await close(COUNTS[0])]
    for cycle, (inside, closing) in enumerate(zip((OCTOBER, FIRST, SECOND), COUNTS[1:], strict=True)):
        for name, supplier, kilos, price in PURCHASES[inside]:
            value = str((D(kilos) * D(price)).quantize(D("0.01")))
            await buy(items[name], value, str(kilos * 1000), at(inside), suppliers.get(supplier))
        for name, cause, *values in LOSSES if cycle else ():
            value = f"{values[cycle - 1]}.00"
            await (lose(name, value, inside + 1, cause) if cause else write((name, "waste", f"-{value}", inside + 1)))
        if cycle:
            made, left = PREPARED[inside]
            await write(("Molho da casa", "make", made, inside), ("Molho da casa", "read", f"-{left}", inside + 1))
        await write(*((name, "count", f"-{value}", inside + 2) for name, value in COUNTED[inside].items()))
        counts.append(await close(closing))
    for count, day in zip(counts, COUNTS, strict=True):
        await confirm_sales_day(client, as_admin, count, day)

    recipes = {
        name: await make_recipe(name, lines=[(items["Costela"], 100)], menu_price=D(price)) for name, (price, *_) in DISHES.items()
    }
    for cycle, ((first, last), revenue, raw, prepared) in enumerate(SALES):
        lines = {items["Costela"]: ("1000", raw), items["Molho da casa"]: ("1000", prepared)}
        posting = await sales_on(db_session, make_posting, first, last, revenue, lines=lines)
        for position, (name, (price, cost, *units)) in enumerate(DISHES.items()):
            db_session.add(
                SalePostingProduct(
                    company_id=posting.company_id, posting_id=posting.id, position=position, product_name=name, quantity=D(units[cycle]),
                    target_kind="recipe", recipe_id=recipes[name].id, unit_cost=D(cost), menu_price=D(price), missing_cost=False,
                )  # fmt: skip
            )
    await db_session.flush()
    return counts
