"""GET /api/v1/inventory/items/{item_id} and /items/similar (Inventory 02 §4.3 and §4.4)."""

import uuid
from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"
SIMILAR = f"{URL}/similar"


async def _with_initial_balance(make_item, add_movement, **overrides):
    """20 kg at R$ 0.045/g (R$ 900.00)."""
    item = await make_item(**overrides)
    await add_movement(
        item,
        quantity="20000",
        total_value=Decimal("900.00"),
        unit_cost=Decimal("0.045"),
        average_cost_after=Decimal("0.045"),
    )
    return item


@pytest.mark.parametrize(("role", "sees_costs"), [("admin", True), ("stockist", True), ("cook", False)])
async def test_detail_hides_costs_only_from_the_cook(client, headers_of, make_item, add_movement, role, sees_costs):
    """Inventory 02 · case 49; Inventory 09 · case 04."""
    item = await _with_initial_balance(make_item, add_movement)

    response = await client.get(f"{URL}/{item.id}", headers=headers_of[role])

    assert response.status_code == 200
    data = response.json()["data"]
    if not sees_costs:  # Inventory 33
        assert set(data) & {"stock", "average_cost", "last_purchase_cost", "stock_value", "stock_level"} == set()
        return
    assert (data["stock"], data["is_newly_created"]) == ("20.000", True)
    assert (data["average_cost"], data["last_purchase_cost"], data["stock_value"]) == ("45.0000", "45.0000", "900.00")


async def test_detail_of_another_company_or_unknown_returns_404(client, as_admin, make_item, make_category, company_b):
    """Inventory 02 · case 50."""
    category_b = await make_category(company_b, name="Secos")
    item_b = await make_item(company_b, category_b)

    for item_id in (item_b.id, uuid.uuid4()):
        response = await client.get(f"{URL}/{item_id}", headers=as_admin)
        assert response.status_code == 404
        assert error(response)["code"] == "ITEM_NOT_FOUND"


async def test_the_value_follows_the_average_cost_and_the_last_purchase_is_information(
    client, as_admin, make_item, add_movement
):
    """Inventory 09 · case 02: initial 20 kg at 0.045/g, purchase 4 kg at 0.050/g."""
    item = await _with_initial_balance(make_item, add_movement)
    await add_movement(
        item,
        movement_type="purchase",
        quantity="4000",
        total_value=Decimal("200.00"),
        unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.04583333"),
    )

    response = await client.get(f"{URL}/{item.id}", headers=as_admin)

    data = response.json()["data"]
    assert (data["average_cost"], data["last_purchase_cost"], data["stock_value"]) == (
        "45.8333",
        "50.0000",
        "1100.00",
    )
    assert "valuation_method" not in data and "current_cost" not in data


async def test_last_purchase_ignores_a_reversed_purchase(client, as_admin, make_item, add_movement):
    """Inventory 02 · case 52."""
    item = await _with_initial_balance(make_item, add_movement)
    purchase = await add_movement(
        item, movement_type="purchase", quantity="4000", total_value=Decimal("200.00"), unit_cost=Decimal("0.05")
    )
    await add_movement(
        item,
        movement_type="reversal",
        reversal_of_id=purchase.id,
        quantity="-4000",
        total_value=Decimal("-200.00"),
        unit_cost=Decimal("0.05"),
    )

    response = await client.get(f"{URL}/{item.id}", headers=as_admin)

    assert response.json()["data"]["last_purchase_cost"] == "45.0000"


