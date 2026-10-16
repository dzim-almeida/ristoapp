"""POST /api/v1/inventory/items/{item_id}/base-unit-change (Inventory 04 §4.5 and §6.4)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import InventoryItemPackage, StockMovement
from tests.modules.inventory.conftest import TO_UNITS, error, package_id

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"

TO_MILLILITERS = {
    "unit": "ml",
    "min_stock": "1000",
    "max_stock": "9000",
    "packages": [{"name": "Garrafa", "factor": {"quantity": "900", "unit": "ml"}}],
    "initial_stock": {"quantity": "3", "package_index": 0},
    "initial_cost": {"total_value": "30.00"},
}


def _change(client, item_id, body, headers):
    return client.post(f"{URL}/{item_id}/base-unit-change", json=body, headers=headers)


async def _ledger(db_session, item_id) -> list[StockMovement]:
    rows = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == uuid.UUID(str(item_id))).order_by(StockMovement.entry_number)
    )
    return list(rows)


async def test_change_to_units(client, as_admin, created_item):
    """Inventory 04 · case 23."""
    response = await _change(client, created_item["id"], TO_UNITS, as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["unit"], data["base_unit"], data["stock"]) == ("un", "un", "24.000")
    assert (data["average_cost"], data["stock_value"], data["is_newly_created"]) == ("4.0000", "96.00", True)
    assert (data["min_stock"], data["max_stock"]) == ("10.000", "60.000")
    packages = {(p["name"], p["is_active"]) for p in data["packages"]}
    assert packages == {("Caixa", True), ("Lata", False)}
    new_box = next(p for p in data["packages"] if p["name"] == "Caixa")
    assert new_box["id"] != package_id(created_item, "Caixa")
    assert new_box["factor"] == "12.0000"


async def test_change_keeps_the_original_line_and_writes_a_reversal(client, as_admin, created_item, db_session):
    """Inventory 04 · case 24."""
    response = await _change(client, created_item["id"], TO_UNITS, as_admin)

    original, reversal, new_balance = await _ledger(db_session, created_item["id"])
    lata = package_id(created_item, "Lata")
    assert (original.movement_type, str(original.quantity), str(original.package_id)) == (
        "initial_balance",
        "12000.0000",
        lata,
    )
    assert reversal.movement_type == "reversal"
    assert reversal.reversal_of_id == original.id
    assert (str(reversal.quantity), str(reversal.total_value), str(reversal.input_quantity)) == (
        "-12000.0000",
        "-129.00",
        "-10.000",
    )
    assert (str(reversal.package_id), str(reversal.applied_factor), reversal.average_cost_after) == (
        lata,
        "1200.0000",
        None,
    )
    assert str(reversal.unit_cost) == "0.01075000"
    assert (new_balance.movement_type, str(new_balance.quantity), str(new_balance.total_value)) == (
        "initial_balance",
        "24.0000",
        "96.00",
    )
    new_box = next(p for p in response.json()["data"]["packages"] if p["name"] == "Caixa")
    assert str(new_balance.package_id) == new_box["id"]


async def test_change_audits_item_and_packages(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 25."""
    # created_at ties inside the test transaction: tell the new rows apart by id
    before = {row.id for row in await audit_rows(company_a)}

    await _change(client, created_item["id"], TO_UNITS, as_admin)

    rows = [row for row in await audit_rows(company_a) if row.id not in before]
    assert sorted((row.entity_type, row.action, row.entity_name) for row in rows) == [
        ("item", "update", "Milho em conserva"),
        ("package", "create", "Caixa"),
        ("package", "deactivate", "Lata"),
        ("package", "delete", "Caixa"),
    ]
    assert {str(row.item_id) for row in rows} == {created_item["id"]}
    item_row = next(row for row in rows if row.entity_type == "item")
    assert item_row.changes == {
        "base_unit": {"from": "g", "to": "un"},
        "max_stock": {"from": "30000.0000", "to": "60.0000"},
        "min_stock": {"from": "5000.0000", "to": "10.0000"},
        "unit": {"from": "kg", "to": "un"},
    }


