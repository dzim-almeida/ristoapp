"""GET /api/v1/inventory/items/summary (Inventory 03 §4.2)."""

import json
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items/summary"

# Scenario value at R$ 0.01/g: 15 + 25 + 40 + 100 + 400 + 10 (inactive Gengibre)
SCENARIO_VALUE = "590.00"


async def test_summary_of_an_empty_company(client, as_admin):
    """Inventory 03 · case 23."""
    response = await client.get(URL, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {
        "total_stock_value": "0.00",
        "active_items": 0,
        "below_minimum": 0,
        "active_categories": 0,
        "pending_limits": 0,
    }


async def test_summary_of_the_scenario(client, as_admin, level_scenario, make_category):
    """Inventory 03 · case 24 (category_a "Secos" plus one active and one inactive)."""
    await make_category(name="Carnes")
    await make_category(name="Antiga", is_active=False)

    response = await client.get(URL, headers=as_admin)

    assert response.json()["data"] == {
        "total_stock_value": SCENARIO_VALUE,
        "active_items": 6,
        "below_minimum": 4,
        "active_categories": 2,
        "pending_limits": 0,
    }


async def test_inactive_item_counts_in_value_but_not_in_counts(client, as_admin, make_item, add_balance):
    """Inventory 03 · case 25."""
    inactive = await make_item(name="Gengibre", is_active=False)
    await add_balance(inactive, 1000)

    data = (await client.get(URL, headers=as_admin)).json()["data"]

    assert (data["total_stock_value"], data["active_items"], data["below_minimum"]) == ("10.00", 0, 0)


async def test_cook_gets_counts_without_value(client, as_admin, as_cook, level_scenario):
    """Inventory 03 · case 26."""
    admin = (await client.get(URL, headers=as_admin)).json()["data"]
    cook = (await client.get(URL, headers=as_cook)).json()["data"]

    assert cook["total_stock_value"] is None
    assert {k: v for k, v in cook.items() if k != "total_stock_value"} == {
        k: v for k, v in admin.items() if k != "total_stock_value"
    }


async def test_other_company_data_does_not_count(
    client, as_admin, level_scenario, make_item, make_category, company_b, add_balance
):
    """Inventory 03 · case 27."""
    category_b = await make_category(company_b, name="Doces")
    await add_balance(await make_item(company_b, category_b, name="Chocolate"), 1000)

    data = (await client.get(URL, headers=as_admin)).json()["data"]

    assert (data["total_stock_value"], data["active_items"], data["active_categories"]) == (SCENARIO_VALUE, 6, 1)


async def test_summary_refuses_list_filters(client, as_admin, level_scenario):
    """Inventory 03 · case 28, revised by Inventory 11 · case 13: only kind is accepted."""
    response = await client.get(URL, params={"status": "all"}, headers=as_admin)

    assert response.status_code == 422


async def test_total_value_uses_the_average_cost(client, as_admin, make_item, add_movement):
    """Inventory 09 · case 08: 20 kg at R$ 0.045/g, then 4 kg at R$ 0.050/g."""
    item = await make_item(name="Queijo")
    await add_movement(
        item,
        quantity="20000",
        total_value=Decimal("900.00"),
        unit_cost=Decimal("0.045"),
        average_cost_after=Decimal("0.045"),
    )
    await add_movement(
        item,
        movement_type="purchase",
        quantity="4000",
        total_value=Decimal("200.00"),
        unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.04583333"),
    )

    data = (await client.get(URL, headers=as_admin)).json()["data"]

    assert data["total_stock_value"] == "1100.00"  # the last purchase would give 1200.00


# --- item kind (Inventory 11) -----------------------------------------------------------------


async def _kind_scenario(make_item, add_balance) -> None:
    """A raw item below the minimum (1,000 g) and a semi-prepared one in the ideal range."""
    await add_balance(await make_item(name="Tomate"), 1000)
    await add_balance(await make_item(name="Molho", kind="semi_prepared"), 10000)


async def test_summary_of_one_kind(client, as_admin, make_item, add_balance):
    """Inventory 11 · case 11."""
    await _kind_scenario(make_item, add_balance)

    response = await client.get(URL, params={"kind": "semi_prepared"}, headers=as_admin)

    assert response.json()["data"] == {
        "total_stock_value": "100.00",
        "active_items": 1,
        "below_minimum": 0,
        "active_categories": 1,
        "pending_limits": 0,
    }


async def test_summary_without_kind_counts_every_item(client, as_admin, make_item, add_balance):
    """Inventory 11 · case 12."""
    await _kind_scenario(make_item, add_balance)

    response = await client.get(URL, headers=as_admin)

    assert response.json()["data"] == {
        "total_stock_value": "110.00",
        "active_items": 2,
        "below_minimum": 1,
        "active_categories": 1,
        "pending_limits": 0,
    }

async def test_imported_limits_remain_pending_until_both_are_saved(committed_company):
    headers = committed_company["admin"]
    items_url = URL.rsplit("/", 1)[0]
    upload = {"file": ("insumos.csv", b"Nome;Categoria;Unidade;Saldo inicial;Estoque maximo\nSal;Secos;kg;0;12\n")}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(f"{items_url}/import/preview", headers=headers, files=upload)
        assert response.status_code == 200
        preview = response.json()["data"]
        assert [row["status"] for row in preview["rows"]] == ["valid"]
        confirmed = await client.post(
            f"{items_url}/import/confirm", headers=headers, files=upload,
            data={"mapping": json.dumps(preview["mapping"]), "file_hash": preview["file_hash"], "lines": "[2]"},
        )
        assert confirmed.status_code == 200
        assert confirmed.json()["data"] == {"created": 1}

        summary = (await client.get(URL, headers=headers)).json()["data"]
        assert summary["pending_limits"] == 1
        assert summary["below_minimum"] == 0

        response = await client.get(items_url, params={"stock_level": "pending_limits"}, headers=headers)
        assert response.status_code == 200
        [row] = response.json()["data"]
        assert row["stock_level"] == "pending_limits"
        assert row["min_stock"] is None
        item_url = f"{items_url}/{row['id']}"
        detail = (await client.get(item_url, headers=headers)).json()["data"]
        assert detail["max_stock"] == "12.000"

        saved = await client.patch(item_url, headers=headers, json={"min_stock": "1", "max_stock": "12"})
        assert saved.status_code == 200
        assert saved.json()["data"]["stock_level"] == "out_of_stock"
        summary = (await client.get(URL, headers=headers)).json()["data"]
        assert summary["pending_limits"] == 0
        assert summary["below_minimum"] == 1


async def test_import_with_stock_and_no_cost_posts_zero_cost_balance(committed_company):
    headers = committed_company["admin"]
    items_url = URL.rsplit("/", 1)[0]
    upload = {"file": ("insumos.csv", b"Nome;Categoria;Unidade;Saldo inicial\nSal;Secos;kg;2\n")}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(f"{items_url}/import/preview", headers=headers, files=upload)
        assert response.status_code == 200, response.text
        preview = response.json()["data"]
        assert preview["rows"][0]["status"] == "valid"
        confirmed = await client.post(
            f"{items_url}/import/confirm", headers=headers, files=upload,
            data={"mapping": json.dumps(preview["mapping"]), "file_hash": preview["file_hash"], "lines": "[2]"},
        )
        assert confirmed.status_code == 200, confirmed.text
        [item] = (await client.get(items_url, headers=headers)).json()["data"]
        detail = (await client.get(f"{items_url}/{item['id']}", headers=headers)).json()["data"]
        assert (detail["stock"], detail["average_cost"], detail["stock_value"]) == ("2.000", "0.0000", "0.00")