async def test_inactive_item_is_read_normally(client, as_admin, make_item):
    """Inventory 02 · case 53."""
    item = await make_item(is_active=False)

    response = await client.get(f"{URL}/{item.id}", headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False


async def test_packages_are_ordered_by_name_with_fixed_places(client, as_admin, make_item, make_package):
    """Inventory 02 · case 54."""
    item = await make_item()
    await make_package(item, name="Lata", factor="1234.5678")
    await make_package(item, name="Caixa", factor="14400")

    response = await client.get(f"{URL}/{item.id}", headers=as_admin)

    packages = response.json()["data"]["packages"]
    assert [(p["name"], p["factor"], p["factor_display"]) for p in packages] == [
        ("Caixa", "14400.0000", "14.400"),
        ("Lata", "1234.5678", "1.235"),
    ]


# --- /items/similar --------------------------------------------------------------------------


async def test_similar_includes_inactive_items(client, as_admin, make_item):
    """Inventory 02 · case 55 (revision 2: "Muzzarela" in place of "Mussarela Búfala")."""
    await make_item(name="Mussarela")
    await make_item(name="Muzzarela", is_active=False)

    response = await client.get(SIMILAR, params={"name": "Muçarela"}, headers=as_admin)

    data = response.json()["data"]
    assert {(item["name"], item["is_active"], item["is_exact"]) for item in data} == {
        ("Mussarela", True, False),
        ("Muzzarela", False, False),
    }
    assert all(set(item) == {"id", "name", "is_active", "is_exact"} for item in data)


async def test_similar_puts_the_exact_name_first(client, as_admin, make_item):
    """Inventory 02 · case 56."""
    await make_item(name="Mussarela Búfala")
    await make_item(name="Mussarela")

    response = await client.get(SIMILAR, params={"name": "mussarela"}, headers=as_admin)

    first = response.json()["data"][0]
    assert (first["name"], first["is_exact"]) == ("Mussarela", True)


@pytest.mark.parametrize(
    ("query", "registered", "warns"),
    [
        ("Mussarela", "Muçarela", True),
        ("Muzzarela", "Mussarela", True),
        ("Mussarela", "Queijo Mussarela", True),
        ("Milho", "Milho em conserva", True),
        ("Azeite", "Azeitona", True),
        ("Cebola", "Cebolinha", True),
        ("Carne moída", "Carne seca", False),
        ("File mignon", "Filé de frango", False),
        ("Tomate", "Batata", False),
    ],
)
async def test_similar_follows_the_calibrated_pairs(client, as_admin, make_item, query, registered, warns):
    """Inventory 02 · case 57 (§6.7.4)."""
    await make_item(name=registered)

    response = await client.get(SIMILAR, params={"name": query}, headers=as_admin)

    assert bool(response.json()["data"]) is warns


async def test_similar_excludes_the_item_itself(client, as_admin, make_item):
    """Inventory 02 · case 58."""
    item = await make_item(name="Mussarela")

    response = await client.get(
        SIMILAR, params={"name": "Mussarela", "exclude_item_id": str(item.id)}, headers=as_admin
    )

    assert response.json()["data"] == []


async def test_similar_returns_at_most_five(client, as_admin, make_item):
    """Inventory 02 · case 59."""
    for suffix in ["A", "B", "C", "D", "E", "F", "G"]:
        await make_item(name=f"Mussarela {suffix}")

    response = await client.get(SIMILAR, params={"name": "Mussarela"}, headers=as_admin)

    assert len(response.json()["data"]) == 5


async def test_similar_ignores_short_names(client, as_admin, make_item):
    """Inventory 02 · case 60."""
    await make_item(name="Abacate")

    response = await client.get(SIMILAR, params={"name": "ab"}, headers=as_admin)

    assert response.json()["data"] == []


async def test_similar_ignores_other_companies(client, as_admin, make_item, make_category, company_b):
    """Inventory 02 · case 61."""
    category_b = await make_category(company_b, name="Secos")
    await make_item(company_b, category_b, name="Mussarela")

    response = await client.get(SIMILAR, params={"name": "Mussarela"}, headers=as_admin)

    assert response.json()["data"] == []


@pytest.mark.parametrize("params", [{}, {"name": "x" * 121}, {"name": "Milho", "company_id": str(uuid.uuid4())}])
async def test_similar_validates_the_query(client, as_admin, params):
    """Inventory 02 · case 62."""
    response = await client.get(SIMILAR, params=params, headers=as_admin)

    assert response.status_code == 422


async def test_cook_reads_the_kind_and_the_correction_factor(client, as_cook, make_item):
    """Inventory 11 · case 08: not values in R$, so visible to every role."""
    item = await make_item(correction_factor=Decimal("1.15"))

    response = await client.get(f"{URL}/{item.id}", headers=as_cook)

    data = response.json()["data"]
    assert (data["kind"], data["correction_factor"]) == ("raw", "1.15")
    assert "average_cost" not in data
