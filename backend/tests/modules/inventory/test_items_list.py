"""GET /api/v1/inventory/items (Inventory 03 §4.1)."""

import uuid
from decimal import Decimal

import pytest

from src.modules.inventory.valuation import stock_level
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"
ACTIVE_BY_NAME = ["Açúcar", "Batata", "Cebola", "Damasco", "Ervilha", "Farinha"]


def _names(response) -> list[str]:
    return [item["name"] for item in response.json()["data"]]


async def test_list_without_token_returns_401(client):
    """Inventory 03 · case 01."""
    assert (await client.get(URL)).status_code == 401


@pytest.mark.parametrize(("role", "sees_costs"), [("admin", True), ("stockist", True), ("cook", False)])
async def test_list_hides_costs_only_from_the_cook(client, headers_of, level_scenario, role, sees_costs):
    """Inventory 03 · case 02."""
    response = await client.get(URL, params={"search": "batata"}, headers=headers_of[role])

    assert response.status_code == 200
    [item] = response.json()["data"]
    if sees_costs:
        assert (item["average_cost"], item["stock_value"]) == ("10.0000", "15.00")
    else:  # Inventory 33: no stock figure at all
        assert set(item) == {"id", "name", "unit", "kind", "category", "is_active", "is_resale", "correction_factor"}


async def test_default_list_has_the_active_items_of_the_company_by_name(
    client, as_admin, level_scenario, make_item, make_category, company_b
):
    """Inventory 03 · case 03."""
    category_b = await make_category(company_b, name="Secos")
    await make_item(company_b, category_b, name="Abacaxi")

    response = await client.get(URL, headers=as_admin)

    assert _names(response) == ACTIVE_BY_NAME


async def test_list_item_fields(client, as_admin, level_scenario, category_a):
    """Inventory 03 · case 04."""
    response = await client.get(URL, params={"search": "batata"}, headers=as_admin)

    [item] = response.json()["data"]
    assert item == {
        "id": str(level_scenario["Batata"].id),
        "name": "Batata",
        "sku": None,
        "category": {"id": str(category_a.id), "name": "Secos", "is_active": True},
        "unit": "kg",
        "stock": "1.500",
        "min_stock": "5.000",
        "stock_level": "critical",
        "average_cost": "10.0000",
        "stock_value": "15.00",
        "is_active": True,
        "kind": "raw",  # Inventory 11
        "correction_factor": "1.00",
        "is_resale": False,  # Inventory 24
        "last_counted_at": None,  # Inventory 28
    }


@pytest.mark.parametrize(("status", "expected"), [("inactive", ["Gengibre"]), ("all", [*ACTIVE_BY_NAME, "Gengibre"])])
async def test_status_filter(client, as_admin, level_scenario, status, expected):
    """Inventory 03 · case 05."""
    response = await client.get(URL, params={"status": status}, headers=as_admin)

    assert _names(response) == expected


async def test_stock_level_filter(client, as_admin, level_scenario):
    """Inventory 03 · case 06."""
    response = await client.get(URL, params={"stock_level": "critical"}, headers=as_admin)

    assert _names(response) == ["Batata", "Cebola"]


async def test_below_minimum_sorted_by_severity(client, as_admin, level_scenario):
    """Inventory 03 · case 07."""
    response = await client.get(
        URL, params={"stock_level": "below_minimum", "sort": "stock_level"}, headers=as_admin
    )

    assert _names(response) == ["Açúcar", "Batata", "Cebola", "Damasco"]


async def test_sort_by_severity_without_filter(client, as_admin, level_scenario):
    """Inventory 03 · case 08."""
    response = await client.get(URL, params={"sort": "stock_level"}, headers=as_admin)

    assert _names(response) == ["Açúcar", "Batata", "Cebola", "Damasco", "Ervilha", "Farinha"]


