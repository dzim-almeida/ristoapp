"""GET /api/v1/dashboard/stock (Dashboard 03 §10, cases 1 to 16 and 18; case 17, the local day, is the
Inventory 43 case 17). Today's position: no cycle, no period."""

from decimal import Decimal

import pytest
from sqlalchemy import event

from tests.modules.dashboard.conftest import DASHBOARD_URL, close_at, put  # noqa: F401
from tests.modules.inventory.conftest import LEVEL_SCENARIO, level_scenario  # noqa: F401

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/stock"
ITEMS = "/api/v1/inventory/items"
LOTS = "/api/v1/inventory/lots"


async def stock_of(client, headers) -> dict:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def total_of(client, headers, url: str, **params) -> int:
    response = await client.get(url, params=params | {"page_size": 1}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["meta"]["total_items"]


@pytest.fixture
async def semi(make_item):
    return await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 1."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_the_admin_reads_the_three_blocks_without_cache(client, as_admin):
    """Cases 1, 13 and 16: nothing at all is a quiet 200 with zeros, and no cycle or `unlotted_items` in the body."""
    response = await client.get(URL, headers=as_admin)

    assert response.headers["cache-control"] == "no-store"
    data = response.json()["data"]
    assert set(data) == {"generated_at", "value", "below_minimum", "expiry"}
    assert set(data["expiry"]) == {"as_of", "expired", "within_24h", "in_2_to_3_days", "expiring_total"}
    assert (data["value"]["total_value"], data["value"]["categories"], data["value"]["last_complete_count"]) == ("0.00", [], None)
    assert (data["below_minimum"]["total"], data["expiry"]["expiring_total"]) == (0, 0)


async def test_two_categories_by_value_with_their_share(client, as_admin, make_category, make_item, add_balance):
    """Cases 2 and 6."""
    meats, dairy = await make_category(name="Carnes"), await make_category(name="Laticínios")
    await add_balance(await make_item(name="Picanha", category=meats), 30000)  # R$ 300.00
    await add_balance(await make_item(name="Queijo", category=dairy), 10000)  # R$ 100.00
    await add_balance(await make_item(name="Sal"), 1000)  # R$ 10.00, in the default category

    value = (await stock_of(client, as_admin))["value"]

    assert [(c["name"], c["value"], c["share_percent"]) for c in value["categories"]] == [
        ("Carnes", "300.00", "73.2"), ("Laticínios", "100.00", "24.4"), (value["categories"][2]["name"], "10.00", "2.4"),
    ]  # fmt: skip
    assert Decimal(value["total_value"]) == sum(Decimal(c["value"]) for c in value["categories"]) == Decimal("410.00")
    summary = (await client.get(f"{ITEMS}/summary", headers=as_admin)).json()["data"]
    assert value["total_value"] == summary["total_stock_value"]


async def test_no_stock_has_no_share(client, as_admin, make_item):
    """Case 3."""
    await make_item(name="Vazio")

    value = (await stock_of(client, as_admin))["value"]

    assert (value["categories"], value["items_with_balance"]) == ([], 0)


async def test_an_item_without_cost_and_an_inactive_one(client, as_admin, make_item, add_balance, add_movement):
    """Cases 4 and 5: no cost counts in the coverage and is worth zero; inactive with balance is in the doughnut; empty is out."""
    await add_balance(await make_item(name="Arroz"), 1000)
    await add_movement(await make_item(name="Feijão"), quantity="500")
    await add_balance(await make_item(name="Soja", is_active=False), 2000)
    await make_item(name="Vazio")

    value = (await stock_of(client, as_admin))["value"]

    assert (value["items_with_balance"], value["items_without_cost"], value["total_value"]) == (3, 1, "30.00")
    assert [(c["items_with_balance"], c["items_without_cost"]) for c in value["categories"]] == [(3, 1)]


async def test_below_the_minimum_splits_and_leaves_the_inactive_out(client, as_admin, level_scenario):  # noqa: F811
    """Cases 7 and 8: Açúcar is out of stock; Batata, Cebola and Damasco are below the minimum with balance; Gengibre is inactive."""
    data = await stock_of(client, as_admin)

    assert data["below_minimum"] == {"total": 4, "out_of_stock": 1, "below_minimum_with_balance": 3}
    summary = (await client.get(f"{ITEMS}/summary", headers=as_admin)).json()["data"]
    assert data["below_minimum"]["total"] == summary["below_minimum"]


async def test_the_expiry_bands(client, as_admin, semi, make_lot):
    """Cases 9 and 10: expired, within 24 h, 25 h (inside today + 2 whatever the hour), 4 days (out) and a depleted lot."""
    await make_lot(semi, code="OP-2026-901", expires_in=-2, produced_ago=80)
    await make_lot(semi, code="OP-2026-902", expires_in=23)
    await make_lot(semi, code="OP-2026-903", expires_in=25)
    await make_lot(semi, code="OP-2026-904", expires_in=96)
    depleted = await make_lot(semi, code="OP-2026-905", expires_in=12)
    depleted.balance = Decimal(0)

    expiry = (await stock_of(client, as_admin))["expiry"]

    assert (expiry["expired"], expiry["within_24h"], expiry["in_2_to_3_days"], expiry["expiring_total"]) == (1, 1, 1, 2)


async def test_the_categories_are_not_cut(client, as_admin, make_category, make_item, add_balance):
    """Case 11: eight categories with balance, eight slices."""
    for number in range(8):
        await add_balance(await make_item(name=f"Insumo {number}", category=await make_category(name=f"Categoria {number}")), 1000 * (number + 1))

    assert len((await stock_of(client, as_admin))["value"]["categories"]) == 8


async def test_the_last_complete_count_is_a_complete_closing(client, as_admin, admin_password, db_session, make_item, add_balance):  # noqa: F811
    """Case 12: a partial count, an incomplete closing and a reversed one do not count; an older complete one does."""
    from tests.modules.stock_count.cycle_world import partial_at
    from tests.modules.stock_count.test_reversal_api import reverse

    items = {"Carne": await make_item(name="Carne"), "Sal": await make_item(name="Sal")}
    await add_balance(items["Carne"], 5000)
    assert (await stock_of(client, as_admin))["value"]["last_complete_count"] is None
    first = await close_at(client, as_admin, db_session, items, 1)
    await partial_at(client, as_admin, db_session, items["Carne"], 4)
    assert (await stock_of(client, as_admin))["value"]["last_complete_count"]["execution_id"] == first["id"]
    await close_at(client, as_admin, db_session, items, 8, exclude=("Sal",))  # incomplete
    third = await close_at(client, as_admin, db_session, items, 15)
    assert (await stock_of(client, as_admin))["value"]["last_complete_count"]["execution_id"] == third["id"]
    assert (await reverse(client, admin_password["headers"], third)).status_code == 200

    last = (await stock_of(client, as_admin))["value"]["last_complete_count"]

    assert last["execution_id"] == first["id"] and last["code"] == first["code"] and last["day"]


async def test_each_number_opens_the_same_population_as_its_list(client, as_admin, level_scenario, semi, make_lot, add_movement, make_item):  # noqa: F811
    """Case 14: the counters equal the totals of the destination lists, with the filters of Inventory 43 and 47."""
    await add_movement(await make_item(name="Sem custo"), quantity="500")
    await make_lot(semi, code="OP-2026-911", expires_in=-2, produced_ago=80)
    await make_lot(semi, code="OP-2026-912", expires_in=12)
    await make_lot(semi, code="OP-2026-913", expires_in=30)

    data = await stock_of(client, as_admin)

    assert data["below_minimum"]["out_of_stock"] == await total_of(client, as_admin, ITEMS, stock_level="below_minimum_out_of_stock")
    assert data["below_minimum"]["below_minimum_with_balance"] == await total_of(client, as_admin, ITEMS, stock_level="below_minimum_with_balance")
    assert data["value"]["items_without_cost"] == await total_of(client, as_admin, ITEMS, without_cost="true")
    assert data["expiry"]["expired"] == await total_of(client, as_admin, LOTS, status="expired")
    assert data["expiry"]["within_24h"] == await total_of(client, as_admin, LOTS, status="expiring")
    assert data["expiry"]["in_2_to_3_days"] == await total_of(client, as_admin, LOTS, status="in_2_to_3_days")


async def test_another_company_is_not_seen(client, as_admin, as_admin_b, level_scenario, semi, make_lot):  # noqa: F811
    """Case 15."""
    await make_lot(semi, code="OP-2026-921", expires_in=12)

    theirs = await stock_of(client, as_admin_b)

    assert (theirs["value"]["total_value"], theirs["below_minimum"]["total"], theirs["expiry"]["expiring_total"]) == ("0.00", 0, 0)


async def test_a_bounded_number_of_queries(client, as_admin, db_engine, level_scenario, make_category, make_item, add_balance):  # noqa: F811
    """Case 18: position, levels, risks and the closings; nothing per category."""
    for number in range(6):
        await add_balance(await make_item(name=f"Extra {number}", category=await make_category(name=f"Cat {number}")), 1000)
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await stock_of(client, as_admin)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert not [s for s in statements if s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
    assert len(statements) <= 20
