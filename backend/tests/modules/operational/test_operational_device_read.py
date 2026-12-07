"""Operational 03: what the device reads, and the cooks in its LIFO order."""

from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import pytest
from sqlalchemy import func, select

from src.modules.operational.database.model import OperatorSelection
from src.modules.production.database.model import ProductionOrder
from tests.modules.operational.conftest import API, ORDERS_URL, device_cookie, error, selection

pytestmark = pytest.mark.anyio


async def _get(client, path: str, headers: dict) -> dict:
    response = await client.get(path, headers=headers)
    assert response.status_code == 200, f"{path}: {response.text}"
    return response.json()


@pytest.fixture
async def device(make_device):
    return await make_device()


@pytest.fixture
def as_device(device) -> dict[str, str]:
    return device_cookie(device[1])


# --- reads (cases 1 to 5) -------------------------------------------------------------------------------


async def test_orders_read_by_the_device_match_a_cook(client, kitchen, open_order, as_cook, as_device):
    """Operational 03 · case 1."""
    order = await open_order(kitchen["molho"], "15")
    now = datetime.now(UTC)
    period = urlencode({"day_from": (now - timedelta(days=1)).isoformat(), "day_to": (now + timedelta(days=1)).isoformat()})

    for path in ("/production/orders", f"/production/orders/{order['id']}", f"/production/orders/summary?{period}"):
        assert await _get(client, f"{API}{path}", as_device) == await _get(client, f"/api/v1{path}", as_cook), path


async def test_lots_items_and_recipes_read_by_the_device(client, kitchen, make_lot, as_cook, as_device):
    """Operational 03 · case 2. `/inventory/lots/by-code` left the list: the app route is the admin's now (decision 168,
    Inventory 42 Revision 3), so there is no cook answer to mirror; the device route is checked apart."""
    molho = kitchen["molho_item"]
    lot = await make_lot(molho, code="OP-2026-301", quantity=4000, portions=(2, "2000"))
    paths = [
        "/inventory/lots",
        "/inventory/lots/summary",
        f"/inventory/lots/{lot.id}",
        f"/inventory/lots/{lot.id}/labels",
        f"/inventory/lots/{lot.id}/inputs",
        "/inventory/items",
        "/inventory/categories/options",
        "/recipes/recipes",
        f"/recipes/recipes/{kitchen['molho'].id}",
        "/recipes/categories/options",
    ]

    for path in paths:
        assert await _get(client, f"{API}{path}", as_device) == await _get(client, f"/api/v1{path}", as_cook), path
    # The app route of the typed lot code is closed to the cook; the device route is unchanged (reported in Inventory 42 Revision 3)
    assert (await client.get(f"/api/v1/inventory/lots/by-code?code={lot.code}", headers=as_cook)).status_code == 403
    assert (await _get(client, f"{API}/inventory/lots/by-code?code={lot.code}", as_device))["data"]["id"] == str(lot.id)
    # Inventory 33: the history of a lot brings balances; closed to the cook and gone from the device
    assert (await client.get(f"{API}/inventory/lots/{lot.id}/movements", headers=as_device)).status_code in (404, 405)
    assert (await client.get(f"/api/v1/inventory/lots/{lot.id}/movements", headers=as_cook)).status_code == 403
    # Operational 09: the separation left the device (count decision 101)
    for path in ("/inventory/separations", "/inventory/separations/summary"):
        assert (await client.get(f"{API}{path}", headers=as_device)).status_code in (404, 405), path


async def test_preview_answers_and_writes_nothing(client, db_session, kitchen, as_device, as_cook):
    """Operational 03 · case 3."""
    body = selection((kitchen["molho"], "15"))

    response = await client.post(f"{API}/production/orders/preview", json=body, headers=as_device)

    assert response.status_code == 200
    assert response.json() == (await client.post(f"{ORDERS_URL}/preview", json=body, headers=as_cook)).json()
    assert await db_session.scalar(select(func.count()).select_from(ProductionOrder)) == 0


async def test_app_routes_refuse_the_device_cookie(client, kitchen, open_order, as_device):
    """Operational 03 · case 4 (decision 52)."""
    await open_order(kitchen["molho"], "15")

    for path in (ORDERS_URL, "/api/v1/inventory/lots", "/api/v1/recipes/recipes"):
        response = await client.get(path, headers=as_device)
        assert response.status_code == 401, path


