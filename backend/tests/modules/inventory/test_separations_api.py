"""Separation routes (Inventory 18 §4; decisions 59 to 64, 69, 80 and 93 D)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLotPortion, StockMovement, StockSeparation
from tests.modules.inventory.conftest import assert_lot_invariants, error

# Deactivated in the app (Operational 09 rev. 2): the dormant router is mounted for these tests
pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("separation_routes")]

URL = "/api/v1/inventory/separations"
LOTS = "/api/v1/inventory/lots"


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


@pytest.fixture
async def portioned(molho, make_lot):
    """OP-2026-084: 9.5 L in 4 portions of 2 L and a remainder of 1.5 L."""
    return await make_lot(molho, code="OP-2026-084", quantity=9500, portions=(4, "2000"))


@pytest.fixture
async def whole(molho, make_lot):
    """OP-2026-079: 5 L, one label."""
    return await make_lot(molho, code="OP-2026-079", quantity=5000, expires_in=48)


@pytest.fixture
def separate(client, as_admin):
    async def post(headers=None, **body):
        body = {key: str(value) if isinstance(value, uuid.UUID) else value for key, value in body.items()}
        return await client.post(URL, json=body, headers=headers or as_admin)

    return post


@pytest.fixture
def give_back(client, as_admin):
    async def post(headers=None, **body):
        body = {key: str(value) if isinstance(value, uuid.UUID) else value for key, value in body.items()}
        return await client.post(f"{URL}/returns", json=body, headers=headers or as_admin)

    return post


async def _lot(client, headers, lot) -> dict:
    return (await client.get(f"{LOTS}/{lot.id}", headers=headers)).json()["data"]


def _portion(lot_out: dict, number: int) -> dict:
    return next(p for p in lot_out["portions"] if p["number"] == number)


async def test_separate_two_portions(client, as_admin, separate, portioned):
    """Inventory 18 · case 01."""
    response = await separate(lot_id=portioned.id, portion_numbers=[1, 2])

    assert response.status_code == 201
    data = response.json()["data"]
    assert len(data["separation_ids"]) == 2
    assert (data["lot"]["separated_quantity"], data["lot"]["stored_quantity"], data["lot"]["balance"]) == ("4.000", "5.500", "9.500")
    assert [p["status"] for p in data["lot"]["portions"]] == ["separated", "separated", "stored", "stored", "stored"]
    assert data["item_separated_quantity"] == "4.000"


async def test_one_portion_per_call_as_the_qr_reading(separate, portioned):
    """Inventory 18 · case 02 (V1)."""
    first = await separate(lot_id=portioned.id, portion_numbers=[3])
    second = await separate(lot_id=portioned.id, portion_numbers=[4])

    assert (first.status_code, second.status_code) == (201, 201)
    assert second.json()["data"]["item_separated_quantity"] == "4.000"


async def test_separating_a_separated_portion_again_tells_who_and_when(separate, portioned, as_cook):
    """Inventory 18 · case 03."""
    await separate(lot_id=portioned.id, portion_numbers=[2], headers=as_cook)

    response = await separate(lot_id=portioned.id, portion_numbers=[2])

    assert response.status_code == 409
    body = error(response)
    assert (body["code"], body["message"]) == ("PORTION_ALREADY_SEPARATED", "Porção 2 de 4 já separada por Cozinheiro A.")
    details = {detail["field"]: detail["message"] for detail in body["details"]}
    assert details["separated_by"] == "Cozinheiro A"
    assert details["separated_at"]  # ISO date: the screen shows it in the device time zone


@pytest.mark.parametrize(
    ("status", "code"),
    [("used", "PORTION_USED"), ("replaced", "PORTION_REPLACED"), ("label_pending", "PORTION_LABEL_PENDING")],
)
async def test_portion_that_cannot_be_separated(db_session, separate, portioned, status, code):
    """Inventory 18 · cases 04 to 06."""
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == portioned.id, StockLotPortion.number == 1))
    portion.status = status
    await db_session.flush()

    response = await separate(lot_id=portioned.id, portion_numbers=[1])

    assert response.status_code == 409
    assert error(response)["code"] == code


async def test_unknown_portion_number(separate, portioned):
    """Inventory 18 · case 07."""
    response = await separate(lot_id=portioned.id, portion_numbers=[9])

    assert response.status_code == 404
    assert error(response)["code"] == "PORTION_NOT_FOUND"


async def test_expired_and_depleted_lots(db_session, separate, molho, make_lot):
    """Inventory 18 · case 08."""
    expired = await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=-1, produced_ago=80)
    depleted = await make_lot(molho, code="OP-2026-002", quantity=1000)
    depleted.balance = Decimal(0)
    await db_session.flush()

    gone = await separate(lot_id=expired.id, portion_numbers=[1])
    empty = await separate(lot_id=depleted.id, quantity="0.5")

    assert (gone.status_code, error(gone)["code"], error(gone)["message"]) == (409, "LOT_EXPIRED", "Lote vencido: não pode ser separado.")
    assert (empty.status_code, error(empty)["code"]) == (409, "LOT_DEPLETED")


async def test_whole_lot_by_quantity_and_above_the_stored(client, as_admin, separate, whole):
    """Inventory 18 · case 09 (and 93 D: several separations by quantity)."""
    first = await separate(lot_id=whole.id, quantity="2")
    second = await separate(lot_id=whole.id, quantity="1.5")
    above = await separate(lot_id=whole.id, quantity="2")

    assert (first.status_code, second.status_code) == (201, 201)
    lot = second.json()["data"]["lot"]
    assert (lot["separated_quantity"], lot["stored_quantity"], lot["portions"][0]["status"]) == ("3.500", "1.500", "separated")
    assert above.status_code == 409
    assert (error(above)["code"], error(above)["message"]) == ("INSUFFICIENT_STORED_STOCK", "Só 1,5 L guardados neste lote.")


async def test_a_portioned_lot_is_not_separated_by_quantity(separate, portioned):
    """Inventory 18 §4.2: the portions are read or picked (decision 60)."""
    response = await separate(lot_id=portioned.id, quantity="1")

    assert response.status_code == 422
    assert error(response)["code"] == "PORTIONS_REQUIRED"


async def test_unlotted_by_quantity_and_above_it(separate, molho, add_unlotted, whole):
    """Inventory 18 · case 10 (decision 63)."""
    await add_unlotted(molho, 1200)

    ok = await separate(item_id=molho.id, quantity="1")
    above = await separate(item_id=molho.id, quantity="0.5")

    assert ok.status_code == 201
    assert (ok.json()["data"]["lot"], ok.json()["data"]["item_separated_quantity"]) == (None, "1.000")
    assert (above.status_code, error(above)["code"]) == (409, "INSUFFICIENT_STORED_STOCK")
    assert error(above)["message"] == "Só 0,2 L guardados sem lote."


async def test_raw_item_is_not_separated(separate, make_item):
    """Inventory 18 · case 11."""
    raw = await make_item(name="Tomate")

    response = await separate(item_id=raw.id, quantity="1")

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "ITEM_NOT_SEMI_PREPARED", "item_id")


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"lot_id": str(uuid.uuid4())},
        {"lot_id": str(uuid.uuid4()), "portion_numbers": [1], "quantity": "1"},
        {"item_id": str(uuid.uuid4())},
        {"lot_id": str(uuid.uuid4()), "item_id": str(uuid.uuid4()), "quantity": "1"},
    ],
)
async def test_body_with_two_ways_or_none(client, as_admin, body):
    """Inventory 18 · case 12."""
    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_cook_separates_and_returns(separate, give_back, portioned, as_cook, client):
    """Inventory 18 · case 13 (decision 64)."""
    separated = await separate(lot_id=portioned.id, portion_numbers=[1], headers=as_cook)
    portion_id = _portion(separated.json()["data"]["lot"], 1)["id"]

    returned = await give_back(lot_id=portioned.id, portions=[{"portion_id": portion_id, "outcome": "intact"}], headers=as_cook)

    assert (separated.status_code, returned.status_code) == (201, 201)


async def test_lot_of_another_company_is_not_found(separate, portioned, as_admin_b):
    """Inventory 18 · case 14."""
    response = await separate(lot_id=portioned.id, portion_numbers=[1], headers=as_admin_b)

    assert (response.status_code, error(response)["code"]) == (404, "LOT_NOT_FOUND")


async def test_undo_one_intact_portion_before_any_consumption(separate, give_back, portioned):
    """Inventory 18 · case 15 ("Desfazer", V1)."""
    lot = (await separate(lot_id=portioned.id, portion_numbers=[1, 2])).json()["data"]["lot"]

    response = await give_back(lot_id=portioned.id, portions=[{"portion_id": _portion(lot, 2)["id"], "outcome": "intact"}])

    assert response.status_code == 201
    data = response.json()["data"]
    assert [p["status"] for p in data["lot"]["portions"]][:2] == ["separated", "stored"]
    assert (data["lot"]["separated_quantity"], data["leftovers"]) == ("2.000", [])


async def test_return_after_consumption_closes_the_lot_with_a_leftover(
    db_session, give_back, molho, portioned, make_separation, client, as_admin
):
    """Inventory 18 · case 16: portions 1 to 3 separated (6 L), an order used 3.5 L: the
    remaining 2.5 L are portion 1 intact, portion 2 with 0.5 L left and portion 3 used."""
    for number in (1, 2, 3):
        await make_separation(molho, lot=portioned, number=number, quantity=2000, remaining={1: 0, 2: 500, 3: 2000}[number])
    portioned.balance = Decimal(6000)  # 9.5 L − 3.5 L consumed
    await db_session.flush()
    lot = await _lot(client, as_admin, portioned)

    response = await give_back(
        lot_id=portioned.id,
        portions=[
            {"portion_id": _portion(lot, 1)["id"], "outcome": "intact"},
            {"portion_id": _portion(lot, 2)["id"], "outcome": "partial", "quantity": "0.5"},
            {"portion_id": _portion(lot, 3)["id"], "outcome": "used"},
        ],
    )

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert [(p["number"], p["status"]) for p in data["lot"]["portions"]] == [
        (1, "stored"),
        (2, "replaced"),
        (3, "used"),
        (4, "stored"),
        (5, "stored"),
        (6, "label_pending"),
    ]
    [leftover] = data["leftovers"]
    assert (leftover["number"], leftover["kind"], leftover["label"], leftover["quantity"], leftover["status"]) == (
        6,
        "leftover",
        "Sobra da Porção 2",
        "0.500",
        "label_pending",
    )
    assert data["lot"]["expires_at"] == lot["expires_at"]  # the leftover keeps the lot dates
    assert data["lot"]["separated_quantity"] == "0.000"


async def test_wrong_total_after_consumption(db_session, give_back, molho, portioned, make_separation, client, as_admin):
    """Inventory 18 · case 17."""
    await make_separation(molho, lot=portioned, number=1, quantity=2000, remaining=500)
    await make_separation(molho, lot=portioned, number=2, quantity=2000)
    lot = await _lot(client, as_admin, portioned)

    response = await give_back(
        lot_id=portioned.id,
        portions=[
            {"portion_id": _portion(lot, 1)["id"], "outcome": "used"},
            {"portion_id": _portion(lot, 2)["id"], "outcome": "intact"},
        ],
    )

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["message"]) == (
        "RETURN_TOTAL_MISMATCH",
        "A devolução soma 2 L, mas há 2,5 L separados deste lote.",
    )


async def test_partial_without_quantity(client, as_admin):
    """Inventory 18 · case 18."""
    body = {"lot_id": str(uuid.uuid4()), "portions": [{"portion_id": str(uuid.uuid4()), "outcome": "partial"}]}

    response = await client.post(f"{URL}/returns", json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_returning_expired_separated_is_refused(give_back, molho, make_lot, make_separation, client, as_admin):
    """Inventory 18 · case 19."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=-1, produced_ago=80)
    await make_separation(molho, lot=lot, number=1, quantity=1000)
    out = await _lot(client, as_admin, lot)

    response = await give_back(lot_id=lot.id, portions=[{"portion_id": out["portions"][0]["id"], "outcome": "intact"}])

    assert (response.status_code, error(response)["code"]) == (409, "SEPARATED_EXPIRED_NOT_RETURNABLE")


