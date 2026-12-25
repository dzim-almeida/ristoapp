"""Reads that meet a cost adjustment (Inventory 60 §10, cases 16 to 20; case 21 is in
tests/modules/stock_count/test_write_off_api/test_write_off_cost_adjustment.py, next to the count fixtures)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory import public
from src.modules.inventory.database import repository
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, error
from tests.modules.recipes.conftest import ctx, security_ctx  # noqa: F401

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"
REASON = "Preço da nota digitado errado"


@pytest.fixture
async def beans(make_item, with_cost):
    """10 kg at R$ 50.00/kg (R$ 500.00)."""
    item = await make_item(name="Feijão")
    await with_cost(item, 10000, "0.05")
    return item


async def _adjust(client, headers, item, unit_cost: str) -> None:
    response = await client.post(
        f"{ITEMS_URL}/{item.id}/cost-adjustment", json={"unit_cost": unit_cost, "reason": REASON}, headers=headers
    )
    assert response.status_code == 200, response.text


def _today() -> dict[str, str]:
    now = datetime.now(UTC)
    return {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}


async def test_the_history_filters_and_shows_the_adjustment(client, as_admin, beans):
    """Case 16: cost per unit and the difference; quantity zero; not reversible."""
    await _adjust(client, as_admin, beans, "40.00")

    response = await client.get(MOVEMENTS_URL, params={"movement_type": "cost_adjustment"}, headers=as_admin)

    assert response.status_code == 200, response.text
    [line] = response.json()["data"]
    assert (line["movement_type"], line["quantity"], line["quantity_unit"], line["stock_quantity"]) == (
        "cost_adjustment", "0.000", "kg", "0.000"
    )
    assert (line["unit_cost"], line["total_value"], line["balance_after"]) == ("40.0000", "-100.00", "10.000")
    assert (line["reason"], line["is_reversible"], line["origin"]) == (REASON, False, None)


async def test_an_adjustment_is_not_reversible(client, admin_password, beans):
    """Case 17."""
    headers = admin_password["headers"]
    await _adjust(client, headers, beans, "40.00")
    [line] = (await client.get(MOVEMENTS_URL, params={"movement_type": "cost_adjustment"}, headers=headers)).json()["data"]

    response = await client.post(
        f"{MOVEMENTS_URL}/{line['id']}/reversal", json={"password": ADMIN_PASSWORD, "reason": "Quero desfazer"}, headers=headers
    )

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_NOT_REVERSIBLE")


async def test_the_summary_cards_do_not_change(client, as_admin, beans):
    """Case 18."""
    before = (await client.get(f"{MOVEMENTS_URL}/summary", params=_today(), headers=as_admin)).json()["data"]
    await _adjust(client, as_admin, beans, "40.00")

    after = (await client.get(f"{MOVEMENTS_URL}/summary", params=_today(), headers=as_admin)).json()["data"]

    assert after == before


async def test_the_last_purchase_cost_does_not_change(client, as_admin, beans):
    """Case 19 (D3)."""
    await _adjust(client, as_admin, beans, "40.00")

    data = (await client.get(f"{ITEMS_URL}/{beans.id}", headers=as_admin)).json()["data"]

    assert (data["last_purchase_cost"], data["average_cost"]) == ("50.0000", "40.0000")


async def test_the_marker_keeps_its_entry_and_takes_the_new_cost(client, as_admin, db_session, ctx, beans):
    """Case 20: same entry_number, new average; no line after the marker."""
    before = (await public.get_stock_markers(db_session, ctx, [beans.id]))[beans.id]
    await _adjust(client, as_admin, beans, "40.00")

    after = (await public.get_stock_markers(db_session, ctx, [beans.id]))[beans.id]
    lines = await public.get_lines_since(db_session, ctx, {beans.id: before.entry_number})

    assert after.entry_number == before.entry_number
    assert (after.balance, after.average_cost) == (Decimal(10000), Decimal("0.04"))
    assert lines == {beans.id: []}


async def test_a_line_after_the_adjustment_moves_the_marker(client, as_admin, db_session, ctx, beans, add_movement):
    """Case 20, the other side: an outgoing line after an adjustment is seen, and the adjustment is not."""
    before = (await public.get_stock_markers(db_session, ctx, [beans.id]))[beans.id]
    await _adjust(client, as_admin, beans, "40.00")
    out = await add_movement(beans, movement_type="stock_adjustment", reason="Conferência", quantity="-500", input_unit="g")

    after = (await repository.get_latest_markers(db_session, company_id=beans.company_id, item_ids=[beans.id]))[beans.id]
    lines = await public.get_lines_since(db_session, ctx, {beans.id: before.entry_number})

    assert after[0] == out.entry_number
    assert [line.movement_type for line in lines[beans.id]] == ["stock_adjustment"]
