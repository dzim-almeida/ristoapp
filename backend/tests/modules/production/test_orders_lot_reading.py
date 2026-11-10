"""Separation, lot and consumed lots in the order reads (Production 07 · cases 27 to 33; V3, V6)."""

import pytest
from sqlalchemy import update

from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio


async def _list(client, headers) -> dict[str, dict]:
    return {row["code"]: row for row in (await client.get(ORDERS_URL, headers=headers)).json()["data"]}


async def test_list_separation_status(client, as_admin, open_order, risoto, separate_for):
    """Production 07 · case 27: covered, short and without semi-prepared items."""
    covered = await open_order(risoto["risoto"], "2")  # 1 L of Caldo
    short = await open_order(risoto["risoto"], "6")  # 3 L of Caldo
    raw_only = await open_order(risoto["molho"], "3")
    await separate_for(lot=risoto["later"], quantity="1.5")

    rows = await _list(client, as_admin)

    assert rows[covered["code"]]["separation_status"] == "separated"
    assert rows[short["code"]]["separation_status"] == "missing"
    assert rows[raw_only["code"]]["separation_status"] is None


async def test_list_brings_the_lot_of_a_completed_order(client, as_admin, open_order, kitchen):
    """Production 07 · case 28."""
    order = await open_order(kitchen["molho"], "3")
    await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "3"}, headers=as_admin)

    row = (await _list(client, as_admin))[order["code"]]

    assert (row["lot"]["code"], row["lot"]["item_name"], row["separation_status"]) == (
        order["code"],
        "Molho de Tomate Rústico",
        None,
    )


async def test_pending_detail_with_coverage_suggestion_and_planned_lots(client, as_admin, open_order, risoto, separate_for):
    """Production 07 · case 29: 1 L needed, 0.3 L "Sem lote" and 1.5 L of OP-051 separated."""
    order = await open_order(risoto["risoto"], "2")
    await separate_for(item=risoto["caldo"], quantity="0.3")
    await separate_for(lot=risoto["later"], quantity="1.5")

    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]

    caldo = next(row for row in detail["items"] if row["item"]["name"] == "Caldo de Frango")
    assert (caldo["separated_quantity"], caldo["missing_quantity"]) == ("1.800", "0.000")
    assert caldo["suggested_lot"]["code"] == "OP-2026-050"  # first stored valid lot by PVPS
    assert [(p["lot"] and p["lot"]["code"], p["quantity"]) for p in caldo["planned_lots"]] == [
        (None, "0.300"),
        ("OP-2026-051", "0.700"),
    ]
    tomate = next(row for row in detail["items"] if row["item"]["name"] == "Tomate Italiano")
    assert (tomate["separated_quantity"], tomate["suggested_lot"], tomate["planned_lots"]) == (None, None, [])
    assert detail["separation_status"] == "separated"


async def test_completed_detail_with_the_consumed_lots(client, as_admin, open_order, risoto, separate_for):
    """Production 07 · case 30."""
    await separate_for(item=risoto["caldo"], quantity="0.4")
    await separate_for(lot=risoto["soon"], quantity="0.6")
    order = await open_order(risoto["risoto"], "2")
    await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "2"}, headers=as_admin)

    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]

    caldo = next(row for row in detail["items"] if row["item"]["name"] == "Caldo de Frango")
    assert [(c["lot"] and c["lot"]["code"], c["quantity"]) for c in caldo["consumed_lots"]] == [
        (None, "0.400"),
        ("OP-2026-050", "0.600"),
    ]
    tomate = next(row for row in detail["items"] if row["item"]["name"] == "Tomate Italiano")
    assert tomate["consumed_lots"] == []
    assert caldo["separated_quantity"] is None


async def test_detail_brings_the_copied_shelf_lives_and_the_lot(client, as_admin, open_order, risoto, separate_for):
    """Production 07 · case 31."""
    await separate_for(lot=risoto["later"], quantity="1")
    order = await open_order(risoto["risoto"], "2")
    await client.post(
        f"{ORDERS_URL}/{order['id']}/completion",
        json={"actual_quantity": "2", "portioning": {"kind": "portions", "portion_quantity": "500", "portion_unit": "g", "portion_count": 4}},
        headers=as_admin,
    )

    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]

    assert [(s["name"], s["shelf_life"]["value"], s["shelf_life"]["unit"]) for s in detail["shelf_lives"]] == [
        ("Refrigerado Risoto", 3, "days"),
        ("Congelado", 30, "days"),
    ]
    assert (detail["lot"]["code"], detail["lot"]["label_count"], detail["lot"]["balance"]) == (order["code"], 4, "2.000")


async def test_an_order_completed_before_the_lots_has_no_lot(db_session, client, as_admin, open_order, kitchen):
    """Production 07 · case 32 (D3)."""
    order = await open_order(kitchen["molho"], "3")
    await db_session.execute(
        update(ProductionOrder)
        .where(ProductionOrder.code_number == int(order["code"][-3:]))
        .values(status="cancelled", cancel_kind="unused", justification="Cancelada antes dos lotes", closed_at=ProductionOrder.created_at)
    )

    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin))

    assert detail.status_code == 200
    assert detail.json()["data"]["lot"] is None
    assert (await _list(client, as_admin))[order["code"]]["lot"] is None


async def test_cook_reads_everything_without_values(client, as_cook, open_order, risoto, separate_for):
    """Production 07 · case 33."""
    order = await open_order(risoto["risoto"], "2")
    await separate_for(lot=risoto["later"], quantity="1")

    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_cook)).json()["data"]

    assert detail["real_cost"] is None
    caldo = next(row for row in detail["items"] if row["item"]["name"] == "Caldo de Frango")
    assert (caldo["separated_quantity"], caldo["posted_total_value"]) == ("1.000", None)
