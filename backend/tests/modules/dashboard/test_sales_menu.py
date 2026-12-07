"""GET /api/v1/dashboard/sales-menu (Dashboard 04 §10). The ranking follows the last closed cycle (real
closings, stock count tests); the postings and the recipes are written straight into the database."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.dashboard.services import sales_menu as sales_menu_service
from src.modules.sales.database.model import SalePostingProduct
from tests.modules.dashboard.conftest import DASHBOARD_URL, close_at  # noqa: F401
from tests.modules.stock_count.cycle_world import day, move_cut

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/sales-menu"
D = Decimal


async def menu(client, headers, **params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
def sold(db_session, make_posting):
    """A posting of [start, end] with its products: (target, quantity, revenue[, name])."""

    async def factory(start, end, products, *, company=None, **columns):
        posting = await make_posting(company, period_start=start, period_end=end, confirmed_at=datetime.now(UTC), **columns)
        for position, (target, quantity, revenue, *name) in enumerate(products, start=1):
            kind = "ignore" if target is None else "resale_item" if getattr(target, "is_resale", False) else "recipe"
            db_session.add(
                SalePostingProduct(
                    company_id=posting.company_id, posting_id=posting.id, position=position,
                    product_name=name[0] if name else getattr(target, "name", "Ignorado"), quantity=D(quantity),
                    revenue=D(revenue) if revenue is not None else None, target_kind=kind,
                    recipe_id=target.id if kind == "recipe" else None, item_id=target.id if kind == "resale_item" else None,
                    recipe_name=(name[0] if name else target.name) if kind == "recipe" else None,
                )  # fmt: skip
            )
        await db_session.flush()
        return posting

    return factory


@pytest.fixture
async def cycle(client, as_admin, db_session, stock):
    """Two closings, days 1 and 8 (22:00): the sales days of the cycle are the days 2 to 8."""
    return [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8)]


@pytest.fixture
async def dishes(make_recipe, stock):
    """Four final dishes costing R$ 4.00 per portion (100 g of beef at R$ 0.04/g) at different prices."""
    return {
        name: await make_recipe(name, lines=[(stock["Carne"], 100)], menu_price=D(price))
        for name, price in (("Pizza", "20.00"), ("Açaí", "16.00"), ("Burger", "14.00"), ("Salada", "40.00"))
    }


@pytest.fixture
async def soda(make_item):
    return await make_item(name="Refrigerante", base_unit="un", unit="un", is_resale=True)


async def whole(sold, products, start=2, end=8, **kwargs):
    return await sold(day(start), day(end), products, **kwargs)


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 1."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_the_admin_reads_it_without_cache(client, as_admin):
    """Case 1."""
    assert (await client.get(URL, headers=as_admin)).headers["cache-control"] == "no-store"


async def test_never_posted_a_sale(client, as_admin, cycle, dishes):
    """Cases 2, 18, 21 and 25: no sales hides the performance and the filter; the menu is there; no cycle either."""
    data = await menu(client, as_admin)

    assert (data["uses_sales"], data["performance"], data["category_options"]) == (False, None, [])
    assert data["cycle"] is not None and data["menu_costs"]["total_dishes"] == 4


async def test_after_reversing_the_only_posting(client, as_admin, admin_a, cycle, dishes, sold):
    """Case 3: a reversed posting does not make the restaurant a user of sales."""
    reversed_columns = {
        "status": "reversed", "reversed_at": datetime.now(UTC), "reversed_by": admin_a[0].id,
        "reversed_by_name": "Admin A", "reversal_reason": "Arquivo errado",
    }  # fmt: skip
    await whole(sold, [(dishes["Pizza"], "3", "90.00")], **reversed_columns)

    assert (await menu(client, as_admin))["uses_sales"] is False


async def test_the_same_dish_in_two_postings_adds_up(client, as_admin, cycle, dishes, sold):
    """Case 4: rank 1, and the body has no revenue."""
    await whole(sold, [(dishes["Pizza"], "3", "90.00")], start=2, end=4)
    await whole(sold, [(dishes["Pizza"], "2", None)], start=5, end=8)

    performance = (await menu(client, as_admin))["performance"]

    [row] = performance["top"]
    assert (row["rank"], row["name"], row["quantity"], row["kind"]) == (1, "Pizza", "5.000", "recipe")
    assert set(row) == {"rank", "kind", "target_id", "name", "quantity"}  # case 17: no revenue
    assert performance["state"] == "ready" and performance["total_groups"] == 1


async def test_top_and_bottom_have_five_rows(client, as_admin, cycle, dishes, soda, sold, make_recipe, stock):
    """Cases 5 and 6: ordered by quantity, name and id; the bottom comes least first and only with more than five groups."""
    extra = [await make_recipe(f"Extra {n}", lines=[(stock["Carne"], 50)]) for n in range(3)]
    await whole(sold, [(dishes["Pizza"], "9", None), (dishes["Açaí"], "8", None), (dishes["Burger"], "7", None), (dishes["Salada"], "6", None), (soda, "5", None)])
    assert (await menu(client, as_admin))["performance"]["bottom"] == []  # five groups
    await whole(sold, [(extra[0], "4", None), (extra[1], "3", None), (extra[2], "2", None)], start=2, end=8)

    performance = (await menu(client, as_admin))["performance"]

    assert [r["name"] for r in performance["top"]] == ["Pizza", "Açaí", "Burger", "Salada", "Refrigerante"]
    assert [r["rank"] for r in performance["top"]] == [1, 2, 3, 4, 5]
    assert [r["name"] for r in performance["bottom"]] == ["Extra 2", "Extra 1", "Extra 0", "Refrigerante", "Salada"]
    assert performance["total_groups"] == 8


async def test_ignored_and_zero_products_do_not_show(client, as_admin, cycle, dishes, soda, sold):
    """Cases 7 and 8: an ignored product is out, resale comes as `resale_item`; `total_groups` counts only sales."""
    await whole(sold, [(None, "9", "99.00"), (soda, "4", None), (dishes["Pizza"], "1", None)])

    performance = (await menu(client, as_admin))["performance"]

    assert [(r["name"], r["kind"]) for r in performance["top"]] == [("Refrigerante", "resale_item"), ("Pizza", "recipe")]
    assert performance["total_groups"] == 2


async def test_the_category_filter(client, as_admin, cycle, dishes, soda, sold, make_recipe, make_recipe_category, stock):
    """Cases 9, 10, 11 and 12."""
    sweets = await make_recipe_category(name="Doces")
    cake = await make_recipe("Bolo", lines=[(stock["Carne"], 50)], category=sweets)
    await whole(sold, [(dishes["Pizza"], "5", None), (cake, "3", None), (soda, "2", None)])

    everything = await menu(client, as_admin)
    resale = await menu(client, as_admin, category="resale")
    in_category = await menu(client, as_admin, category=str(sweets.id))

    assert [r["name"] for r in everything["performance"]["top"]] == ["Pizza", "Bolo", "Refrigerante"] and everything["category"] == "all"
    assert [r["name"] for r in resale["performance"]["top"]] == ["Refrigerante"] and resale["performance"]["dishes_without_sales"] is None
    assert [r["name"] for r in in_category["performance"]["top"]] == ["Bolo"] and in_category["category"] == str(sweets.id)
    for unknown in (str(uuid.uuid4()),):
        assert (await menu(client, as_admin, category=unknown))["performance"]["top"] == []
    assert (await client.get(URL, params={"category": "abc"}, headers=as_admin)).status_code == 422


async def test_a_category_of_another_company_is_empty(client, as_admin, cycle, dishes, sold, make_recipe_category, company_b):
    """Case 12."""
    other = await make_recipe_category(company_b, name="Alheia")
    await whole(sold, [(dishes["Pizza"], "5", None)])

    data = await menu(client, as_admin, category=str(other.id))

    assert data["performance"]["top"] == [] and data["performance"]["total_groups"] == 0


async def test_full_coverage_counts_the_dishes_without_sales(client, as_admin, cycle, dishes, sold, make_recipe, stock):
    """Cases 13 and 22: an active dish that sold is not counted; an inactive one that sold shows and is not counted either."""
    old = await make_recipe("Antiga", lines=[(stock["Carne"], 100)], is_active=False)
    await whole(sold, [(dishes["Pizza"], "5", None), (old, "2", None)])

    performance = (await menu(client, as_admin))["performance"]

    assert [r["name"] for r in performance["top"]] == ["Pizza", "Antiga"]
    assert (performance["state"], performance["dishes_without_sales"]) == ("ready", 3)
    assert performance["coverage"] == {"covered_days": 7, "days": 7, "gaps": [], "missing_days": []}


async def test_a_posting_that_crosses_the_edge(client, as_admin, cycle, dishes, sold):
    """Case 14, and the window of case 26: Monday to Sunday starts a day before the first sales day."""
    await whole(sold, [(dishes["Pizza"], "5", None)], start=2, end=8)
    await whole(sold, [(dishes["Burger"], "9", None)], start=1, end=3)  # starts on the day of the start cut: out

    performance = (await menu(client, as_admin))["performance"]

    assert (performance["state"], performance["left_out_postings"], performance["dishes_without_sales"]) == ("partial", 1, None)
    assert [r["name"] for r in performance["top"]] == ["Pizza"]


async def test_a_day_without_a_posting(client, as_admin, cycle, dishes, sold):
    """Case 15."""
    await whole(sold, [(dishes["Pizza"], "5", None)], start=2, end=4)
    await whole(sold, [(dishes["Burger"], "1", None)], start=6, end=8)

    performance = (await menu(client, as_admin))["performance"]

    assert performance["state"] == "partial"
    assert performance["coverage"]["missing_days"] == [day(5).isoformat()] and performance["coverage"]["covered_days"] == 6


async def test_a_sale_outside_the_cycle_still_means_uses_sales(client, as_admin, cycle, dishes, sold):
    """Cases 16 and 33: a posting a year ago makes the restaurant a user of sales; none inside the cycle is `no_sales`."""
    await sold(day(-300), day(-290), [(dishes["Pizza"], "5", None)])

    data = await menu(client, as_admin)

    assert data["uses_sales"] is True
    assert (data["performance"]["state"], data["performance"]["top"], data["performance"]["total_groups"]) == ("no_sales", [], 0)


async def test_the_menu_costs(client, as_admin, cycle, dishes, make_recipe, stock):
    """Cases 18, 19, 20, 21 and 23: the five highest CMV%, the counters count all of them; an inactive dish and a sub-recipe are out."""
    for n in range(3):
        await make_recipe(f"Barato {n}", lines=[(stock["Carne"], 10)], menu_price=D("80.00"))
    await make_recipe("Inativa", lines=[(stock["Carne"], 100)], is_active=False)
    await make_recipe("Molho", recipe_type="sub_recipe", lines=[(stock["Carne"], 100)])

    costs = (await menu(client, as_admin))["menu_costs"]

    assert costs["total_dishes"] == 7 and costs["missing_cost_count"] == 0 and len(costs["dishes"]) == 5
    assert [d["name"] for d in costs["dishes"]][:3] == ["Burger", "Açaí", "Pizza"]  # CMV 28.6 %, 25.0 %, 20.0 %
    first = costs["dishes"][0]
    assert (first["cost_per_portion"], first["menu_price"], first["cmv_percent"], first["health"]) == ("4.00", "14.00", "28.6", "balanced")


async def test_the_menu_does_not_follow_the_filter(client, as_admin, cycle, dishes, sold):
    """Case 21."""
    await whole(sold, [(dishes["Pizza"], "5", None)])

    base = (await menu(client, as_admin))["menu_costs"]

    assert (await menu(client, as_admin, category="resale"))["menu_costs"] == base


async def test_no_dish_at_all(client, as_admin, cycle):
    """Case 23."""
    costs = (await menu(client, as_admin))["menu_costs"]

    assert (costs["total_dishes"], costs["dishes"]) == (0, [])


async def test_the_category_options(client, as_admin, cycle, dishes, sold, make_recipe_category):
    """Case 24: only active categories, by name."""
    await make_recipe_category(name="Bebidas")
    await make_recipe_category(name="Antigas", is_active=False)
    await whole(sold, [(dishes["Pizza"], "5", None)])

    names = [o["name"] for o in (await menu(client, as_admin))["category_options"]]

    assert names == sorted(names) and "Bebidas" in names and "Antigas" not in names


async def test_without_a_closed_cycle(client, as_admin, dishes, sold):
    """Case 25: with sales but no cycle."""
    await sold(day(2), day(8), [(dishes["Pizza"], "5", None)])

    data = await menu(client, as_admin)

    assert (data["cycle"], data["performance"], data["category_options"]) == (None, None, [])
    assert data["menu_costs"]["total_dishes"] == 4


async def test_the_window_is_the_one_of_the_cycle(client, as_admin, cycle, dishes, sold):
    """Case 26: from the day after the start cut to the day of the end cut, whole."""
    await whole(sold, [(dishes["Pizza"], "1", None)], start=2, end=2)  # the day after the start cut: in
    await whole(sold, [(dishes["Burger"], "1", None)], start=8, end=8)  # the day of the end cut: in, even with the cut at 22:00
    await whole(sold, [(dishes["Salada"], "1", None)], start=1, end=1)  # the day of the start cut: out

    performance = (await menu(client, as_admin))["performance"]

    assert sorted(r["name"] for r in performance["top"]) == ["Burger", "Pizza"] and performance["counted_postings"] == 2


async def test_two_closings_on_the_same_day_have_no_window(monkeypatch, client, as_admin, db_session, stock, dishes, sold):
    """Case 27: no sales day, and the ranking is never called."""
    await close_at(client, as_admin, db_session, stock, 1)
    second = await close_at(client, as_admin, db_session, stock, None)
    await move_cut(db_session, second, 1, 23)  # 23:00 of the same operational day
    await sold(day(1), day(1), [(dishes["Pizza"], "5", None)])

    async def never(*args, **kwargs):
        raise AssertionError("the ranking was read")

    monkeypatch.setattr(sales_menu_service, "get_menu_ranking", never)

    performance = (await menu(client, as_admin))["performance"]

    assert (performance["state"], performance["coverage"], performance["top"], performance["total_groups"]) == ("no_window", None, [], 0)


async def test_with_two_cycles_the_ranking_is_the_newest(client, as_admin, db_session, stock, dishes, sold):
    """Case 28."""
    closings = [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8, 15)]
    await sold(day(2), day(8), [(dishes["Pizza"], "5", None)])
    await sold(day(9), day(15), [(dishes["Burger"], "7", None)])

    data = await menu(client, as_admin)

    assert data["cycle"]["execution_id"] == closings[2]["id"]
    assert [r["name"] for r in data["performance"]["top"]] == ["Burger"]


@pytest.mark.parametrize("param", ["cycle", "period"])
async def test_a_cycle_or_period_in_the_query_is_refused(client, as_admin, param):
    """Case 29."""
    response = await client.get(URL, params={param: "x"}, headers=as_admin)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "VALIDATION_ERROR")


async def test_missing_cost_counts_dishes_not_ingredients(client, as_admin, make_recipe, make_item, stock):
    """Case 30: one dish with two ingredients without a cost counts one."""
    plain = [await make_item(name=f"Sem custo {n}") for n in range(2)]
    await make_recipe("Prato incompleto", lines=[(plain[0], 50), (plain[1], 50)])
    await make_recipe("Prato completo", lines=[(stock["Carne"], 50)])

    costs = (await menu(client, as_admin))["menu_costs"]

    assert (costs["total_dishes"], costs["missing_cost_count"]) == (2, 1)


async def test_another_company_is_not_seen(client, as_admin_b, cycle, dishes, sold):
    """Case 31."""
    await whole(sold, [(dishes["Pizza"], "5", None)])

    data = await menu(client, as_admin_b)

    assert (data["uses_sales"], data["cycle"], data["performance"], data["category_options"]) == (False, None, None, [])
    assert data["menu_costs"] == {"total_dishes": 0, "missing_cost_count": 0, "dishes": []}


async def test_the_cost_in_queries_and_no_writes(client, as_admin, db_engine, cycle, dishes, sold):
    """Cases 32 and 36."""
    await whole(sold, [(dishes["Pizza"], "5", None), (dishes["Burger"], "2", None)])
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await menu(client, as_admin)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert not [s for s in statements if s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
    assert len(statements) <= 60


@pytest.mark.parametrize(("cents", "health"), [(2790, "profitable"), (2800, "balanced"), (3500, "balanced"), (3510, "alert")])
async def test_the_health_comes_as_a_stable_text(client, as_admin, make_recipe, make_item, add_balance, cents, health):
    """Case 35: the bands at 27.9, 28.0, 35.0 and 35.1 %."""
    item = await make_item(name="Insumo")
    await add_balance(item, 100000, D("0.01"))
    await make_recipe("Prato", lines=[(item, cents)], menu_price=D("100.00"))

    [dish] = (await menu(client, as_admin))["menu_costs"]["dishes"]

    assert dish["health"] == health