async def test_values_hidden_from_the_cook_stay_hidden_on_the_device(client, kitchen, open_order, as_admin, as_device):
    """Operational 03 · case 5."""
    order = await open_order(kitchen["molho"], "15")
    await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "15"}, headers=as_admin)

    by_device = await _get(client, f"{API}/production/orders/{order['id']}", as_device)
    by_admin = await _get(client, f"{ORDERS_URL}/{order['id']}", as_admin)
    recipe_device = await _get(client, f"{API}/recipes/recipes/{kitchen['molho'].id}", as_device)
    recipe_admin = await _get(client, f"/api/v1/recipes/recipes/{kitchen['molho'].id}", as_admin)

    assert by_admin["data"]["real_cost"] is not None
    assert "real_cost" not in by_device["data"] and "balance" not in by_device["data"]["lot"]  # Production 20
    assert recipe_device != recipe_admin
    # Tech-spec 18 · case 06: no stock information in a recipe
    assert "stock_level" not in str(recipe_device)
    assert "stock_level" in str(recipe_admin)


# --- operators and LIFO (cases 6 to 8) ------------------------------------------------------------------------


async def test_operators_list_only_active_cooks_with_pin(client, make_cook, as_device):
    """Operational 03 · case 6."""
    await make_cook("Marcos")
    await make_cook("Ana Admin", role="admin")
    await make_cook("Edu Estoque", role="stockist")
    await make_cook("Ivo Inativo", is_active=False)
    await make_cook("Sem Pin", pin=None)

    response = await client.get(f"{API}/operators", headers=as_device)

    assert response.status_code == 200
    assert [row["name"] for row in response.json()["data"]] == ["Marcos"]
    assert set(response.json()["data"][0]) == {"id", "name"}


async def test_operators_come_last_selected_first_then_by_name(client, db_session, make_cook, device, as_device, company_a):
    """Operational 03 · case 7."""
    bruno, _, _, davi = [await make_cook(name) for name in ("Bruno", "carla", "Ana", "Davi")]
    now = datetime.now(UTC)
    db_session.add_all(
        [
            OperatorSelection(company_id=company_a.id, device_id=device[0].id, operator_id=bruno.id, selected_at=now - timedelta(hours=2)),
            OperatorSelection(company_id=company_a.id, device_id=device[0].id, operator_id=davi.id, selected_at=now - timedelta(minutes=5)),
        ]
    )
    await db_session.flush()

    names = [row["name"] for row in (await _get(client, f"{API}/operators", as_device))["data"]]

    assert names == ["Davi", "Bruno", "Ana", "carla"]


async def test_the_order_belongs_to_each_device(client, db_session, make_cook, make_device, company_a):
    """Operational 03 · case 8."""
    first, first_token = await make_device(name="Bancada quente")
    _, second_token = await make_device(name="Copa")
    await make_cook("Ana")
    zeca = await make_cook("Zeca")
    db_session.add(OperatorSelection(company_id=company_a.id, device_id=first.id, operator_id=zeca.id))
    await db_session.flush()

    on_first = [row["name"] for row in (await _get(client, f"{API}/operators", device_cookie(first_token)))["data"]]
    on_second = [row["name"] for row in (await _get(client, f"{API}/operators", device_cookie(second_token)))["data"]]

    assert on_first == ["Zeca", "Ana"]
    assert on_second == ["Ana", "Zeca"]


# --- revoked and other company (cases 9 and 10) -----------------------------------------------------------------


async def test_revoked_device_reads_nothing(client, make_device):
    """Operational 03 · case 9."""
    _, token = await make_device(status="revoked")

    for path in ("/operators", "/production/orders", "/inventory/lots", "/recipes/recipes"):
        response = await client.get(f"{API}{path}", headers=device_cookie(token))
        assert response.status_code == 401
        assert error(response)["code"] == "DEVICE_REVOKED"


async def test_device_of_another_company_sees_nothing_of_this_one(
    client, kitchen, open_order, make_lot, make_cook, make_device, company_b
):
    """Operational 03 · case 10."""
    order = await open_order(kitchen["molho"], "15")
    lot = await make_lot(kitchen["molho_item"], code="OP-2026-310", quantity=1000)
    await make_cook("Marcos")
    _, token = await make_device(company_b, name="Outra cozinha")
    foreign = device_cookie(token)

    assert (await _get(client, f"{API}/production/orders", foreign))["data"] == []
    assert (await client.get(f"{API}/production/orders/{order['id']}", headers=foreign)).status_code == 404
    assert (await _get(client, f"{API}/inventory/lots", foreign))["data"] == []
    assert (await client.get(f"{API}/inventory/lots/{lot.id}", headers=foreign)).status_code == 404
    assert (await _get(client, f"{API}/operators", foreign))["data"] == []
