"""Reservations seen by the inventory routes (Inventory 14 §10, cases 12 to 18)."""

from datetime import UTC, datetime, timedelta

import pytest

from tests.modules.inventory.conftest import ITEMS_URL, TO_UNITS, error

pytestmark = pytest.mark.anyio


@pytest.fixture
async def tomate(make_item, add_balance):
    """Tomate (base g, shown in kg) with 50 kg at R$ 0.01/g."""
    item = await make_item(name="Tomate")
    await add_balance(item, 50000)
    return item


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_item_out_shows_reserved_free_and_the_active_reservations(
    client, headers_of, tomate, make_reservation, role
):
    """Case 12."""
    opened = datetime.now(UTC) - timedelta(hours=2)
    first = await make_reservation(tomate, quantity="45000", code="OP-2026-001", created_at=opened)
    second = await make_reservation(
        tomate, quantity="3000", code="OP-2026-002", created_at=opened + timedelta(hours=1)
    )
    await make_reservation(tomate, quantity="1000", code="OP-2026-003", status="released")

    response = await client.get(f"{ITEMS_URL}/{tomate.id}", headers=headers_of[role])

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["reserved_quantity"], data["free_quantity"]) == ("48.000", "2.000")
    assert [
        (row["origin"], row["reference_id"], row["reference_code"], row["quantity"]) for row in data["reservations"]
    ] == [
        ("production", str(first.reference_id), "OP-2026-001", "45.000"),
        ("production", str(second.reference_id), "OP-2026-002", "3.000"),
    ]
    assert all(row["created_at"] for row in data["reservations"])


async def test_free_quantity_stops_at_zero(client, as_admin, make_item, add_balance, make_reservation):
    """Case 13: a loss took the balance below the reservation."""
    item = await make_item(name="Tomate")
    await add_balance(item, 40000)
    await make_reservation(item, quantity="45000")

    data = (await client.get(f"{ITEMS_URL}/{item.id}", headers=as_admin)).json()["data"]

    assert (data["free_quantity"], data["reserved_quantity"]) == ("0.000", "45.000")


async def test_an_item_with_a_reservation_is_no_longer_newly_created(client, as_admin, tomate, make_reservation):
    """Case 17: only the initial balance, plus one released reservation."""
    await make_reservation(tomate, quantity="1000", status="released")

    item = (await client.get(f"{ITEMS_URL}/{tomate.id}", headers=as_admin)).json()["data"]
    change = await client.post(f"{ITEMS_URL}/{tomate.id}/base-unit-change", json=TO_UNITS, headers=as_admin)
    deletion = await client.delete(f"{ITEMS_URL}/{tomate.id}", headers=as_admin)

    assert item["is_newly_created"] is False
    assert (change.status_code, error(change)["code"]) == (409, "ITEM_NOT_NEWLY_CREATED")
    assert (deletion.status_code, error(deletion)["code"]) == (409, "ITEM_NOT_NEWLY_CREATED")


async def test_reservations_of_another_company_never_count(
    client, as_admin, tomate, company_b, make_item, make_category, add_balance, make_reservation
):
    """Case 18."""
    item_b = await make_item(company_b, await make_category(company_b, name="Carnes"))
    await add_balance(item_b, 1000)
    await make_reservation(item_b, quantity="1000")

    data = (await client.get(f"{ITEMS_URL}/{tomate.id}", headers=as_admin)).json()["data"]

    assert (data["reserved_quantity"], data["reservations"]) == ("0.000", [])
