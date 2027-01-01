"""GET /dashboard/dishes and /dashboard/dishes/chart (Dashboard 04 §10, cases 08 to 18). Complete counts on days 1, 8
and 15 of `cycle_world.py`, with their days of sales confirmed."""

from decimal import Decimal as D

import pytest

from src.modules.sales.database.model import SalePostingProduct
from tests.item_replacement import recorded_statements
from tests.modules.dashboard.conftest import DASHBOARD_URL
from tests.modules.stock_count.cycle_world import confirm_sales_day, sales_on, switch_sales

pytestmark = pytest.mark.anyio

CHART, LIST = "/dishes/chart", "/dishes"
BOTH = {"period": "last_3_cycles"}


@pytest.fixture(autouse=True)
def sales_are_on(monkeypatch):
    switch_sales(monkeypatch, True)


@pytest.fixture
async def menu(items, make_item, make_recipe, write):
    """R$ 0,01 a gram of meat: the steak costs R$ 10,00 of R$ 40,00 and the salad, R$ 3,00 of R$ 30,00. Nobody
    knows the cost of the risotto nor, today, of the soda."""
    items["Arroz"] = rice = await make_item(name="Arroz")
    outside = items["Detergente"].group_id  # no count requires the soda
    soda = await make_item(name="Refrigerante", base_unit="un", unit="un", is_resale=True, group_id=outside)
    await write(("Carne", "start", "1000.00", 0))
    beef = items["Carne"]
    return {
        "steak": await make_recipe("Filé grelhado", lines=[(beef, 1000)], menu_price=D(40)),
        "salad": await make_recipe("Salada", lines=[(beef, 300)], menu_price=D(30)),
        "risotto": await make_recipe("Risoto", lines=[(rice, 100)], menu_price=D(50)),
        "old": await make_recipe("Prato antigo", lines=[(beef, 500)], is_active=False),
        "sauce": await make_recipe("Molho base", recipe_type="sub_recipe", lines=[(beef, 100)], item=items["Molho"]),
        "soda": soda,
    }


@pytest.fixture
def counts(client, as_admin, menu, close):
    async def factory(*days: int) -> list[dict]:
        found = []
        for n in days:
            found.append(await close(n))
            await confirm_sales_day(client, as_admin, found[-1], n)
        return found

    return factory


@pytest.fixture
def sell(db_session, make_posting, menu):
    """A posting of days [first, last]: {dish: (units, cost of one or None, menu price)}."""

    async def factory(first: int, last: int, revenue: str | None = None, **products):
        posting = await sales_on(db_session, make_posting, first, last)
        for position, (name, (units, cost, price)) in enumerate(products.items()):
            target = menu[name]
            of = {"target_kind": "resale_item", "item_id": target.id} if name == "soda" else {"target_kind": "recipe", "recipe_id": target.id}
            if cost is not None:
                of |= {"unit_cost": D(cost), "menu_price": D(price) if price else None, "missing_cost": False}
            db_session.add(
                SalePostingProduct(
                    company_id=posting.company_id, posting_id=posting.id, position=position, product_name=target.name,
                    quantity=D(units), revenue=D(revenue) if revenue else None, **of,
                )  # fmt: skip
            )
        await db_session.flush()

    return factory


def sold(data: dict) -> dict:
    return {row["name"]: row["sold"] for row in data["dishes"]}


TODAY = [("Salada", "3.00", "10.0", None), ("Filé grelhado", "10.00", "25.0", None)]


def numbers(data: dict) -> list[tuple]:
    return [(row["name"], row["cost"], row["cmv_percent"], row["sold"]) for row in data["dishes"]]


async def test_with_the_sales_off(client, as_admin, get, counts, sell, menu, monkeypatch):
    """Case 08, and §9: the numbers of the recipe screen."""
    await counts(1, 8)
    await sell(2, 8, steak=(5, "11.00", "44.00"))
    switch_sales(monkeypatch, False)

    data = await get(CHART)

    assert (data["source"], data["cycles"], data["cycles_with_sales"], numbers(data)) == ("recipes", 1, 0, TODAY)
    assert (data["dishes_total"], data["out_of_chart"]) == (2, 1)
    shown = (await client.get(f"/api/v1/recipes/recipes/{menu['steak'].id}", headers=as_admin)).json()["data"]["financials"]
    assert (shown["cmv_percent"], shown["health"]) == (data["dishes"][1]["cmv_percent"], data["dishes"][1]["health"])


async def test_the_sales_of_two_cycles(get, counts, sell):
    """Case 09: the quantities add up and the recorded costs are used."""
    await counts(1, 8, 15)
    await sell(2, 8, steak=(5, "11.00", "44.00"))
    await sell(9, 15, revenue="80.00", steak=(5, "12.00", "46.00"), soda=(10, "2.00", None))

    data = await get(CHART, **BOTH)

    assert (data["source"], data["cycles"], data["cycles_with_sales"]) == ("sales", 2, 2)
    assert numbers(data) == [
        ("Salada", "3.00", "10.0", "0.000"), ("Refrigerante", "2.00", "25.0", "10.000"), ("Filé grelhado", "11.50", "25.6", "10.000"),
    ]  # fmt: skip
    assert [row["kind"] for row in data["dishes"]] == ["dish", "resale", "dish"]


