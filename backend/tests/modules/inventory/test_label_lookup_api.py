"""Looking a label up, the readings of a lot and the contract (Inventory 30 §10, cases 25 to 35; Inventory 38 revised them, case 36 left with the correction)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import event, func, select

from src.core.errors import AppError
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLabelUse, StockMovement
from src.modules.inventory.public import (
    LabelUseRequest,
    PortioningKind,
    PortionStatus,
    StockOrigin,
    StockReference,
    get_count_labels,
    resolve_label,
    use_label,
)
from tests.modules.inventory.conftest import error
from tests.modules.inventory.label_helpers import (
    legacy_return,
    order,  # noqa: F401
    read_in_order,
    used,
)
from tests.modules.inventory.test_label_use_api import (
    portioned,  # noqa: F401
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


async def test_by_code_and_by_qr(client, as_admin, as_cook, portioned):
    """Case 25. The typed code is the admin's (decision 168); the cook reads by what the QR carries."""
    answers = [
        (await look(client, as_admin, code="OP-2026-084-3")).json()["data"],
        (await look(client, as_admin, code=" op-2026-084-3 ")).json()["data"],
        (await look(client, as_cook, lot_id=str(portioned.id), portion_number=3)).json()["data"],
    ]

    assert answers[0] == answers[1] == answers[2]
    assert (answers[0]["label_code"], answers[0]["portion_label"], answers[0]["quantity"]) == ("OP-2026-084-3", "Porção 3 de 10", "0.500")
    assert (answers[0]["can_use"], answers[0]["status"]) == (True, "stored")
    assert "needs_quantity" not in answers[0]


async def test_codes_of_lots(client, as_admin, as_admin_b, portioned, whole):
    """Case 26 (the typed code is the admin's, decision 168)."""
    pot = await look(client, as_admin, code="OP-2026-085")
    responses = [
        await look(client, as_admin, code="OP-2026-084"),
        await look(client, as_admin, code="OP-2026-084-99"),
        await look(client, as_admin, code="OP-2026-999-1"),
        await look(client, as_admin_b, code="OP-2026-084-3"),
        await look(client, as_admin),
        await look(client, as_admin, lot_id=str(portioned.id)),
        await look(client, as_admin, code="x", lot_id=str(portioned.id), portion_number=1),
    ]

    assert pot.json()["data"]["label_code"] == "OP-2026-085-1"
    assert [error(r)["code"] for r in responses] == [
        "PORTION_NOT_FOUND", "PORTION_NOT_FOUND", "LOT_NOT_FOUND", "LOT_NOT_FOUND",
        "VALIDATION_ERROR", "VALIDATION_ERROR", "VALIDATION_ERROR",
    ]  # fmt: skip


async def test_a_used_label(client, as_cook, as_admin, portioned):
    """Case 27."""
    use = await used(client, as_admin, portioned, 3)

    data = (await look(client, as_cook, lot_id=str(portioned.id), portion_number=3)).json()["data"]

    assert (data["can_use"], data["use_refusal"], data["status"]) == (False, "LABEL_ALREADY_USED", "used")
    assert [(u["id"], u["actor_name"], u["reversed"], u["can_reverse"]) for u in data["uses"]] == [
        (use["id"], "Admin A", False, False)  # the cook looking cannot reverse
    ]


async def test_a_whole_lot_shows_no_balance(client, as_cook, as_admin, whole):
    """Case 28 (decision 122)."""
    data = (await look(client, as_cook, lot_id=str(whole.id), portion_number=1)).json()["data"]

    assert (data["quantity"], data["can_use"], data["portioning"]) == (None, True, "whole")
    assert _keys(data) & {"balance", "stored_quantity", "initial_quantity", "lot_balance", "total_value", "unit_cost"} == set()


async def test_what_each_role_may_reverse(client, as_cook, as_admin, as_stockist, portioned):
    """Case 29 (Inventory 38; decision 152): only the admin reverses."""
    reading = await used(client, as_admin, portioned, 1)
    url = f"/api/v1/inventory/lots/{portioned.id}/label-uses"

    by_role = {
        name: {u["id"]: u for u in (await client.get(url, headers=headers)).json()["data"]}[reading["id"]]
        for name, headers in (("admin", as_admin), ("stockist", as_stockist), ("cook", as_cook))
    }

    assert {name: (u["can_reverse"], u["reversal_refusal"], u["reversed"]) for name, u in by_role.items()} == {
        "admin": (True, None, False), "stockist": (False, None, False), "cook": (False, None, False),
    }  # fmt: skip


async def test_looking_writes_nothing(client, as_admin, db_session, portioned):
    """Case 30 (decision 141)."""
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    await look(client, as_admin, code="OP-2026-084-3")

    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before


async def test_the_readings_of_a_lot(client, as_cook, as_admin, as_admin_b, db_engine, db_session, portioned):
    """Case 31."""
    uses = [await used(client, as_admin, portioned, number) for number in range(1, 6)]
    await legacy_return(db_session, uses[0])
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
    assert few == many
    assert error(await client.get(url, headers=as_admin_b))["code"] == "LOT_NOT_FOUND"