async def test_return_unlotted_by_quantity(client, as_admin, separate, give_back, molho, add_unlotted):
    """Inventory 18 · case 20."""
    await add_unlotted(molho, 2000)
    await separate(item_id=molho.id, quantity="1.5")

    response = await give_back(item_id=molho.id, quantity="1")

    assert response.status_code == 201
    assert response.json()["data"] == {"lot": None, "leftovers": []}
    item = (await client.get(f"/api/v1/inventory/items/{molho.id}", headers=as_admin)).json()["data"]
    assert item["separated_quantity"] == "0.500"


async def test_leftover_of_a_leftover(db_session, give_back, separate, molho, portioned, make_separation, client, as_admin):
    """Inventory 18 · case 21."""
    await make_separation(molho, lot=portioned, number=2, quantity=2000, remaining=500)
    portioned.balance = Decimal(8000)
    await db_session.flush()
    lot = await _lot(client, as_admin, portioned)
    first = await give_back(lot_id=portioned.id, portions=[{"portion_id": _portion(lot, 2)["id"], "outcome": "partial", "quantity": "0.5"}])
    leftover = first.json()["data"]["leftovers"][0]
    db_portion = await db_session.get(StockLotPortion, uuid.UUID(leftover["id"]))
    db_portion.status = "stored"  # its label was printed (Inventory 19)
    await db_session.flush()
    await separate(lot_id=portioned.id, portion_numbers=[leftover["number"]])
    separation = await db_session.scalar(select(StockSeparation).where(StockSeparation.portion_id == db_portion.id, StockSeparation.status == "active"))
    separation.remaining = Decimal(200)
    portioned.balance -= Decimal(300)
    await db_session.flush()

    second = await give_back(lot_id=portioned.id, portions=[{"portion_id": leftover["id"], "outcome": "partial", "quantity": "0.2"}])

    assert second.status_code == 201, second.text
    assert second.json()["data"]["leftovers"][0]["label"] == "Sobra da Sobra da Porção 2"