async def test_second_change_reverses_the_current_balance(client, as_admin, created_item, db_session):
    """Inventory 04 · case 26."""
    await _change(client, created_item["id"], TO_UNITS, as_admin)

    response = await _change(client, created_item["id"], TO_MILLILITERS, as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["base_unit"], data["stock"], data["average_cost"], data["stock_value"]) == (
        "ml",
        "2700.000",
        "0.0111",
        "30.00",
    )
    ledger = await _ledger(db_session, created_item["id"])
    assert [line.movement_type for line in ledger] == [
        "initial_balance", "reversal", "initial_balance", "reversal", "initial_balance",
    ]  # fmt: skip
    assert ledger[3].reversal_of_id == ledger[2].id
    assert sum(line.quantity for line in ledger) == Decimal("2700")


async def test_change_without_new_stock(client, as_admin, created_item, db_session):
    """Inventory 04 · case 27."""
    body = TO_UNITS | {"initial_stock": {"quantity": "0", "unit": "un"}}
    del body["initial_cost"]

    response = await _change(client, created_item["id"], body, as_admin)

    data = response.json()["data"]
    assert (data["stock"], data["average_cost"], data["stock_value"]) == ("0.000", None, "0.00")
    assert [line.movement_type for line in await _ledger(db_session, created_item["id"])] == [
        "initial_balance",
        "reversal",
    ]


async def test_change_of_an_item_without_movements(client, as_admin, make_item, db_session):
    """Inventory 04 · case 28."""
    item = await make_item()

    response = await _change(client, item.id, TO_UNITS, as_admin)

    assert response.status_code == 200
    assert [line.movement_type for line in await _ledger(db_session, item.id)] == ["initial_balance"]


async def test_change_refused_after_a_purchase(client, as_admin, make_item, add_movement, db_session):
    """Inventory 04 · case 29."""
    item = await make_item()
    await add_movement(item, movement_type="purchase", total_value=Decimal("10.00"), unit_cost=Decimal("0.01"))

    response = await _change(client, item.id, TO_UNITS, as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_NOT_NEWLY_CREATED")
    assert error(response)["message"] == "Este insumo já tem movimentações. Ele só pode ser inativado."
    await db_session.refresh(item)
    assert item.base_unit == "g"
    assert len(await _ledger(db_session, item.id)) == 1


async def test_change_refused_for_an_inactive_item(client, as_admin, make_item):
    """Inventory 04 · case 30."""
    item = await make_item(is_active=False)

    response = await _change(client, item.id, TO_UNITS, as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_INACTIVE")


async def test_change_to_the_same_quantity_is_refused(client, as_admin, created_item):
    """Inventory 04 · case 31."""
    body = TO_UNITS | {"unit": "g", "packages": [], "initial_stock": {"quantity": "100", "unit": "g"}}

    response = await _change(client, created_item["id"], body, as_admin)

    assert error(response) | {"details": []} == {
        "code": "UNIT_NOT_ALLOWED",
        "message": "A unidade nova é da mesma grandeza. Use a edição do insumo.",
        "field": "unit",
        "details": [],
    }


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"packages": [{"name": "Caixa", "factor": {"quantity": "5", "unit": "kg"}}]}, "UNIT_NOT_ALLOWED"),
        ({"initial_cost": None}, "INITIAL_COST_REQUIRED"),
    ],
)
async def test_change_validations_save_nothing(
    client, as_admin, created_item, db_session, company_a, audit_rows, overrides, code
):
    """Inventory 04 · case 32."""
    before = len(await audit_rows(company_a))
    body = {key: value for key, value in (TO_UNITS | overrides).items() if value is not None}

    response = await _change(client, created_item["id"], body, as_admin)

    assert (response.status_code, error(response)["code"]) == (422, code)
    assert len(await _ledger(db_session, created_item["id"])) == 1
    assert len(await audit_rows(company_a)) == before
    names = await db_session.scalars(
        select(InventoryItemPackage.name).where(InventoryItemPackage.item_id == uuid.UUID(created_item["id"]))
    )
    assert sorted(names) == ["Caixa", "Lata"]


async def test_cook_cannot_change_the_base_unit(client, as_cook, created_item):
    """Inventory 04 · case 33."""
    response = await _change(client, created_item["id"], TO_UNITS, as_cook)

    assert response.status_code == 403


async def test_last_purchase_after_the_change(client, as_admin, item_payload):
    """Inventory 04 · case 34; Inventory 09: the last purchase is the new initial balance."""
    created = await client.post(URL, json=item_payload(), headers=as_admin)

    response = await _change(client, created.json()["data"]["id"], TO_UNITS, as_admin)

    assert response.json()["data"]["last_purchase_cost"] == "4.0000"
