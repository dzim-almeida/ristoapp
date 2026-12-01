"""Looking a label up, the readings of a lot and the contract (Inventory 30 §10, cases 25 to 36)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import event, func, select

from src.core.errors import AppError
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.public import (
    LabelUseRequest,
    PortioningKind,
    PortionStatus,
    StockOrigin,
    StockReference,
    acknowledge_expiry_alert,
    get_count_labels,
    get_reference_label_uses,
    list_expiry_alerts,
    resolve_label,
    use_label,
)
from tests.modules.inventory.conftest import error
from tests.modules.inventory.test_label_return_api import (
    age,
    give_back,
    leftover,
    order,  # noqa: F401
    read_in_order,
    used,
)
from tests.modules.inventory.test_label_use_api import (
    portioned,  # noqa: F401
    read,
    sauce,  # noqa: F401
    whole,  # noqa: F401
)

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/labels/by-code"


async def look(client, headers, **params):
    return await client.get(URL, params=params, headers=headers)


def _keys(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in _keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in _keys(child)}
    return set()


async def test_by_code_and_by_qr(client, as_cook, portioned):
    """Case 25."""
    answers = [
        (await look(client, as_cook, code="OP-2026-084-3")).json()["data"],
        (await look(client, as_cook, code=" op-2026-084-3 ")).json()["data"],
        (await look(client, as_cook, lot_id=str(portioned.id), portion_number=3)).json()["data"],
    ]

    assert answers[0] == answers[1] == answers[2]
    assert (answers[0]["label_code"], answers[0]["portion_label"], answers[0]["quantity"]) == ("OP-2026-084-3", "Porção 3 de 10", "0.500")
    assert (answers[0]["can_use"], answers[0]["needs_quantity"], answers[0]["status"]) == (True, False, "stored")


async def test_codes_of_lots(client, as_cook, as_admin_b, portioned, whole):
    """Case 26."""
    pot = await look(client, as_cook, code="OP-2026-085")
    responses = [
        await look(client, as_cook, code="OP-2026-084"),
        await look(client, as_cook, code="OP-2026-084-99"),
        await look(client, as_cook, code="OP-2026-999-1"),
        await look(client, as_admin_b, code="OP-2026-084-3"),
        await look(client, as_cook),
        await look(client, as_cook, lot_id=str(portioned.id)),
        await look(client, as_cook, code="x", lot_id=str(portioned.id), portion_number=1),
    ]

    assert pot.json()["data"]["label_code"] == "OP-2026-085-1"
    assert [error(r)["code"] for r in responses] == [
        "PORTION_NOT_FOUND", "PORTION_NOT_FOUND", "LOT_NOT_FOUND", "LOT_NOT_FOUND",
        "VALIDATION_ERROR", "VALIDATION_ERROR", "VALIDATION_ERROR",
    ]  # fmt: skip


async def test_a_used_label(client, as_cook, portioned):
    """Case 27."""
    use = await used(client, as_cook, portioned, 3)

    data = (await look(client, as_cook, code="OP-2026-084-3")).json()["data"]

    assert (data["can_use"], data["use_refusal"], data["status"]) == (False, "LABEL_ALREADY_USED", "used")
    assert [(u["id"], u["actor_name"], u["can_return"], u["can_label_leftover"]) for u in data["uses"]] == [
        (use["id"], "Cozinheiro A", True, True)
    ]


async def test_a_whole_lot_shows_no_balance(client, as_cook, as_admin, whole):
    """Case 28 (decision 122)."""
    await used(client, as_cook, whole, quantity="2")

    data = (await look(client, as_cook, code="OP-2026-085")).json()["data"]

    assert (data["quantity"], data["needs_quantity"], data["can_use"], data["portioning"]) == (None, True, True, "whole")
    assert _keys(data) & {"balance", "stored_quantity", "initial_quantity", "lot_balance", "total_value", "unit_cost"} == set()
    assert data["uses"][0]["remaining_quantity"] == "2.000"


async def test_what_each_role_may_return(client, as_cook, as_admin, db_session, portioned):
    """Case 29."""
    fresh, late = await used(client, as_cook, portioned, 1), await used(client, as_cook, portioned, 2)
    await age(db_session, late, 13)
    url = f"/api/v1/inventory/lots/{portioned.id}/label-uses"

    cook = {u["id"]: u for u in (await client.get(url, headers=as_cook)).json()["data"]}
    admin = {u["id"]: u for u in (await client.get(url, headers=as_admin)).json()["data"]}

    assert [(cook[u["id"]]["can_return"], cook[u["id"]]["needs_password"]) for u in (fresh, late)] == [(True, False), (False, False)]
    assert cook[late["id"]]["return_refusal"] == "LABEL_RETURN_EXPIRED"
    assert [(admin[u["id"]]["can_return"], admin[u["id"]]["needs_password"]) for u in (fresh, late)] == [(True, False), (True, True)]


async def test_looking_writes_nothing(client, as_cook, db_session, portioned):
    """Case 30 (decision 141)."""
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    await look(client, as_cook, code="OP-2026-084-3")

    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before


async def test_the_readings_of_a_lot(client, as_cook, as_admin_b, db_engine, portioned):
    """Case 31."""
    uses = [await used(client, as_cook, portioned, number) for number in range(1, 6)]
    await give_back(client, as_cook, uses[0])
    await leftover(client, as_cook, uses[1], "0.2")
    url = f"/api/v1/inventory/lots/{portioned.id}/label-uses"

    page = (await client.get(url, params={"page_size": 2}, headers=as_cook)).json()
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await client.get(url, params={"page_size": 2}, headers=as_cook)
        few = len(statements)
        statements.clear()
        everything = (await client.get(url, headers=as_cook)).json()["data"]
        many = len(statements)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert (page["meta"]["total_items"], [u["id"] for u in page["data"]]) == (5, [uses[4]["id"], uses[3]["id"]])
    by_id = {u["id"]: u for u in everything}
    assert [r["kind"] for r in by_id[uses[0]["id"]]["returns"]] == ["return"]
    assert [(r["kind"], r["quantity"]) for r in by_id[uses[1]["id"]]["returns"]] == [("leftover", "0.200")]
    assert few == many
    assert error(await client.get(url, headers=as_admin_b))["code"] == "LOT_NOT_FOUND"


async def test_the_code_on_the_print(client, as_cook, portioned):
    """Case 32."""
    data = (await client.get(f"/api/v1/inventory/lots/{portioned.id}/labels", headers=as_cook)).json()["data"]

    assert [label["label_code"] for label in data["labels"]][:2] == ["OP-2026-084-1", "OP-2026-084-2"]


async def test_a_reading_inside_an_order(client, as_cook, db_session, count_ctx, portioned, order):
    """Cases 33 and 34."""
    device = uuid.uuid4()
    out = await use_label(
        db_session, count_ctx, LabelUseRequest(lot_id=portioned.id, portion_number=1), reference=order["reference"], device_id=device
    )
    other = await read_in_order(db_session, count_ctx, portioned, 2, order["reference"])
    await give_back(client, as_cook, other)

    movement = await db_session.scalar(
        select(StockMovement).where(StockMovement.reference_id == order["reference"].id, StockMovement.movement_type == "production_use").limit(1)
    )
    uses = (await get_reference_label_uses(db_session, count_ctx, [order["reference"].id]))[order["reference"].id]
    assert (movement.origin, movement.reference_code, movement.device_id) == ("production", "OP-2026-100", str(device))
    assert out.reference is not None and out.reference.code == "OP-2026-100"
    assert [(u.portion_label, u.quantity, u.remaining, u.lot_code) for u in uses] == [
        ("Porção 1 de 10", Decimal(500), Decimal(500), "OP-2026-084"),
        ("Porção 2 de 10", Decimal(500), Decimal(0), "OP-2026-084"),
    ]


async def test_readings_of_orders_of_another_company(db_session, count_ctx, admin_b, company_b, portioned, order):
    """Case 34."""
    await read_in_order(db_session, count_ctx, portioned, 1, order["reference"])
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert await get_reference_label_uses(db_session, other, [order["reference"].id]) == {}


async def test_labels_for_a_count(client, as_cook, db_session, count_ctx, sauce, portioned, whole, make_item, admin_b, company_b):
    """Case 35."""
    empty = await make_item(name="Sem lote", kind="semi_prepared")
    back, again = await used(client, as_cook, portioned, 1), await used(client, as_cook, portioned, 2)
    await give_back(client, as_cook, back)
    await give_back(client, as_cook, again)
    await used(client, as_cook, portioned, 2)
    await used(client, as_cook, whole, quantity="2")

    labels = await get_count_labels(db_session, count_ctx, [sauce.id, empty.id])
    read_again = await resolve_label(db_session, count_ctx, code="OP-2026-084-2")
    by_qr = await resolve_label(db_session, count_ctx, lot_id=portioned.id, portion_number=1)

    assert labels[empty.id] == []
    assert [label.number for label in labels[sauce.id] if label.lot_id == portioned.id] == [1, 3, 4, 5, 6, 7, 8, 9, 10]
    [pot] = [label for label in labels[sauce.id] if label.lot_id == whole.id]
    assert (pot.portioning, pot.lot_balance, pot.label_code) == (PortioningKind.WHOLE, Decimal(3000), "OP-2026-085-1")
    assert (by_qr.returned_by_name, by_qr.quantity) == ("Cozinheiro A", Decimal(500))
    assert (read_again.status, read_again.returned_by_name) == (PortionStatus.USED, None)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    assert await get_count_labels(db_session, other, [sauce.id]) == {sauce.id: []}
    with pytest.raises(AppError):
        await resolve_label(db_session, other, code="OP-2026-084-2")


async def test_expiry_alerts(client, as_cook, db_session, count_ctx, sauce, portioned, order, make_lot, admin_b, company_b):
    """Case 36 (decision 140)."""
    wrong = await read_in_order(db_session, count_ctx, portioned, 1, order["reference"])
    await give_back(client, as_cook, wrong)
    right = await make_lot(sauce, code="OP-2026-101", quantity=1000, portions=(2, "500"), expires_in=24)
    use = (await read(client, as_cook, right, 1, corrects_use_id=wrong["id"])).json()["data"]
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert await list_expiry_alerts(db_session, other) == []
    assert await acknowledge_expiry_alert(db_session, other, uuid.UUID(use["id"])) is False
    assert await acknowledge_expiry_alert(db_session, count_ctx, uuid.UUID(wrong["id"])) is False
    assert [alert.use_id for alert in await list_expiry_alerts(db_session, count_ctx)] == [uuid.UUID(use["id"])]
    assert await acknowledge_expiry_alert(db_session, count_ctx, uuid.UUID(use["id"])) is True
    assert await acknowledge_expiry_alert(db_session, count_ctx, uuid.UUID(use["id"])) is True
    assert await list_expiry_alerts(db_session, count_ctx) == []


def test_the_reference_is_the_order():
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-001")
    assert reference.origin is StockOrigin.PRODUCTION