async def test_partial_return_of_a_whole_lot_keeps_the_rest_of_the_pot(db_session, give_back, separate, molho, whole):
    """Production decision 93 D: the leftover holds what came back plus what was never separated."""
    await separate(lot_id=whole.id, quantity="2")
    separation = await db_session.scalar(select(StockSeparation).where(StockSeparation.lot_id == whole.id))
    separation.remaining = Decimal(500)  # an order used 1.5 L
    whole.balance = Decimal(3500)
    await db_session.flush()
    label = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == whole.id))

    response = await give_back(lot_id=whole.id, portions=[{"portion_id": str(label.id), "outcome": "partial", "quantity": "0.5"}])

    [leftover] = response.json()["data"]["leftovers"]
    assert (leftover["label"], leftover["quantity"]) == ("Sobra do Lote inteiro", "3.500")


async def test_expired_loss_of_the_separated(db_session, client, as_cook, molho, make_lot, make_separation):
    """Inventory 18 · case 22 (decision 64): only the separated part; the cook may do it."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=6000, expires_in=-1, produced_ago=80, portions=(3, "2000"))
    await make_separation(molho, lot=lot, number=1, quantity=2000)
    await make_separation(molho, lot=lot, number=2, quantity=2000, remaining=1500)

    response = await client.post(f"{URL}/expired-losses", json={"lot_id": str(lot.id)}, headers=as_cook)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["balance"], data["separated_quantity"]) == ("2.500", "0.000")
    assert [p["status"] for p in data["portions"]] == ["used", "used", "stored"]
    waste = await db_session.scalar(select(StockMovement).where(StockMovement.item_id == molho.id).order_by(StockMovement.entry_number.desc()).limit(1))
    assert (waste.movement_type, waste.quantity, waste.reason) == ("waste", Decimal("-3500.0000"), "Validade vencida")
    await assert_lot_invariants(db_session, molho)


async def test_expired_loss_of_a_valid_separated_is_refused(client, as_admin, molho, portioned, make_separation):
    """Inventory 18 · case 23."""
    await make_separation(molho, lot=portioned, number=1, quantity=2000)

    response = await client.post(f"{URL}/expired-losses", json={"lot_id": str(portioned.id)}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "SEPARATED_NOT_EXPIRED")


async def test_discarding_a_lot_with_stored_and_separated(db_session, client, as_admin, molho, make_lot, make_separation):
    """Inventory 18 · case 24."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=6000, expires_in=-1, produced_ago=80, portions=(3, "2000"))
    separation = await make_separation(molho, lot=lot, number=1, quantity=2000)

    response = await client.post(f"{LOTS}/{lot.id}/discard", headers=as_admin)

    assert response.status_code == 200
    assert (response.json()["data"]["balance"], response.json()["data"]["separated_quantity"]) == ("0.000", "0.000")
    await db_session.refresh(separation)
    assert (separation.status, separation.remaining) == ("lost", 0)
    assert {p["status"] for p in response.json()["data"]["portions"]} == {"used"}


