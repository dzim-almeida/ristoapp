"""GET /api/v1/production/orders/{order_id} (Production 03 §10, cases 15 to 24)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio

COSTS = ("real_cost", "real_unit_cost", "theoretical_cost", "theoretical_unit_cost", "theoretical_missing_cost", "loss_cost")


async def _detail(client, headers, order) -> dict:
    response = await client.get(f"{ORDERS_URL}/{order['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _items(data: dict) -> dict[str, dict]:
    return {row["item"]["name"]: row for row in data["items"]}


async def test_a_pending_order(client, as_admin, kitchen, five_orders):
    """Case 15: C, Massa 2 kg; no stock figure (Production 20)."""
    data = await _detail(client, as_admin, five_orders["C"])

    assert [row["item"]["name"] for row in data["items"]] == ["Ovo", "Sal Refinado"]  # recipe position
    ovo = _items(data)["Ovo"]
    assert (ovo["required_quantity"], ovo["read_quantity"], ovo["use_first"], ovo["consumed_lots"]) == ("10.000", None, [], [])
    assert set(ovo) == {"item", "required_quantity", "read_quantity", "use_first", "consumed_lots", "posted_total_value", "posted_unit_cost"}
    assert data["label_uses"] == []
    assert all(row["posted_total_value"] is None and row["posted_unit_cost"] is None for row in data["items"])
    assert all(data[field] is None for field in COSTS)
    assert (data["output_item"]["name"], data["output_item"]["kind"]) == ("Massa Fresca", "semi_prepared")
    assert (data["recipe_yield_quantity"], data["closed_at"], data["closed_by_name"]) == ("1.000", None, None)


async def test_a_completed_order_shows_posted_values_and_costs(client, as_admin, five_orders):
    """Case 18: A, 15 L of 15 L."""
    data = await _detail(client, as_admin, five_orders["A"])

    tomate = _items(data)["Tomate Italiano"]
    assert (tomate["posted_total_value"], tomate["posted_unit_cost"]) == ("360.00", "8.0000")
    assert data["real_missing_cost"] is False
    assert (data["real_cost"], data["real_unit_cost"]) == ("397.57", "26.5047")
    assert (data["theoretical_cost"], data["theoretical_unit_cost"], data["theoretical_missing_cost"]) == (
        "397.55",
        "26.5033",
        False,
    )
    assert (data["closed_by_name"], data["loss_cost"], data["status"]) == ("Admin A", None, "completed")
    assert data["closed_at"]


async def test_a_cook_sees_no_values(client, as_cook, five_orders):
    """Case 19 (decision 26; count decision 122): the fields do not exist."""
    data = await _detail(client, as_cook, five_orders["A"])

    assert set(data) & {*COSTS, "real_missing_cost"} == set()
    assert all(set(row) & {"posted_total_value", "posted_unit_cost"} == set() for row in data["items"])
    assert "balance" not in data["lot"]
    assert data["actual_quantity"] == "15.000"


async def test_an_order_cancelled_with_a_loss(client, as_stockist, five_orders):
    """Case 20: E."""
    data = await _detail(client, as_stockist, five_orders["E"])

    assert (data["cancel_kind"], data["loss_category"], data["justification"]) == (
        "loss",
        "prep_error",
        "Massa queimou no forno",
    )
    assert data["loss_cost"] is not None
    assert data["real_cost"] is None


async def test_an_order_cancelled_without_use(client, as_admin, five_orders):
    """Case 21: D."""
    data = await _detail(client, as_admin, five_orders["D"])

    assert (data["cancel_kind"], data["justification"]) == ("unused", "Ajuste de quantidade no planejamento")
    assert all(data[field] is None for field in COSTS)
    assert all(row["posted_total_value"] is None for row in data["items"])


async def test_current_item_names_and_the_copied_recipe_name(db_session, client, as_admin, kitchen, five_orders):
    """Case 22 (D3)."""
    kitchen["tomate"].name = "Tomate San Marzano"
    kitchen["molho"].name = "Molho da Casa"
    await db_session.flush()

    data = await _detail(client, as_admin, five_orders["A"])

    assert "Tomate San Marzano" in _items(data)
    assert data["recipe"]["name"] == "Molho de Tomate Rústico"


async def test_an_order_of_another_company_is_not_found(client, as_admin_b, five_orders):
    """Case 23."""
    for order_id in (five_orders["A"]["id"], str(uuid.uuid4())):
        response = await client.get(f"{ORDERS_URL}/{order_id}", headers=as_admin_b)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"


async def test_fixed_paths_come_before_the_order_id(client, as_admin):
    """Case 24."""
    now = datetime.now(UTC)
    params = {"day_from": (now - timedelta(days=1)).isoformat(), "day_to": now.isoformat()}

    response = await client.get(f"{ORDERS_URL}/summary", params=params, headers=as_admin)

    assert response.status_code == 200
    assert set(response.json()["data"]) == {"pending_count", "completed_count", "cancelled_count"}
