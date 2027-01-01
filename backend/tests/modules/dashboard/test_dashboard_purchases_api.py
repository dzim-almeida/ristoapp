"""GET /dashboard/purchases, /prices and /suppliers (Dashboard 05 §10, cases 11 to 21). Complete counts on days 1, 8 and 15
of `cycle_world.py`."""

from decimal import Decimal as D

import pytest

from tests.item_replacement import recorded_statements
from tests.modules.dashboard.conftest import DASHBOARD_URL
from tests.modules.inventory.test_purchase_totals_public import buy, undo  # noqa: F401
from tests.modules.stock_count.cycle_world import at, day, switch_sales

pytestmark = pytest.mark.anyio

PURCHASES, PRICES, SUPPLIERS = "/purchases", "/prices", "/suppliers"


@pytest.fixture(autouse=True)
def sales_off(monkeypatch):
    switch_sales(monkeypatch, False)


@pytest.fixture
async def suppliers(make_supplier):
    return {name: await make_supplier(name=name) for name in ("Norte", "Sul", "Vale")}


@pytest.fixture
def order(buy, items, suppliers):  # noqa: F811
    """Entradas of (item, kilos, R$ a kilo, day, supplier or None)."""

    async def factory(*purchases):
        lines = []
        for name, kilos, price, n, supplier in purchases:
            value = (D(kilos) * D(price)).quantize(D("0.01"))
            lines.append(await buy(items[name], str(value), str(D(kilos) * 1000), at(n), suppliers.get(supplier)))
        return lines

    return factory


@pytest.fixture
def two_cycles(order, close):
    """The meat went from R$ 10 to R$ 12,50 and the salt, from R$ 4 to R$ 3."""

    async def factory(**middle) -> list[dict]:
        counts = [await close(1)]
        await order(("Carne", 10, 10, 2, "Norte"), ("Sal", 5, 4, 3, "Vale"), ("Detergente", 1, 9, 3, "Vale"))
        counts.append(await close(8, **middle))
        await order(
            ("Carne", 20, 13, 9, "Norte"), ("Carne", 10, "11.50", 10, "Sul"), ("Sal", 10, 3, 11, None), ("Detergente", 1, 9, 12, "Vale"),
        )  # fmt: skip
        return [*counts, await close(15)]

    return factory


def prices_of(data: dict) -> list[tuple]:
    return [
        (row["item"]["name"], row["previous_price"], row["price"], row["change_percent"], row["difference"], row["previous_date"])
        for row in data["prices"]["rows"]
    ]


def adds_up(block: dict) -> bool:
    lines = [*block["rows"], block["others"], block["without_supplier"]]
    return sum(D(line["purchases_value"]) for line in lines if line) == D(block["total"])


async def test_the_last_cycle_against_the_one_before(get, two_cycles):
    """Cases 11, 14 and 19: the cleaning is in neither block."""
    await two_cycles()

    data = await get(PURCHASES)

    comparison = data["prices"]["comparison"]
    assert (comparison["kind"], comparison["cycles"], comparison["first_month"]) == ("previous_period", 1, None)
    assert prices_of(data) == [
        ("Carne", "10.0000", "12.5000", "25.0", "75.00", None), ("Sal", "4.0000", "3.0000", "-25.0", "-10.00", None),
    ]  # fmt: skip
    ring = data["suppliers"]
    assert [(row["supplier"]["name"], row["purchases_value"], row["percent"], row["overpaid_value"]) for row in ring["rows"]] == [
        ("Norte", "260.00", "64.2", "30.00"), ("Sul", "115.00", "28.4", "0.00"),
    ]  # fmt: skip
    assert (ring["without_supplier"], ring["others"]) == ({"suppliers": 0, "purchases_value": "30.00", "percent": "7.4"}, None)
    assert (ring["top_overpaid"]["supplier"]["name"], ring["top_overpaid"]["reference_supplier"]["name"]) == ("Norte", "Sul")
    assert adds_up(ring) and ring["total"] == "405.00" == (await get("/cmv"))["summary"]["purchases_value"]