@pytest.fixture
async def separated_scene(db_session, molho, make_item, make_lot, add_unlotted, make_separation, make_reservation):
    """Molho: 1 L unlotted separated, OP-084 (portions 1 and 2 separated) and an expired lot
    separated; 6 L reserved by OP-2026-091 and OP-2026-092. Caldo: only reserved."""
    await add_unlotted(molho, 1000)
    fresh = await make_lot(molho, code="OP-2026-084", quantity=9500, expires_in=96, portions=(4, "2000"))
    old = await make_lot(molho, code="OP-2026-060", quantity=1000, expires_in=-1, produced_ago=80)
    await make_separation(molho, quantity=1000, name="Bruno")
    await make_separation(molho, lot=fresh, number=1, quantity=2000)
    await make_separation(molho, lot=fresh, number=2, quantity=2000)
    await make_separation(molho, lot=old, number=1, quantity=1000)
    await make_reservation(molho, quantity="4000", code="OP-2026-091")
    await make_reservation(molho, quantity="2000", code="OP-2026-092")
    caldo = await make_item(name="Caldo de Frango", kind="semi_prepared", base_unit="ml", unit="l")
    await make_reservation(caldo, quantity="1000", code="OP-2026-093")
    return {"fresh": fresh, "old": old, "caldo": caldo}


