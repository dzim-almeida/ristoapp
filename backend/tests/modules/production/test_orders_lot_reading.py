"""Labels and lots in the order reads (Production 07 · cases 28 to 33; Production 20 · cases 04 to 09)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.production.database.model import ProductionOrder
from tests.modules.inventory.conftest import assert_lot_invariants
from tests.modules.production.conftest import ORDERS_URL, error

pytestmark = pytest.mark.anyio

USES_URL = "/api/v1/inventory/label-uses"
UNUSED = {"kind": "unused", "justification": "Mudança no cardápio do dia"}


async def _list(client, headers) -> dict[str, dict]:
    return {row["code"]: row for row in (await client.get(ORDERS_URL, headers=headers)).json()["data"]}


async def _detail(client, headers, order) -> dict:
    response = await client.get(f"{ORDERS_URL}/{order['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _row(detail: dict, name: str) -> dict:
    return next(row for row in detail["items"] if row["item"]["name"] == name)


def complete(client, order, headers, quantity: str = "2", **fields):
    return client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": quantity} | fields, headers=headers)


@pytest.fixture
async def portioned(risoto, make_lot):
    """Caldo in 4 portions of 0.5 L, expiring in 50 h."""
    return await make_lot(risoto["caldo"], code="OP-2026-060", quantity=2000, portions=(4, "500"), expires_in=50, cost="0.01")


async def test_list_brings_the_lot_of_a_completed_order(client, as_admin, open_order, kitchen):
    """Production 07 · case 28."""
    order = await open_order(kitchen["molho"], "3")
    await complete(client, order, as_admin, "3")

    row = (await _list(client, as_admin))[order["code"]]

    assert (row["lot"]["code"], row["lot"]["item_name"]) == (order["code"], "Molho de Tomate Rústico")
    assert "separation_status" not in row


async def test_reading_inside_an_order(db_session, client, headers_of, open_order, risoto, read_in, portioned):
    """Production 20 · case 06: every role; the label leaves now, with the order as reference."""
    order = await open_order(risoto["risoto"], "2")

    uses = [await read_in(order, portioned, number, headers=headers_of[role]) for number, role in enumerate(("admin", "stockist", "cook"), 1)]

    assert [use["reference"]["code"] for use in uses] == [order["code"]] * 3
    lines = list(await db_session.scalars(select(StockMovement).where(StockMovement.reference_id == uuid.UUID(order["id"]))))
    assert [(line.movement_type, line.quantity) for line in lines] == [("production_use", Decimal(-500))] * 3
    await assert_lot_invariants(db_session, risoto["caldo"])


async def test_what_a_reading_inside_an_order_refuses(client, as_admin, as_admin_b, open_order, risoto, read_in, portioned):
    """Production 20 · case 06."""
    order = await open_order(risoto["risoto"], "2")
    closed = await open_order(risoto["risoto"], "2")
    await client.post(f"{ORDERS_URL}/{closed['id']}/cancellation", json=UNUSED, headers=as_admin)
    await read_in(order, portioned, 1)
    body = {"lot_id": str(portioned.id), "portion_number": 2}

    responses = [
        await client.post(f"{ORDERS_URL}/{closed['id']}/label-uses", json=body, headers=as_admin),
        await client.post(f"{ORDERS_URL}/{order['id']}/label-uses", json=body, headers=as_admin_b),
        await client.post(f"{ORDERS_URL}/{uuid.uuid4()}/label-uses", json=body, headers=as_admin),
        await client.post(f"{ORDERS_URL}/{order['id']}/label-uses", json=body | {"portion_number": 1}, headers=as_admin),
        await client.post(f"{ORDERS_URL}/{order['id']}/label-uses", json=body, headers={}),
    ]

    assert [(r.status_code, r.json().get("error", {}).get("code")) for r in responses] == [
        (409, "ORDER_NOT_PENDING"), (404, "ORDER_NOT_FOUND"), (404, "ORDER_NOT_FOUND"), (409, "LABEL_ALREADY_USED"), (401, "ACCESS_TOKEN_INVALID"),
    ]  # fmt: skip


async def test_the_pending_detail(client, as_admin, open_order, risoto, read_in, portioned):
    """Production 20 · case 07: what was read, net of what came back, and the lots to use first."""
    order = await open_order(risoto["risoto"], "2")
    first = await read_in(order, portioned, 1)
    await read_in(order, portioned, 2)
    await read_in(order, risoto["later"], quantity="0.3")
    await client.post(f"{USES_URL}/{first['id']}/return", json={}, headers=as_admin)

    detail = await _detail(client, as_admin, order)

    caldo, tomate = _row(detail, "Caldo de Frango"), _row(detail, "Tomate Italiano")
    assert (caldo["required_quantity"], caldo["read_quantity"]) == ("1.000", "0.800")
    assert [lot["code"] for lot in caldo["use_first"]] == ["OP-2026-050", "OP-2026-060", "OP-2026-051"]
    assert (tomate["read_quantity"], tomate["use_first"], tomate["consumed_lots"]) == (None, [], [])
    assert [(use["lot"]["code"], use["remaining_quantity"]) for use in detail["label_uses"]] == [
        ("OP-2026-060", "0.000"), ("OP-2026-060", "0.500"), ("OP-2026-051", "0.300"),
    ]  # fmt: skip


async def test_the_completed_detail(client, as_admin, open_order, risoto, read_in, portioned):
    """Production 20 · case 07: the consumed lots are the labels left read."""
    order = await open_order(risoto["risoto"], "2")
    back = await read_in(order, portioned, 1)
    await read_in(order, portioned, 2)
    await read_in(order, risoto["soon"], quantity="0.6")
    gone = await read_in(order, risoto["later"], quantity="0.2")
    await client.post(f"{USES_URL}/{back['id']}/return", json={}, headers=as_admin)
    await client.post(f"{USES_URL}/{gone['id']}/return", json={"quantity": "0.2"}, headers=as_admin)
    await complete(client, order, as_admin)

    detail = await _detail(client, as_admin, order)

    caldo = _row(detail, "Caldo de Frango")
    assert [(entry["lot"]["code"], entry["quantity"]) for entry in caldo["consumed_lots"]] == [("OP-2026-050", "0.600"), ("OP-2026-060", "0.500")]
    assert caldo["use_first"] == []
    assert detail["lot"]["limited_by"]["code"] == "OP-2026-050"


async def test_an_order_completed_before_production_20(db_session, client, as_admin, open_order, risoto, add_movement):
    """Production 20 · case 07: its Saídas still show where they came from."""
    order = await open_order(risoto["risoto"], "2")
    await complete(client, order, as_admin)
    line = await add_movement(
        risoto["caldo"], movement_type="production_use", quantity="-1000", input_unit="ml", origin="production",
        reference_id=uuid.UUID(order["id"]), reference_code=order["code"],
    )  # fmt: skip
    from src.modules.inventory.services import lots

    await lots.write_parts(db_session, _admin_ctx(risoto), line, [(None, Decimal(-1000))])

    detail = await _detail(client, as_admin, order)

    assert [(entry["lot"], entry["quantity"]) for entry in _row(detail, "Caldo de Frango")["consumed_lots"]] == [(None, "1.000")]


def _admin_ctx(risoto):
    from src.modules.auth.public import CompanyRole, SecurityContext

    item = risoto["caldo"]
    return SecurityContext(user_id=item.created_by, company_id=item.company_id, role=CompanyRole.ADMIN, name="Admin A")


async def test_detail_brings_the_copied_shelf_lives_and_the_lot(client, as_admin, open_order, risoto):
    """Production 07 · case 31."""
    order = await open_order(risoto["risoto"], "2")
    await complete(client, order, as_admin, portioning={"kind": "portions", "portion_quantity": "500", "portion_unit": "g", "portion_count": 4})

    detail = await _detail(client, as_admin, order)

    assert [(s["name"], s["shelf_life"]["value"], s["shelf_life"]["unit"]) for s in detail["shelf_lives"]] == [
        ("Refrigerado Risoto", 3, "days"),
        ("Congelado", 30, "days"),
    ]
    assert (detail["lot"]["code"], detail["lot"]["label_count"], detail["lot"]["balance"]) == (order["code"], 4, "2.000")
    assert detail["lot"]["origin_unlotted"] is True  # Caldo without any reading (count decision 91)


async def test_an_order_completed_before_the_lots_has_no_lot(db_session, client, as_admin, open_order, kitchen):
    """Production 07 · case 32 (D3)."""
    order = await open_order(kitchen["molho"], "3")
    await db_session.execute(
        update(ProductionOrder)
        .where(ProductionOrder.code_number == int(order["code"][-3:]))
        .values(status="cancelled", cancel_kind="unused", justification="Cancelada antes dos lotes", closed_at=ProductionOrder.created_at)
    )

    detail = await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)

    assert detail.status_code == 200
    assert detail.json()["data"]["lot"] is None
    assert (await _list(client, as_admin))[order["code"]]["lot"] is None


async def test_the_cook_sees_no_value_nor_stock(client, as_cook, open_order, risoto, read_in, portioned):
    """Production 07 · case 33; Production 20 · case 08 (count decision 122)."""
    order = await open_order(risoto["risoto"], "2")
    await read_in(order, portioned, 1, headers=as_cook)

    pending = await _detail(client, as_cook, order)
    completed = (await complete(client, order, as_cook)).json()["data"]
    detail = await _detail(client, as_cook, order)

    caldo = _row(pending, "Caldo de Frango")
    assert set(caldo) == {"item", "required_quantity", "read_quantity", "use_first", "consumed_lots"}
    assert caldo["read_quantity"] == "0.500"
    for data in (pending, detail):
        assert set(data) & {"real_cost", "real_unit_cost", "real_missing_cost", "theoretical_cost", "theoretical_unit_cost", "theoretical_missing_cost", "loss_cost"} == set()
    assert "balance" not in completed["lot"] and "balance" not in detail["lot"]


async def test_c18_a_wrong_label_given_back_in_an_open_order(db_session, client, as_cook, open_order, risoto, read_in, portioned, make_lot):
    """Production 20 · case 04 (C18): the right label sets cost and validity; nothing else moves."""
    wrong = await make_lot(risoto["caldo"], code="OP-2026-061", quantity=1000, portions=(2, "500"), expires_in=10, cost="0.02")
    order = await open_order(risoto["risoto"], "1")
    mistake = await read_in(order, wrong, 1, headers=as_cook)
    await client.post(f"{USES_URL}/{mistake['id']}/return", json={}, headers=as_cook)
    await read_in(order, portioned, 1, headers=as_cook)

    response = await complete(client, order, as_cook, "1")

    lot = await db_session.scalar(select(StockLot).where(StockLot.code == order["code"]))
    assert response.status_code == 200, response.text
    assert (lot.limited_by_lot_id, lot.origin_unlotted, lot.origin_corrected) == (portioned.id, False, False)
    await assert_lot_invariants(db_session, risoto["caldo"])


async def test_c19_a_wrong_label_given_back_after_the_completion(db_session, client, as_cook, open_order, risoto, read_in, portioned, make_lot):
    """Production 20 · case 05 (C19): the lot keeps cost and printed period; it is marked corrected."""
    wrong = await make_lot(risoto["caldo"], code="OP-2026-061", quantity=1000, portions=(2, "500"), expires_in=10)
    order = await open_order(risoto["risoto"], "1")
    mistake = await read_in(order, wrong, 1, headers=as_cook)
    await complete(client, order, as_cook, "1")
    lot = await db_session.scalar(select(StockLot).where(StockLot.code == order["code"]))
    before = (lot.expires_at, (await _detail(client, as_cook, order))["lot"]["expires_at"])
    lines = await db_session.scalar(select(func.count()).where(StockMovement.item_id == lot.item_id))

    response = await client.post(f"{USES_URL}/{mistake['id']}/return", json={}, headers=as_cook)
    right = await client.post(
        USES_URL, json={"lot_id": str(portioned.id), "portion_number": 1, "corrects_use_id": mistake["id"]}, headers=as_cook
    )

    assert (response.status_code, right.status_code) == (201, 201), right.text
    await db_session.refresh(lot)
    assert (lot.expires_at, lot.origin_corrected) == (before[0], True)
    assert await db_session.scalar(select(func.count()).where(StockMovement.item_id == lot.item_id)) == lines
    assert (await _detail(client, as_cook, order))["lot"]["origin_corrected"] is True


async def test_cancelling_without_use(client, as_admin, open_order, risoto, read_in, portioned):
    """Production 20 · case 09 (count decision 92): what was read comes back first."""
    order = await open_order(risoto["risoto"], "2")
    use = await read_in(order, portioned, 3)
    cancel = f"{ORDERS_URL}/{order['id']}/cancellation"

    refused = await client.post(cancel, json=UNUSED, headers=as_admin)
    await client.post(f"{USES_URL}/{use['id']}/return", json={}, headers=as_admin)
    accepted = await client.post(cancel, json=UNUSED, headers=as_admin)

    assert (refused.status_code, error(refused)["code"]) == (409, "ORDER_HAS_LABEL_USES")
    assert error(refused)["message"] == "Devolva as etiquetas lidas nesta ordem antes de cancelar."
    assert [detail["message"] for detail in error(refused)["details"]] == ["OP-2026-060 · Porção 3 de 4"]
    assert accepted.status_code == 200, accepted.text


async def test_a_leftover_label_still_holds_the_order(client, as_admin, open_order, risoto, read_in, portioned):
    """Production 20 · case 09 (D2)."""
    order = await open_order(risoto["risoto"], "2")
    use = await read_in(order, portioned, 1)
    await client.post(f"{USES_URL}/{use['id']}/leftover", json={"quantity": "0.2"}, headers=as_admin)

    response = await client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=UNUSED, headers=as_admin)

    assert error(response)["code"] == "ORDER_HAS_LABEL_USES"


async def test_a_loss_keeps_the_readings(db_session, client, as_admin, open_order, risoto, read_in, portioned):
    """Production 20 · case 10: the labels read stay read; their value enters the loss."""
    order = await open_order(risoto["risoto"], "2")
    await read_in(order, portioned, 1)

    response = await client.post(
        f"{ORDERS_URL}/{order['id']}/cancellation",
        json={"kind": "loss", "category": "spoiled", "justification": "Caldo azedou na panela"},
        headers=as_admin,
    )

    assert response.status_code == 200, response.text
    stored = await db_session.get(ProductionOrder, uuid.UUID(order["id"]), populate_existing=True)
    average = await db_session.scalar(
        select(StockMovement.average_cost_after).where(StockMovement.item_id == risoto["caldo"].id).order_by(StockMovement.entry_number.desc()).limit(1)
    )
    assert stored.loss_cost == Decimal("4.00") + (500 * average).quantize(Decimal("0.01"))  # Tomate 0.5 kg at 8/kg and the Caldo read
    assert (await _detail(client, as_admin, order))["label_uses"][0]["remaining_quantity"] == "0.500"
