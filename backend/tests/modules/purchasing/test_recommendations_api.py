"""GET /purchases/recommendations (Purchasing 03 §10, cases 15 to 26)."""

from decimal import Decimal

import pytest
from sqlalchemy import text

from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE

pytestmark = pytest.mark.anyio

URL = f"{BASE}/recommendations"


async def _get(client, headers):
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
def running(make_item, add_movement, count_world):
    """An item with a cycle of 14 days that closed 2 days ago and a balance of `balance` g: it consumed
    `consumed` g in the cycle (1,000 g/day by default), so its coverage is (balance - 2,000) / 1,000 days."""

    async def factory(name: str, *, balance: int = 6000, consumed: int = 14000, **item_fields):
        item = await make_item(name=name, **item_fields)
        await add_movement(item, quantity=str(balance + consumed))
        await count_world.count([item], -16)
        await count_world.line(item, "count_consumption", -consumed)
        await count_world.count([item], -2)
        return item

    return factory


async def test_without_a_validated_count_there_is_no_base(client, as_admin, make_item, add_movement):
    """Case 15."""
    await add_movement(await make_item(name="Farinha"), quantity="6000")

    data = await _get(client, as_admin)

    assert (data["consumption_base"], data["items"], data["total"]) == ("none", [], 0)
    assert (data["window_min_days"], data["target_days"]) == (14, 7)


async def test_items_with_a_good_coverage_leave_the_list_empty_but_ready(client, as_admin, running):
    """Case 16: 100 g/day, 19.8 kg of balance."""
    await running("Farinha", balance=20000, consumed=1400, min_stock=Decimal(1000))

    data = await _get(client, as_admin)

    assert (data["consumption_base"], data["items"], data["total"]) == ("ready", [], 0)


async def test_the_list_is_ordered_by_the_lowest_coverage(client, as_admin, running):
    """Case 17: coverages 4, 0 and 2."""
    await running("Alta", balance=6000)
    await running("Zero", balance=1000)
    await running("Média", balance=4000)

    data = await _get(client, as_admin)

    assert [(each["item"]["name"], each["coverage_days"]) for each in data["items"]] == [
        ("Zero", "0.0"), ("Média", "2.0"), ("Alta", "4.0"),
    ]  # fmt: skip
    first = data["items"][0]
    assert first["reasons"] == ["coverage", "below_min"] and first["window"]["cycles"] == 1
    assert first["window"]["days"] == "14.0000" and first["window"]["last_count_code"].startswith("CT-")


async def test_semi_prepared_and_inactive_items_stay_out(client, as_admin, running, make_item, add_movement, count_world):
    """Case 18."""
    await running("Molho", kind="semi_prepared")
    await running("Antigo", is_active=False)

    data = await _get(client, as_admin)

    assert (data["consumption_base"], data["items"]) == ("none", [])


async def test_an_item_counted_once_has_no_base(client, as_admin, make_item, add_movement, count_world):
    """Case 19."""
    item = await make_item(name="Farinha")
    await add_movement(item, quantity="6000")
    await count_world.count([item], -2)

    assert (await _get(client, as_admin))["consumption_base"] == "none"


async def test_the_list_stops_at_fifty_and_says_how_many_entered(client, as_admin, make_item, add_movement, count_world):
    """Case 20."""
    items = [await make_item(name=f"Insumo {index:02d}") for index in range(60)]
    for item in items:
        await add_movement(item, quantity="20000")
    await count_world.count(items, -16)
    for item in items:
        await count_world.line(item, "count_consumption", -14000)
    await count_world.count(items, -2)

    data = await _get(client, as_admin)

    assert (data["total"], len(data["items"])) == (60, 50)


async def test_the_supplier_is_suggested_by_the_last_purchase_or_by_the_lowest_price(
    client, as_admin, running, make_supplier, link_supplier, add_movement
):
    """Case 21."""
    bought, priced = await running("Comprado"), await running("Cotado")
    alfa, beta = await make_supplier(name="Alfa"), await make_supplier(name="Beta")
    for item in (bought, priced):
        await link_supplier(alfa, item, Decimal("0.0400"))
        await link_supplier(beta, item, Decimal("0.0300"))
    await add_movement(bought, movement_type="purchase", quantity="1000", unit_cost=Decimal("0.04"), total_value=Decimal("40.00"), supplier_id=alfa.id)

    items = {each["item"]["name"]: each for each in (await _get(client, as_admin))["items"]}

    assert (items["Comprado"]["suggested_supplier"]["name"], items["Comprado"]["suggested_supplier_source"]) == ("Alfa", "last_purchase")
    assert (items["Cotado"]["suggested_supplier"]["name"], items["Cotado"]["suggested_supplier_source"]) == ("Beta", "lowest_price")


async def test_the_number_of_queries_is_fixed(client, as_admin, running, make_item, add_movement, count_world, count_queries):
    """Case 22: 3 and 60 items with a base."""
    async def count() -> int:
        with count_queries() as statements:
            assert (await client.get(URL, headers=as_admin)).status_code == 200
        return len(statements)

    for index in range(3):
        await running(f"Primeiro {index}")
    few = await count()
    more = [await make_item(name=f"Depois {index:02d}") for index in range(57)]
    for item in more:
        await add_movement(item, quantity="20000")
    await count_world.count(more, -16)
    for item in more:
        await count_world.line(item, "count_consumption", -14000)
    await count_world.count(more, -2)

    assert few == await count()


async def test_another_company_stays_out(client, as_admin, make_item, make_category, add_movement, count_world, company_b, admin_b):
    """Case 23."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await add_movement(other, quantity="20000")
    await count_world.count([other], -16, company=company_b, user=admin_b)
    await count_world.line(other, "count_consumption", -14000)
    await count_world.count([other], -2, company=company_b, user=admin_b)

    data = await _get(client, as_admin)

    assert (data["consumption_base"], data["items"]) == ("none", [])


async def test_the_cook_has_no_access(client, as_cook):
    """Case 24."""
    response = await client.get(URL, headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_database_time_zone_changes_nothing(client, as_admin, db_session, running):
    """Case 25: the same answer in UTC and with the session in America/Sao_Paulo."""
    await running("Farinha", balance=6000)

    def essence(data):
        [item] = data["items"]
        return item["coverage_days"], item["projected_balance"], item["window"]["days"], item["window"]["start"][:16] == item["window"]["start"][:16]

    in_utc = essence(await _get(client, as_admin))
    await db_session.execute(text("SET LOCAL TIME ZONE 'America/Sao_Paulo'"))

    assert essence(await _get(client, as_admin)) == in_utc


async def test_the_window_follows_the_stock_count_rules(client, as_admin, make_item, add_movement, count_world):
    """Case 26: a reversed count in the middle is not a cut; the window runs from the first to the last."""
    item = await make_item(name="Farinha")
    await add_movement(item, quantity="40000")
    await count_world.count([item], -30)
    await count_world.line(item, "count_consumption", -20000)
    await count_world.count([item], -16, reverse=True)
    await count_world.line(item, "count_consumption", -14000)
    await count_world.count([item], -2)

    [each] = (await _get(client, as_admin))["items"]

    assert (each["window"]["cycles"], each["window"]["days"]) == (1, "28.0000")
    assert each["daily_consumption"] == "1.214"  # 34 kg of baixa over the 28 days: the reversed count in the middle cuts nothing
