"""Operational 12: nothing is written to the ledger by the device without the PIN (cases 07 to 10; count decisions 159, 161).

One contract test over the six routes of the device that write to the ledger (spec §4): a new
route that forgets the PIN breaks it."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLotLabelPrint, StockLotPortion, StockMovement
from src.modules.production.database.model import ProductionOrder
from tests.modules.operational.conftest import API, ORDERS_URL, PIN, device_cookie, error, selection

pytestmark = pytest.mark.anyio

# route name -> the movement type it writes (spec §4)
LEDGER_ROUTES = {
    "label_batch": "label_use",
    "declared_loss": "waste",
    "lot_loss": "waste",
    "discard": "waste",
    "completion": "production_output",
    "cancellation": "waste",
}


@pytest.fixture
async def device(make_device):
    return await make_device()


@pytest.fixture
def as_device(device) -> dict[str, str]:
    return device_cookie(device[1])


@pytest.fixture
async def bruno(make_cook):
    return await make_cook("Bruno")


@pytest.fixture
async def no_pin(make_cook):
    return await make_cook("Sem PIN", pin=None)


@pytest.fixture
async def requests_by_route(client, as_admin, kitchen, make_lot) -> dict[str, tuple[str, dict]]:
    """A valid (url, body without operator) for each route of the ledger, each on its own resource."""
    molho = kitchen["molho_item"]
    orders = []
    for _ in range(2):
        opened = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_admin)
        orders.append(opened.json()["data"][0]["id"])
    portioned = await make_lot(molho, code="OP-2026-701", quantity=6000, portions=(3, "2000"))
    for_loss = await make_lot(molho, code="OP-2026-702", quantity=5000)
    expired = await make_lot(molho, code="OP-2026-703", quantity=1500, expires_in=-1)
    return {
        "label_batch": (f"{API}/labels/batch", {"operations": [{"kind": "use", "lot_id": str(portioned.id), "portion_number": 1}]}),
        "declared_loss": (
            f"{API}/inventory/declared-losses",
            {"item_id": str(kitchen["tomate"].id), "quantity": "0.5", "unit": "kg", "cause": "spoiled", "justification": "Caiu da bancada de inox"},
        ),
        "lot_loss": (
            f"{API}/inventory/lots/{for_loss.id}/losses",
            {"cause": "spoiled", "justification": "Pote caiu na câmara fria", "portion_numbers": []},
        ),
        "discard": (f"{API}/inventory/lots/{expired.id}/discard", {"justification": "Validade vencida na câmara"}),
        "completion": (f"{API}/production/orders/{orders[0]}/completion", {"actual_quantity": "15"}),
        "cancellation": (
            f"{API}/production/orders/{orders[1]}/cancellation",
            {"kind": "loss", "category": "prep_error", "justification": "Molho queimou no fundo da panela"},
        ),
    }


async def ledger_count(session) -> int:
    return await session.scalar(select(func.count()).select_from(StockMovement))


async def test_the_routes_of_the_table_are_all_covered(requests_by_route):
    """The contract test names the same six routes as spec §4."""
    assert set(requests_by_route) == set(LEDGER_ROUTES)


@pytest.mark.parametrize("route", list(LEDGER_ROUTES))
async def test_a_cook_without_pin_writes_nothing_to_the_ledger(client, db_session, as_device, no_pin, requests_by_route, route):
    """Case 07."""
    url, body = requests_by_route[route]
    before = await ledger_count(db_session)

    response = await client.post(url, json=body | {"operator_id": str(no_pin.id), "pin": PIN}, headers=as_device)

    assert (response.status_code, error(response)["code"]) == (403, "PIN_NOT_SET")
    assert await ledger_count(db_session) == before


@pytest.mark.parametrize("route", list(LEDGER_ROUTES))
async def test_a_cook_with_pin_writes_to_the_ledger_with_the_device(client, db_session, device, as_device, bruno, requests_by_route, route):
    """Case 08: new lines of the type of the route (the loss of an order writes one per ingredient), all with the device and the cook."""
    url, body = requests_by_route[route]
    known = set(await db_session.scalars(select(StockMovement.id)))

    response = await client.post(url, json=body | {"operator_id": str(bruno.id), "pin": PIN}, headers=as_device)

    assert response.status_code in (200, 201), response.text
    new = [line for line in await db_session.scalars(select(StockMovement)) if line.id not in known]
    written = [line for line in new if line.movement_type == LEDGER_ROUTES[route]]
    assert written
    assert {(line.created_by, line.device_id) for line in written} == {(bruno.id, str(device[0].id))}
    if route != "cancellation":
        assert len(written) == 1


async def test_the_declared_routes_write_without_pin_and_leave_the_ledger_alone(
    client, db_session, as_device, bruno, kitchen, make_lot
):
    """Case 09: opening an order and confirming a print take the cook only, and write no ledger line."""
    lot = await make_lot(kitchen["molho_item"], code="OP-2026-704", quantity=6000, portions=(3, "2000"))
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))
    before = await ledger_count(db_session)

    opened = await client.post(
        f"{API}/production/orders", json=selection((kitchen["molho"], "15")) | {"operator_id": str(bruno.id)}, headers=as_device
    )
    printed = await client.post(
        f"{API}/inventory/lots/{lot.id}/label-prints",
        json={"portion_ids": [str(portion.id)], "operator_id": str(bruno.id)},
        headers=as_device,
    )

    assert (opened.status_code, printed.status_code) == (201, 201), (opened.text, printed.text)
    assert await db_session.scalar(select(ProductionOrder).where(ProductionOrder.id == uuid.UUID(opened.json()["data"][0]["id"])))
    assert await db_session.scalar(select(func.count()).select_from(StockLotLabelPrint)) == 1
    assert await ledger_count(db_session) == before


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/inventory/kitchen-movements"),
        ("patch", f"/inventory/declared-losses/{uuid.uuid4()}"),
        ("post", f"/inventory/declared-losses/{uuid.uuid4()}/cancellation"),
    ],
)
async def test_the_kitchen_movements_and_the_loss_corrections_are_gone(client, as_device, bruno, method, path):
    """Case 10: removed in Inventory 39 (count decision 159)."""
    body = None if method == "get" else {"operator_id": str(bruno.id), "pin": PIN}

    response = await client.request(method.upper(), f"{API}{path}", json=body, headers=as_device)

    assert response.status_code == 404