async def test_same_level_sorted_by_balance_ratio(client, as_admin, make_item, add_balance):
    """Inventory 03 · case 09: ratios 0.9 and 0.6, both low."""
    high = await make_item(name="A alto")
    await add_balance(high, 4500)
    low = await make_item(name="B baixo")
    await add_balance(low, 3000)

    response = await client.get(URL, params={"sort": "stock_level"}, headers=as_admin)

    assert _names(response) == ["B baixo", "A alto"]


async def test_zero_minimum_goes_last_in_its_level(client, as_admin, make_item, add_balance):
    """Inventory 03 · case 10."""
    zero_min = await make_item(name="A sem mínimo", min_stock=Decimal(0), max_stock=Decimal(100))
    await add_balance(zero_min, 10)
    ratio_two = await make_item(name="B razão dois")
    await add_balance(ratio_two, 10000)

    response = await client.get(URL, params={"sort": "stock_level"}, headers=as_admin)

    assert _names(response) == ["B razão dois", "A sem mínimo"]


async def test_search_by_name_ignores_accents(client, as_admin, level_scenario):
    """Inventory 03 · case 11."""
    response = await client.get(URL, params={"search": "acucar"}, headers=as_admin)

    assert _names(response) == ["Açúcar"]


async def test_search_by_sku_ignores_case(client, as_admin, make_item):
    """Inventory 03 · case 12."""
    await make_item(name="Tomate Cereja", sku="PROD-0112")
    await make_item(name="Outro", sku="XYZ-1")

    response = await client.get(URL, params={"search": "prod-01"}, headers=as_admin)

    assert _names(response) == ["Tomate Cereja"]


@pytest.mark.parametrize(("term", "expected"), [("%", ["Leite 100%"]), ("_", ["Sal"])])
async def test_search_treats_wildcards_as_literals(client, as_admin, make_item, term, expected):
    """Inventory 03 · case 13."""
    await make_item(name="Leite 100%")
    await make_item(name="Sal", sku="SAL_01")
    await make_item(name="Arroz")

    response = await client.get(URL, params={"search": term}, headers=as_admin)

    assert _names(response) == expected


async def test_blank_search_is_the_same_as_no_search(client, as_admin, level_scenario):
    """Inventory 03 · case 14."""
    blank = await client.get(URL, params={"search": "   "}, headers=as_admin)
    none = await client.get(URL, headers=as_admin)

    assert blank.json() == none.json()


async def test_category_filter(client, as_admin, level_scenario, make_item, make_category):
    """Inventory 03 · case 15."""
    meats = await make_category(name="Carnes")
    await make_item(category=meats, name="Picanha")

    response = await client.get(URL, params={"category_id": str(meats.id)}, headers=as_admin)

    assert _names(response) == ["Picanha"]


async def test_category_filter_of_another_company_or_unknown_is_empty(
    client, as_admin, level_scenario, make_category, company_b
):
    """Inventory 03 · case 16."""
    category_b = await make_category(company_b, name="Secos")

    for category_id in (category_b.id, uuid.uuid4()):
        response = await client.get(URL, params={"category_id": str(category_id)}, headers=as_admin)
        assert response.status_code == 200
        assert response.json()["data"] == []


async def test_combined_filters_intersect(client, as_admin, level_scenario, make_item, make_category, add_balance):
    """Inventory 03 · case 17."""
    meats = await make_category(name="Carnes")
    await add_balance(await make_item(category=meats, name="Bacon"), 1000)  # critical, matches "ba"
    await add_balance(await make_item(category=meats, name="Bife"), 20000)  # ideal

    response = await client.get(
        URL,
        params={"search": "ba", "category_id": str(meats.id), "stock_level": "critical", "status": "all"},
        headers=as_admin,
    )

    assert _names(response) == ["Bacon"]


async def test_pagination_with_severity_order(client, as_admin, level_scenario):
    """Inventory 03 · case 18."""
    params = {"page_size": 2, "sort": "stock_level", "stock_level": "below_minimum"}

    first = await client.get(URL, params=params, headers=as_admin)
    second = await client.get(URL, params=params | {"page": 2}, headers=as_admin)

    assert _names(first) == ["Açúcar", "Batata"]
    assert _names(second) == ["Cebola", "Damasco"]
    assert first.json()["meta"]["total_items"] == 4


