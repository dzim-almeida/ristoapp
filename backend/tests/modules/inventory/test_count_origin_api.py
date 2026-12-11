"""Count and label lines in the routes (Inventory 28 §10, cases 52 to 56)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory.database.model import StockLotAllocation
from src.modules.inventory.public import reverse_stock_count
from tests.modules.inventory.conftest import ADMIN_PASSWORD, error
from tests.modules.inventory.test_count_ledger_public import MARKER, line, post, reference, rice  # noqa: F401

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


async def _history(client, headers, **params) -> list[dict]:
    response = await client.get(URL, params=params | {"page_size": 100}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def _summary(client, headers) -> dict:
    now = datetime.now(UTC)
    params = {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}
    return (await client.get(f"{URL}/summary", params=params, headers=headers)).json()["data"]


async def test_the_history(client, as_admin, db_session, count_ctx, rice):
    """Case 52."""
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-3000"), ref=ref)

    [row] = await _history(client, as_admin, origin="stock_count")

    assert (row["movement_type"], row["is_reversible"]) == ("count_consumption", False)
    assert row["reference"] == {"id": str(ref.id), "code": "CT-0001"}
    assert len(await _history(client, as_admin, movement_type="count_consumption")) == 1
    for movement_type in ("count_surplus", "label_use", "label_return"):
        assert await _history(client, as_admin, movement_type=movement_type) == []


async def test_a_count_line_is_not_reversed_by_hand(client, admin_password, db_session, count_ctx, rice):
    """Case 53."""
    posting = await post(db_session, count_ctx, line(rice, "-3000"))

    response = await client.post(
        f"{URL}/{posting.lines[0].movement_id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Contagem errada"},
        headers=admin_password["headers"],
    )

    assert (response.status_code, error(response)["code"]) == (409, "COUNT_MOVEMENT_NOT_REVERSIBLE")


async def test_the_cards(client, as_admin, db_session, count_ctx, rice, make_item, with_cost):
    """Case 54. Revised by F18 (2026-12-04): the reversed count counts once in "Estornos", not per line."""
    beans = await make_item(name="Feijão")
    await with_cost(beans, 1000, "0.02")
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-3000"), line(beans, "500"), ref=ref)

    counted = await _summary(client, as_admin)
    await reverse_stock_count(db_session, count_ctx, ref, reason="Contagem errada", previous_counted_at={rice.id: None, beans.id: None})
    reversed_ = await _summary(client, as_admin)

    assert counted["production_use_value"] == "50.00"
    assert counted["reversals_count"] == 0
    assert (reversed_["production_use_value"], reversed_["reversals_count"]) == ("0.00", 1)


async def test_the_history_of_a_lot(client, as_admin, db_session, make_item, make_lot, add_movement):
    """Case 55."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000)
    count = {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-0001"}
    for movement_type, quantity, fields in (
        ("count_consumption", -500, count), ("count_surplus", 200, count), ("label_use", -300, {}), ("label_return", 100, {}),
    ):  # fmt: skip
        movement = await add_movement(
            sauce, movement_type=movement_type, quantity=str(quantity), total_value=Decimal(quantity) / 100, **fields
        )
        db_session.add(
            StockLotAllocation(company_id=sauce.company_id, movement_id=movement.id, lot_id=lot.id, quantity=Decimal(quantity))
        )
    await db_session.flush()

    rows = (await client.get(f"/api/v1/inventory/lots/{lot.id}/movements", headers=as_admin)).json()["data"]

    assert [row["label"] for row in rows] == [
        "Devolução", "Leitura de etiqueta", "Devolução pela contagem", "Saída sem leitura", "Entrada de produção",
    ]  # fmt: skip


async def test_the_last_count_of_an_item(client, as_admin, as_cook, db_session, count_ctx, rice):
    """Case 56."""
    url = f"/api/v1/inventory/items/{rice.id}"
    before = (await client.get(url, headers=as_admin)).json()["data"]
    await post(db_session, count_ctx, line(rice, "-1000"))

    for headers in (as_admin,):  # the cook sees no stock figure (Inventory 33)
        detail = (await client.get(url, headers=headers)).json()["data"]
        [listed] = (await client.get("/api/v1/inventory/items", headers=headers)).json()["data"]
        assert datetime.fromisoformat(detail["last_counted_at"]) == datetime.fromisoformat(listed["last_counted_at"]) == MARKER
    assert before["last_counted_at"] is None