async def test_the_first_cycle(get, order, two_cycles):
    """Case 12: without a cycle before it, the last purchase; the reference of the supplier has its day."""
    await order(("Carne", 1, 9, 0, "Sul"))
    counts = await two_cycles()

    data = await get(PURCHASES, period="custom", first_count_id=counts[0]["id"], last_count_id=counts[1]["id"])

    comparison = data["prices"]["comparison"]
    assert (comparison["kind"], comparison["before_day"]) == ("last_purchase", day(1).isoformat())
    assert prices_of(data) == [("Carne", "9.0000", "10.0000", "11.1", "10.00", day(0).isoformat())]
    [north, vale] = data["suppliers"]["rows"]
    assert (north["overpaid_value"], north["overpaid_items"][0]["reference_date"]) == ("10.00", day(0).isoformat())
    assert (vale["supplier"]["name"], vale["overpaid_value"]) == ("Vale", None)


async def test_the_open_cycle(get, order, two_cycles):
    """Cases 12 and 19."""
    await two_cycles()
    await order(("Carne", 2, 15, 18, "Norte"), ("Detergente", 1, 9, 18, "Vale"))

    data = await get(PURCHASES, period="open")

    assert data["prices"]["comparison"]["kind"] == "last_cycle"
    assert prices_of(data) == [("Carne", "12.5000", "15.0000", "20.0", "5.00", None)]
    assert data["suppliers"]["total"] == "30.00" == (await get("/cmv", period="open"))["summary"]["purchases_value"]


async def test_without_any_count(get, order):
    """Case 12: the last purchase of each item against the one before it."""
    await order(("Carne", 1, 9, 1, "Sul"), ("Carne", 1, 10, 3, "Sul"), ("Carne", 4, 12, 5, "Norte"), ("Sal", 1, 4, 2, None), ("Detergente", 1, 9, 3, None))
    await order(("Detergente", 1, 19, 4, None))

    data = await get(PURCHASES)

    assert data["prices"]["comparison"]["kind"] == "previous_purchase"
    assert prices_of(data) == [("Carne", "10.0000", "12.0000", "20.0", "8.00", day(3).isoformat())]
    assert adds_up(data["suppliers"]) and data["suppliers"]["total"] == "71.00" == (await get("/cmv"))["summary"]["purchases_value"]


async def test_a_month_without_a_cycle(client, as_admin, get, two_cycles):
    """Case 13."""
    await two_cycles()
    params = {"period": "month", "month": "2020-01"}

    assert await get(PURCHASES, **params) == {"prices": None, "suppliers": None}
    for path in (PRICES, SUPPLIERS):
        answer = (await client.get(f"{DASHBOARD_URL}{path}", params=params, headers=as_admin)).json()
        assert (answer["data"], answer["meta"]["total_items"]) == ([], 0)


async def test_a_reversed_purchase(get, order, undo, items, close):  # noqa: F811
    """Case 15: it leaves no price; undone in the next cycle, it lowers the total of that one."""
    await order(("Carne", 1, 10, 0, "Norte"))
    await close(1)
    same, later = await order(("Carne", 1, 90, 2, "Norte"), ("Sal", 1, 40, 3, "Vale"))
    await undo(items["Carne"], same)
    await close(8)
    await undo(items["Sal"], later, at(9))
    await order(("Carne", 1, 11, 10, "Norte"))
    await close(15)

    data = await get(PURCHASES)

    assert prices_of(data) == [("Carne", "10.0000", "11.0000", "10.0", "1.00", day(0).isoformat())]
    assert [(row["supplier"]["name"], row["purchases_value"]) for row in data["suppliers"]["rows"]] == [("Norte", "11.00"), ("Vale", "-40.00")]
    assert adds_up(data["suppliers"]) and data["suppliers"]["total"] == "-29.00" == (await get("/cmv"))["summary"]["purchases_value"]


async def test_an_item_that_changed_its_unit(get, order, buy, items, close, replace_item):  # noqa: F811
    """Case 16: a kilo is worth 5 units, so R$ 10 a kilo are R$ 2 a unit."""
    await order(("Carne", 4, 10, 0, None))
    await close(1)
    new = await replace_item(items["Carne"], "un", "1000", "5")
    await buy(new, "30.00", "10", at(3))

    data = await get(PURCHASES)

    assert prices_of(data) == [("Carne", "2.0000", "3.0000", "50.0", "10.00", day(0).isoformat())]
    assert (data["prices"]["rows"][0]["unit"], data["prices"]["rows"][0]["item"]["id"]) == ("un", str(new.id))