async def test_page_beyond_the_end_is_empty(client, as_admin, level_scenario):
    """Inventory 03 · case 19."""
    response = await client.get(URL, params={"page": 10}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == []


@pytest.mark.parametrize(
    "params",
    [
        {"status": "deleted"},
        {"stock_level": "zero"},
        {"sort": "-name"},
        {"search": "x" * 121},
        {"company_id": str(uuid.uuid4())},
    ],
)
async def test_list_refuses_invalid_params(client, as_admin, params):
    """Inventory 03 · case 20."""
    response = await client.get(URL, params=params, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_list_values_every_item_by_the_average_cost(client, as_admin, make_item, add_movement):
    """Inventory 09 · case 03 (Inventory 03 · case 21 before ADR-001)."""
    cheese = await make_item(name="Queijo")
    await add_movement(
        cheese,
        quantity="20000",
        total_value=Decimal("900.00"),
        unit_cost=Decimal("0.045"),
        average_cost_after=Decimal("0.045"),
    )
    purchase = await add_movement(
        cheese,
        movement_type="purchase",
        quantity="4000",
        total_value=Decimal("200.00"),
        unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.04583333"),
    )
    await add_movement(
        cheese,
        movement_type="reversal",
        reversal_of_id=purchase.id,
        quantity="-4000",
        total_value=Decimal("-200.00"),
        unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.045"),
    )
    milk = await make_item(name="Leite")
    await add_movement(
        milk,
        quantity="10000",
        total_value=Decimal("100.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.01"),
    )

    response = await client.get(URL, headers=as_admin)

    rows = {row["name"]: row for row in response.json()["data"]}
    assert (rows["Queijo"]["average_cost"], rows["Queijo"]["stock_value"]) == ("45.0000", "900.00")
    assert (rows["Leite"]["average_cost"], rows["Leite"]["stock_value"]) == ("10.0000", "100.00")
    assert all("valuation_method" not in row for row in rows.values())


BALANCES = [0, 1500, 2500, 2501, 4999, 5000, 30000, 30001]


@pytest.mark.parametrize(("minimum", "maximum"), [(5000, 30000), (0, 30000)])
async def test_sql_level_matches_the_python_function(client, as_admin, make_item, add_balance, minimum, maximum):
    """Inventory 03 · case 22."""
    for index, grams in enumerate(BALANCES):
        item = await make_item(name=f"Item {index:02d}", min_stock=Decimal(minimum), max_stock=Decimal(maximum))
        await add_balance(item, grams)

    for level in ("out_of_stock", "critical", "low", "ideal", "excess"):
        response = await client.get(URL, params={"stock_level": level, "page_size": 100}, headers=as_admin)
        expected = [
            f"Item {index:02d}"
            for index, grams in enumerate(BALANCES)
            if stock_level(Decimal(grams), Decimal(minimum), Decimal(maximum)) == level
        ]
        assert _names(response) == expected, level
        assert {item["stock_level"] for item in response.json()["data"]} <= {level}


# --- item kind (Inventory 11) -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("params", "expected"),
    [({"kind": "raw"}, ["Tomate"]), ({"kind": "semi_prepared"}, ["Molho"]), ({}, ["Molho", "Tomate"])],
)
async def test_kind_filter(client, as_admin, make_item, params, expected):
    """Inventory 11 · case 09."""
    await make_item(name="Tomate")
    await make_item(name="Molho", kind="semi_prepared")

    response = await client.get(URL, params=params, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == expected


async def test_kind_filter_refuses_an_unknown_kind(client, as_admin):
    """Inventory 11 · case 10."""
    response = await client.get(URL, params={"kind": "other"}, headers=as_admin)

    assert response.status_code == 422


# --- filters of the dashboard (Inventory 37) --------------------------------------------------


async def _ids(client, headers, **params) -> set[str]:
    response = await client.get(URL, params=params | {"page_size": 100}, headers=headers)
    assert response.status_code == 200, response.text
    return {item["id"] for item in response.json()["data"]}


async def test_below_minimum_with_balance_has_critical_and_low_only(client, as_admin, level_scenario):
    """Inventory 37 · case 22."""
    response = await client.get(URL, params={"stock_level": "below_minimum_with_balance"}, headers=as_admin)

    assert _names(response) == ["Batata", "Cebola", "Damasco"]
    assert {item["stock_level"] for item in response.json()["data"]} == {"critical", "low"}


async def test_below_minimum_is_the_union_of_its_two_parts(client, as_admin, level_scenario, make_item):
    """Inventory 37 · case 23 (Revision 2: below_minimum_out_of_stock)."""
    await make_item(name="Hortelã", min_stock=Decimal(0))  # zeroed without a minimum: in none

    zeroed = await _ids(client, as_admin, stock_level="below_minimum_out_of_stock")
    with_balance = await _ids(client, as_admin, stock_level="below_minimum_with_balance")
    below = await _ids(client, as_admin, stock_level="below_minimum")

    assert zeroed | with_balance == below
    assert not zeroed & with_balance
    assert zeroed == {str(level_scenario["Açúcar"].id)}


async def test_below_minimum_out_of_stock_leaves_out_the_item_without_a_minimum(client, as_admin, make_item):
    """Inventory 37 · case 24b (Revision 2)."""
    await make_item(name="Açúcar")
    await make_item(name="Hortelã", min_stock=Decimal(0))

    zeroed = await client.get(URL, params={"stock_level": "below_minimum_out_of_stock"}, headers=as_admin)
    out_of_stock = await client.get(URL, params={"stock_level": "out_of_stock"}, headers=as_admin)

    assert _names(zeroed) == ["Açúcar"]
    assert _names(out_of_stock) == ["Açúcar", "Hortelã"]


@pytest.fixture
async def costs_scenario(make_item, add_balance, add_movement):
    """With cost, without cost, without cost at zero, and an inactive one without cost."""
    await add_balance(await make_item(name="Arroz"), 1000)
    await add_movement(await make_item(name="Feijão"), quantity="500")
    emptied = await make_item(name="Milho")
    await add_movement(emptied, quantity="500")
    await add_movement(emptied, movement_type="waste", quantity="-500")
    await add_movement(await make_item(name="Soja", is_active=False), quantity="300")


async def test_without_cost_lists_items_with_balance_and_no_cost(client, as_admin, costs_scenario):
    """Inventory 37 · case 24."""
    response = await client.get(URL, params={"without_cost": "true"}, headers=as_admin)

    assert _names(response) == ["Feijão"]


@pytest.mark.parametrize(("status", "expected"), [("all", ["Feijão", "Soja"]), ("active", ["Feijão"])])
async def test_without_cost_follows_the_status(client, as_admin, costs_scenario, status, expected):
    """Inventory 37 · case 25."""
    response = await client.get(URL, params={"without_cost": "true", "status": status}, headers=as_admin)

    assert _names(response) == expected


@pytest.mark.parametrize(("role", "status"), [("cook", 403), ("stockist", 200), ("admin", 200)])
async def test_without_cost_is_refused_to_the_cook(client, headers_of, costs_scenario, role, status):
    """Inventory 37 · case 26."""
    response = await client.get(URL, params={"without_cost": "true"}, headers=headers_of[role])

    assert response.status_code == status
    if status == 403:
        assert error(response)["code"] == "COST_FILTER_NOT_ALLOWED"


async def test_without_cost_false_does_not_filter(client, as_admin, costs_scenario):
    """Inventory 37 · case 27."""
    response = await client.get(URL, params={"without_cost": "false"}, headers=as_admin)

    assert _names(response) == ["Arroz", "Feijão", "Milho"]


async def test_the_cook_filters_by_the_new_levels(client, as_cook, level_scenario):
    """Inventory 37 D6: the level filters reveal no value."""
    for level in ("below_minimum_with_balance", "below_minimum_out_of_stock"):
        response = await client.get(URL, params={"stock_level": level}, headers=as_cook)
        assert response.status_code == 200
