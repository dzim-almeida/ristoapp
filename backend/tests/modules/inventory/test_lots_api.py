"""Lot routes (Inventory 17 §4; decisions 43, 49, 58 and 69)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLotAllocation, StockMovement
from tests.modules.inventory.conftest import assert_lot_invariants, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/lots"


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


@pytest.fixture
async def shelf(molho, make_item, make_category, make_lot, add_unlotted):
    """Four lots of two items: valid, expiring (12 h), expired with balance, depleted."""
    caldo_category = await make_category(name="Bases")
    caldo = await make_item(name="Caldo de Frango", kind="semi_prepared", base_unit="ml", unit="l", category=caldo_category)
    valid = await make_lot(molho, code="OP-2026-084", quantity=10000, expires_in=96, portions=(4, "2000"))
    expiring = await make_lot(caldo, code="OP-2026-079", quantity=5000, expires_in=12)
    expired = await make_lot(molho, code="OP-2026-070", quantity=2000, expires_in=-3, produced_ago=80)
    depleted = await make_lot(caldo, code="OP-2026-060", quantity=1000, expires_in=-10, produced_ago=90)
    depleted.balance = Decimal(0)
    await add_unlotted(caldo, 500)
    return {"molho": molho, "caldo": caldo, "valid": valid, "expiring": expiring, "expired": expired, "depleted": depleted}


async def _codes(client, headers, **params) -> list[str]:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return [row["code"] for row in response.json()["data"]]


async def test_list_by_expiry_with_depleted_included(client, as_admin, shelf):
    """Inventory 17 · case 19."""
    assert await _codes(client, as_admin) == ["OP-2026-060", "OP-2026-070", "OP-2026-079", "OP-2026-084"]


@pytest.mark.parametrize(
    ("status", "codes"),
    [
        ("valid", ["OP-2026-084"]),
        ("expiring", ["OP-2026-079"]),
        ("expired", ["OP-2026-070"]),
        ("depleted", ["OP-2026-060"]),
    ],
)
async def test_filter_by_status(client, as_admin, shelf, status, codes):
    """Inventory 17 · case 20."""
    assert await _codes(client, as_admin, status=status) == codes


async def test_filter_by_category_and_item(client, as_admin, shelf):
    """Inventory 17 · case 20."""
    caldo = shelf["caldo"]

    assert await _codes(client, as_admin, item_id=str(shelf["molho"].id)) == ["OP-2026-070", "OP-2026-084"]
    assert await _codes(client, as_admin, category_id=str(caldo.category_id)) == ["OP-2026-060", "OP-2026-079"]


async def test_search_by_name_without_accents_and_by_part_of_the_code(client, as_admin, shelf):
    """Inventory 17 · case 21."""
    assert await _codes(client, as_admin, search="caldo frango") == []  # not contiguous
    assert await _codes(client, as_admin, search="caldo de frango") == ["OP-2026-060", "OP-2026-079"]
    assert await _codes(client, as_admin, search="molho de tomate") == ["OP-2026-070", "OP-2026-084"]
    assert await _codes(client, as_admin, search="op-2026-08") == ["OP-2026-084"]
    assert await _codes(client, as_admin, search="079") == ["OP-2026-079"]


async def test_status_of_each_lot_and_depleted_wins_over_expired(client, as_admin, shelf):
    """Inventory 17 · case 22."""
    response = await client.get(URL, headers=as_admin)

    assert {row["code"]: row["status"] for row in response.json()["data"]} == {
        "OP-2026-084": "valid",
        "OP-2026-079": "expiring",
        "OP-2026-070": "expired",
        "OP-2026-060": "depleted",
    }


async def test_summary_cards(client, as_admin, shelf):
    """Inventory 17 · case 23."""
    response = await client.get(f"{URL}/summary", headers=as_admin)

    assert response.json()["data"] == {
        "valid_count": 2,
        "expiring_count": 1,
        "expired_with_balance_count": 1,
        "unlotted_items_count": 1,  # Caldo has 0.5 L outside the lots
    }


async def test_by_code_finds_the_lot_and_another_company_is_not_found(
    client, as_admin, as_admin_b, shelf
):
    """Inventory 17 · case 24."""
    found = await client.get(f"{URL}/by-code", params={"code": "op-2026-084"}, headers=as_admin)
    other = await client.get(f"{URL}/by-code", params={"code": "OP-2026-084"}, headers=as_admin_b)

    assert found.json()["data"]["id"] == str(shelf["valid"].id)
    assert other.status_code == 404
    assert error(other)["code"] == "LOT_NOT_FOUND"


async def test_detail_with_portions_labels_and_label_count(client, as_admin, shelf):
    """Inventory 17 · case 25."""
    response = await client.get(f"{URL}/{shelf['valid'].id}", headers=as_admin)

    data = response.json()["data"]
    assert [(p["number"], p["kind"], p["label"], p["quantity"], p["status"]) for p in data["portions"]] == [
        (1, "portion", "Porção 1 de 4", "2.000", "stored"),
        (2, "portion", "Porção 2 de 4", "2.000", "stored"),
        (3, "portion", "Porção 3 de 4", "2.000", "stored"),
        (4, "portion", "Porção 4 de 4", "2.000", "stored"),
        (5, "remainder", "Restante", "2.000", "stored"),
    ]
    assert (data["label_count"], data["portioning"], data["portion_quantity"], data["portion_count"]) == (
        5,
        "portions",
        "2.000",
        4,
    )
    assert (data["initial_quantity"], data["balance"], data["item"]["unit"]) == ("10.000", "10.000", "l")
    assert data["conservation_mode"]["name"] == "Refrigerado Lotes"
    assert (data["origin_unlotted"], data["limited_by"], data["limited_by_shorter_expiry"]) == (False, None, False)


async def test_whole_lot_has_one_label(client, as_admin, shelf):
    """Inventory 17 · case 25."""
    data = (await client.get(f"{URL}/{shelf['expiring'].id}", headers=as_admin)).json()["data"]

    assert [(p["label"], p["kind"]) for p in data["portions"]] == [("Lote inteiro", "whole")]
    assert data["label_count"] == 1


async def test_detail_of_another_company_is_not_found(client, as_admin_b, shelf):
    """Inventory 17 · case 26."""
    response = await client.get(f"{URL}/{shelf['valid'].id}", headers=as_admin_b)

    assert response.status_code == 404
    assert error(response)["code"] == "LOT_NOT_FOUND"


async def test_discarding_an_expired_lot(client, as_admin, db_session, shelf):
    """Inventory 17 · case 27."""
    lot = shelf["expired"]

    response = await client.post(f"{URL}/{lot.id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin)

    assert response.status_code == 200
    assert (response.json()["data"]["status"], response.json()["data"]["balance"]) == ("depleted", "0.000")
    waste = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == shelf["molho"].id).order_by(StockMovement.entry_number.desc()).limit(1)
    )
    assert (waste.movement_type, waste.quantity, waste.reason) == ("waste", Decimal("-2000.0000"), "Validade vencida")
    allocations = list(await db_session.scalars(select(StockLotAllocation).where(StockLotAllocation.movement_id == waste.id)))
    assert [(a.lot_id, a.quantity) for a in allocations] == [(lot.id, Decimal("-2000.0000"))]
    await assert_lot_invariants(db_session, shelf["molho"])


async def test_discarding_a_valid_lot_is_refused(client, as_admin, shelf):
    """Inventory 17 · case 28."""
    response = await client.post(f"{URL}/{shelf['expiring'].id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "LOT_NOT_EXPIRED"


async def test_discarding_a_depleted_lot_is_refused(client, as_admin, shelf):
    """Inventory 17 · case 29."""
    response = await client.post(f"{URL}/{shelf['depleted'].id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "LOT_DEPLETED"


async def test_cook_discard_is_refused_in_the_app(client, as_cook, shelf):
    """Inventory 17 · case 30 (decision 69), revised by Inventory 39: the cook only reads in the app."""
    response = await client.post(f"{URL}/{shelf['expired'].id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_discarding_a_lot_of_another_company_is_not_found(client, as_admin_b, shelf):
    """Inventory 17 · case 26 (write)."""
    response = await client.post(f"{URL}/{shelf['expired'].id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin_b)

    assert response.status_code == 404


async def test_no_values_in_reais_in_any_lot_response(client, as_admin, shelf):
    """Inventory 17 · case 31 (PDF §8)."""
    money = {"average_cost", "stock_value", "total_value", "unit_cost", "cost"}
    responses = [
        await client.get(URL, headers=as_admin),
        await client.get(f"{URL}/{shelf['valid'].id}", headers=as_admin),
        await client.get(f"{URL}/summary", headers=as_admin),
    ]

    def keys(value) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {key for child in value.values() for key in keys(child)}
        if isinstance(value, list):
            return {key for child in value for key in keys(child)}
        return set()

    for response in responses:
        assert not keys(response.json()) & money


async def test_deleting_a_mode_used_by_a_lot_is_refused(client, as_admin, shelf, usage_checks):
    """Inventory 17 · case 32."""
    from src.modules.inventory.database.model import StockLot

    lot: StockLot = shelf["valid"]

    response = await client.delete(f"/api/v1/inventory/conservation-modes/{lot.conservation_mode_id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CONSERVATION_MODE_IN_USE"


async def test_unknown_lot_is_not_found(client, as_admin):
    """Inventory 17 §4.3."""
    response = await client.get(f"{URL}/{uuid.uuid4()}", headers=as_admin)

    assert response.status_code == 404


# --- band "2 a 3 dias" of the dashboard (Inventory 37) ----------------------------------------


@pytest.fixture
async def bands(molho, make_lot):
    """Lots at 12 h, 30 h, 40 h and 10 days, and one expired: the clock is the real one, and
    40 h is at most the local day today + 2 whatever the hour."""
    await make_lot(molho, code="OP-2026-101", quantity=1000, expires_in=12)
    await make_lot(molho, code="OP-2026-102", quantity=1000, expires_in=30)
    await make_lot(molho, code="OP-2026-103", quantity=1000, expires_in=40)
    await make_lot(molho, code="OP-2026-104", quantity=1000, expires_in=240)
    await make_lot(molho, code="OP-2026-105", quantity=1000, expires_in=-2, produced_ago=80)


async def test_in_2_to_3_days_matches_the_dashboard_count(client, as_admin, bands, db_session, count_ctx):
    """Inventory 37 · case 28."""
    from src.modules.inventory import public as inventory

    response = await client.get(URL, params={"status": "in_2_to_3_days"}, headers=as_admin)
    risks = await inventory.get_expiry_risks(db_session, count_ctx)

    assert [row["code"] for row in response.json()["data"]] == ["OP-2026-102", "OP-2026-103"]
    assert response.json()["meta"]["total_items"] == risks.in_2_to_3_days


async def test_lots_of_the_band_keep_the_valid_status(client, as_admin, bands):
    """Inventory 37 · case 29."""
    response = await client.get(URL, params={"status": "in_2_to_3_days"}, headers=as_admin)

    assert {row["status"] for row in response.json()["data"]} == {"valid"}


async def test_old_statuses_unchanged_and_unknown_refused(client, as_admin, bands):
    """Inventory 37 · case 30."""
    assert await _codes(client, as_admin, status="valid") == ["OP-2026-102", "OP-2026-103", "OP-2026-104"]
    assert await _codes(client, as_admin, status="expiring") == ["OP-2026-101"]
    assert await _codes(client, as_admin, status="expired") == ["OP-2026-105"]
    assert await _codes(client, as_admin, status="depleted") == []
    response = await client.get(URL, params={"status": "soon"}, headers=as_admin)
    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