async def test_an_incomplete_cycle_in_the_middle(get, two_cycles, order, close):
    """Case 17: what was bought around the incomplete count is out."""
    counts = await two_cycles(exclude=("Sal",))
    await order(("Carne", 1, 20, 18, "Norte"))
    last = await close(22)

    data = await get(PURCHASES, period="custom", first_count_id=counts[0]["id"], last_count_id=last["id"])

    assert data["suppliers"]["total"] == "20.00"


@pytest.fixture
def read(client, as_admin):
    async def factory(path: str, **params) -> tuple[list[str], int]:
        response = await client.get(f"{DASHBOARD_URL}{path}", params=params, headers=as_admin)
        assert response.status_code == 200, response.text
        rows = response.json()["data"]
        return [(row["item"] if path == PRICES else row["supplier"] or {"name": None})["name"] for row in rows], response.json()["meta"]["total_items"]

    return factory


async def test_the_lists(read, two_cycles, order, items, make_item):
    """Case 18."""
    items["Alho"] = await make_item(name="Alho")
    await order(("Alho", 1, 10, 0, "Vale"))
    await order(("Alho", 1, 11, 9, "Vale"))
    await two_cycles()

    assert await read(PRICES) == (["Carne", "Sal", "Alho"], 3)
    assert await read(PRICES, direction="down") == (["Sal"], 1)
    assert await read(PRICES, direction="up") == (["Carne", "Alho"], 2)
    assert (await read(PRICES, sort="-change_percent"))[0] == ["Carne", "Alho", "Sal"]
    assert (await read(PRICES, sort="change_percent"))[0] == ["Sal", "Alho", "Carne"]
    assert (await read(PRICES, sort="name"))[0] == ["Alho", "Carne", "Sal"]
    assert await read(PRICES, search="CÁR") == (["Carne"], 1)
    assert await read(PRICES, page=2, page_size=2) == (["Alho"], 3)

    assert await read(SUPPLIERS) == (["Norte", "Sul", "Vale", None], 4)
    assert (await read(SUPPLIERS, sort="-overpaid_value"))[0] == ["Norte", "Sul", "Vale", None]
    assert (await read(SUPPLIERS, sort="name"))[0] == ["Norte", "Sul", "Vale", None]
    assert await read(SUPPLIERS, search="nor") == (["Norte"], 1)
    assert await read(SUPPLIERS, page=2, page_size=3) == ([None], 4)


async def test_another_company_and_the_roles(client, two_cycles, as_admin_b, as_stockist, as_cook):
    """Case 20."""
    await two_cycles()
    for path in (PURCHASES, PRICES, SUPPLIERS):
        url = f"{DASHBOARD_URL}{path}"
        assert [(await client.get(url, headers=headers)).status_code for headers in (as_stockist, as_cook)] == [403, 403]
    theirs = (await client.get(f"{DASHBOARD_URL}{PURCHASES}", headers=as_admin_b)).json()["data"]
    assert (theirs["prices"]["rows"], theirs["suppliers"]["total"], theirs["suppliers"]["rows"]) == ([], "0.00", [])
    for path in (PRICES, SUPPLIERS):
        assert (await client.get(f"{DASHBOARD_URL}{path}", headers=as_admin_b)).json()["data"] == []
        assert (await client.get(f"{DASHBOARD_URL}{path}", params={"sort": "foo"}, headers=as_admin_b)).status_code == 422


async def test_the_queries_do_not_grow(get, two_cycles, order, items, make_item, make_supplier, suppliers):
    """Case 21, in the open cycle."""

    async def cost() -> int:
        with recorded_statements() as statements:
            await get(PURCHASES, period="open")
        return len(statements)

    await two_cycles()
    await order(("Carne", 1, 10, 18, "Norte"))
    few = await cost()
    for n in range(15):
        items[f"Insumo {n}"], suppliers[f"F{n}"] = await make_item(name=f"Insumo {n}"), await make_supplier(name=f"F{n}")
        await order((f"Insumo {n}", 1, 10 + n, 18, f"F{n}"), (f"Insumo {n}", 1, 10, 19, "Norte"))

    assert await cost() == few