async def test_list_grouped_by_item_unlotted_first_then_by_expiry(client, as_admin, separated_scene):
    """Inventory 18 · case 25."""
    response = await client.get(URL, headers=as_admin)

    assert response.status_code == 200
    groups = response.json()["data"]
    assert [g["item"]["name"] for g in groups] == ["Caldo de Frango", "Molho de Tomate"]
    entries = groups[1]["entries"]
    assert [(e["lot"] and e["lot"]["code"], e["status"], e["quantity"], e["portions_label"], e["use_first"]) for e in entries] == [
        (None, None, "1.000", None, True),
        ("OP-2026-060", "expired", "1.000", None, False),
        ("OP-2026-084", "valid", "4.000", "Porções 1 e 2 de 4", False),
    ]
    assert entries[0]["created_by_name"] == "Bruno"


async def test_group_coverage(client, as_admin, separated_scene):
    """Inventory 18 · case 26."""
    groups = (await client.get(URL, headers=as_admin)).json()["data"]

    caldo, molho = groups
    assert (molho["separated_valid"], molho["requested"], molho["requested_by"], molho["missing"]) == (
        "5.000",
        "6.000",
        ["OP-2026-091", "OP-2026-092"],
        "1.000",
    )
    assert (caldo["separated_valid"], caldo["missing"], caldo["entries"]) == ("0.000", "1.000", [])


async def test_list_filters_and_search_by_lot_code(client, as_admin, separated_scene):
    """Inventory 18 · case 27."""
    async def names(**params):
        return [g["item"]["name"] for g in (await client.get(URL, params=params, headers=as_admin)).json()["data"]]

    assert await names(status="expired") == ["Molho de Tomate"]
    assert await names(status="unlotted") == ["Molho de Tomate"]
    assert await names(status="expiring") == []
    assert await names(search="op-2026-084") == ["Molho de Tomate"]
    assert await names(search="caldo") == ["Caldo de Frango"]


async def test_summary_cards(client, as_admin, separated_scene):
    """Inventory 18 · case 28."""
    response = await client.get(f"{URL}/summary", headers=as_admin)

    assert response.json()["data"] == {"items_count": 1, "short_items_count": 2, "expired_count": 1}


async def test_item_out_tells_the_unlotted_still_stored(client, as_admin, as_admin_b, separate, molho, add_unlotted, make_lot, make_item):
    """Production 12 · cases 1 to 3: what is left to separate "Sem lote", after what was separated."""
    await add_unlotted(molho, 10_000)
    await make_lot(molho, code="OP-2026-001", quantity=3000)
    raw = await make_item(name="Tomate")
    url = f"/api/v1/inventory/items/{molho.id}"

    before = (await client.get(url, headers=as_admin)).json()["data"]
    await separate(item_id=molho.id, quantity="4")
    partly = (await client.get(url, headers=as_admin)).json()["data"]
    await separate(item_id=molho.id, quantity="6")
    nothing = (await client.get(url, headers=as_admin)).json()["data"]
    plain = (await client.get(f"/api/v1/inventory/items/{raw.id}", headers=as_admin)).json()["data"]

    # The total "Sem lote" does not change (decision 45): only the stored part goes down
    assert [(item["unlotted_quantity"], item["unlotted_stored_quantity"]) for item in (before, partly, nothing)] == [
        ("10.000", "10.000"),
        ("10.000", "6.000"),
        ("10.000", "0.000"),
    ]
    assert plain["unlotted_stored_quantity"] is None
    assert (await client.get(url, headers=as_admin_b)).status_code == 404