async def test_only_the_cycles_that_can_be_compared(get, counts, sell):
    """Case 10 (decision B): the answer says how many entered."""
    await counts(1, 8, 15)
    await sell(2, 5, steak=(50, "11.00", "44.00"))
    await sell(9, 15, steak=(5, "12.00", "46.00"))

    data = await get(CHART, **BOTH)

    assert (data["source"], data["cycles"], data["cycles_with_sales"]) == ("sales", 2, 1)
    assert sold(data)["Filé grelhado"] == "5.000"


async def test_the_same_week_twice(get, counts, sell):
    """Case 12: never counted twice, the cycle is left out."""
    await counts(1, 8)
    await sell(2, 8, steak=(5, "11.00", "44.00"))
    await sell(2, 8, steak=(5, "11.00", "44.00"))

    data = await get(CHART)

    assert (data["source"], numbers(data)) == ("recipes", TODAY)


async def test_without_a_cycle_to_use(get, counts, sell):
    """Case 11: no count, a month without a cycle, and no posting."""
    none = await get(CHART)
    await counts(1, 8)
    unsold = await get(CHART)
    await sell(2, 8, steak=(5, "11.00", "44.00"))
    empty = await get(CHART, period="month", month="2020-01")

    assert [(data["source"], data["cycles"]) for data in (none, unsold, empty)] == [("recipes", 0), ("recipes", 1), ("recipes", 0)]
    assert numbers(none) == numbers(unsold) == numbers(empty) == TODAY


async def test_the_open_cycle(get, counts, sell):
    """Case 13: up to the last day posted; nothing posted since the count, the recipes of now."""
    await counts(1, 8)
    await sell(2, 8, steak=(5, "11.00", "44.00"))
    before = await get(CHART, period="open")
    await sell(9, 12, steak=(3, "11.00", "44.00"))
    after = await get(CHART, period="open")

    assert (before["source"], before["cycles"], before["cycles_with_sales"]) == ("recipes", 1, 0)
    assert (after["source"], after["cycles_with_sales"], sold(after)["Filé grelhado"]) == ("sales", 1, "3.000")


async def test_an_inactive_dish_and_a_sub_recipe(get, counts, sell):
    """Case 14: out, even sold."""
    await counts(1, 8)
    await sell(2, 8, old=(5, "11.00", "44.00"), steak=(1, None, None))

    data = await get(CHART)

    assert set(sold(data)) == {"Salada", "Filé grelhado"}
    assert [row["estimated"] for row in data["dishes"]] == [False, True]


@pytest.fixture
def listed(client, as_admin, counts, sell):
    async def factory(**params) -> tuple[list[str], int]:
        response = await client.get(f"{DASHBOARD_URL}{LIST}", params=params, headers=as_admin)
        assert response.status_code == 200, response.text
        return [row["name"] for row in response.json()["data"]], response.json()["meta"]["total_items"]

    return factory


async def test_the_list(get, counts, sell, listed):
    """Cases 15 and 16: without a CMV % at the end, except by name."""
    await counts(1, 8)
    await sell(2, 8, steak=(5, "11.00", "44.00"), soda=(9, "2.00", None), risotto=(20, None, None))

    assert (await listed())[0] == ["Filé grelhado", "Salada", "Refrigerante", "Risoto"]
    assert (await listed(sort="cmv_percent"))[0] == ["Salada", "Filé grelhado", "Refrigerante", "Risoto"]
    assert (await listed(sort="-cost"))[0] == ["Filé grelhado", "Salada", "Refrigerante", "Risoto"]
    assert (await listed(sort="-sold"))[0] == ["Filé grelhado", "Salada", "Risoto", "Refrigerante"]
    assert (await listed(sort="name"))[0] == ["Filé grelhado", "Refrigerante", "Risoto", "Salada"]
    assert await listed(search="FILE") == (["Filé grelhado"], 1)
    assert await listed(page=2, page_size=3) == (["Risoto"], 4)
    left_out = await listed(out_of_chart="true")
    assert left_out == (["Refrigerante", "Risoto"], (await get(CHART))["out_of_chart"])
    issues = {row["name"]: (row["issue"], row["cost"]) for row in await get(LIST, out_of_chart="true")}
    assert issues == {"Refrigerante": ("no_price", "2.00"), "Risoto": ("missing_cost", None)}


async def test_another_company_and_the_roles(client, menu, as_admin_b, as_stockist, as_cook):
    """Case 17."""
    for path in (CHART, LIST):
        url = f"{DASHBOARD_URL}{path}"
        assert [(await client.get(url, headers=headers)).status_code for headers in (as_stockist, as_cook)] == [403, 403]
        theirs = (await client.get(url, headers=as_admin_b)).json()["data"]
        assert (theirs["dishes"] if path == CHART else theirs) == []
    assert (await client.get(f"{DASHBOARD_URL}{LIST}", params={"sort": "foo"}, headers=as_admin_b)).status_code == 422


async def test_the_queries_do_not_grow(get, counts, sell, make_recipe, items):
    """Case 18."""

    async def cost() -> int:
        with recorded_statements() as statements:
            await get(CHART)
        return len(statements)

    await counts(1, 8)
    await sell(2, 8, steak=(5, "11.00", "44.00"), soda=(9, "2.00", None))
    few = await cost()
    for n in range(20):
        await make_recipe(f"Prato {n}", lines=[(items["Carne"], 100 + n)])

    assert await cost() == few