async def test_the_code_on_the_print(client, as_cook, portioned):
    """Case 32."""
    data = (await client.get(f"/api/v1/inventory/lots/{portioned.id}/labels", headers=as_cook)).json()["data"]

    assert [label["label_code"] for label in data["labels"]][:2] == ["OP-2026-084-1", "OP-2026-084-2"]


async def test_a_reading_is_never_inside_an_order(db_session, count_ctx, portioned, order):
    """Cases 33 and 34 (revised by Production 22; decision 157): `use_label` takes no reference and writes a
    `label_use`; the old readings made in an order keep their reference in the history."""
    device = uuid.uuid4()
    out = await use_label(db_session, count_ctx, LabelUseRequest(lot_id=portioned.id, portion_number=1), device_id=device)
    old = await read_in_order(db_session, count_ctx, portioned, 2, order["reference"])

    stored = await db_session.get(StockLabelUse, out.id)
    movement = await db_session.get(StockMovement, stored.movement_id)
    assert (movement.movement_type, movement.origin, movement.reference_id, movement.device_id) == ("label_use", None, None, str(device))
    assert out.reference is None
    kept = await db_session.get(StockLabelUse, uuid.UUID(old["id"]))
    assert (kept.reference_id, kept.reference_code) == (order["reference"].id, "OP-2026-100")


async def test_labels_for_a_count(client, as_admin, db_session, count_ctx, sauce, portioned, whole, make_item, admin_b, company_b):
    """Case 35."""
    empty = await make_item(name="Sem lote", kind="semi_prepared")
    back, again = await used(client, as_admin, portioned, 1), await used(client, as_admin, portioned, 2)
    await legacy_return(db_session, back)
    await legacy_return(db_session, again)
    await used(client, as_admin, portioned, 2)

    labels = await get_count_labels(db_session, count_ctx, [sauce.id, empty.id])
    read_again = await resolve_label(db_session, count_ctx, code="OP-2026-084-2")
    by_qr = await resolve_label(db_session, count_ctx, lot_id=portioned.id, portion_number=1)

    assert labels[empty.id] == []
    assert [label.number for label in labels[sauce.id] if label.lot_id == portioned.id] == [1, 3, 4, 5, 6, 7, 8, 9, 10]
    [pot] = [label for label in labels[sauce.id] if label.lot_id == whole.id]
    assert (pot.portioning, pot.lot_balance, pot.label_code) == (PortioningKind.WHOLE, Decimal(5000), "OP-2026-085-1")
    assert (by_qr.returned_by_name, by_qr.quantity) == ("Cozinheiro A", Decimal(500))
    assert (read_again.status, read_again.returned_by_name) == (PortionStatus.USED, None)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    assert await get_count_labels(db_session, other, [sauce.id]) == {sauce.id: []}
    with pytest.raises(AppError):
        await resolve_label(db_session, other, code="OP-2026-084-2")


def test_the_reference_is_the_order():
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-001")
    assert reference.origin is StockOrigin.PRODUCTION


async def test_typed_label_code_is_the_admins(client, as_admin, as_stockist, as_cook, portioned):
    """Decision 168 (Inventory 42, Revision 3): only the admin types a label code, checked on the server.
    The stockist and the cook get 403 and nothing of the label; the reading by QR stays open to every role."""
    typed = {"code": "OP-2026-084-3"}
    by_qr = {"lot_id": str(portioned.id), "portion_number": 3}

    for name, headers in (("stockist", as_stockist), ("cook", as_cook)):
        refused = await look(client, headers, **typed)
        assert (refused.status_code, error(refused)["code"]) == (403, "FORBIDDEN_ROLE"), name
        assert "OP-2026-084" not in refused.text, name  # nothing of the label leaks
        assert (await look(client, headers, **by_qr)).status_code == 200, name

    admin = await look(client, as_admin, **typed)
    assert admin.status_code == 200, admin.text
    assert admin.json()["data"]["label_code"] == "OP-2026-084-3"


async def test_typed_lot_code_is_the_admins(client, as_admin, as_stockist, as_cook, portioned):
    """Decision 168 (Inventory 42, Revision 3): GET /inventory/lots/by-code is the typed lot code, so it is the admin's too."""
    url = "/api/v1/inventory/lots/by-code"

    for name, headers in (("stockist", as_stockist), ("cook", as_cook)):
        refused = await client.get(url, params={"code": "OP-2026-084"}, headers=headers)
        assert (refused.status_code, error(refused)["code"]) == (403, "FORBIDDEN_ROLE"), name
        assert "OP-2026-084" not in refused.text, name

    admin = await client.get(url, params={"code": "OP-2026-084"}, headers=as_admin)
    assert admin.status_code == 200, admin.text
    assert admin.json()["data"]["code"] == "OP-2026-084"
    assert admin.json()["data"]["id"] == str(portioned.id)

    anonymous = await client.get(url, params={"code": "OP-2026-084"}, headers={})
    assert anonymous.status_code == 401
