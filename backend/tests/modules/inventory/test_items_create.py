"""POST /api/v1/inventory/items (Inventory 02 §4.2)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryAuditLog,
    InventoryItem,
    InventoryItemPackage,
    StockMovement,
)
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"


async def _count(db_session, model, company) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(model).where(model.company_id == company.id)
    )


async def _nothing_saved(db_session, company) -> bool:
    models = (InventoryItem, InventoryItemPackage, StockMovement, InventoryAuditLog)
    return all([await _count(db_session, model, company) == 0 for model in models])


def _detail_fields(response) -> set[str | None]:
    return {detail["field"] for detail in error(response)["details"]}


async def test_create_requires_a_token_and_a_writer_role(client, as_cook, item_payload):
    """Inventory 02 · case 27."""
    anonymous = await client.post(URL, json=item_payload())
    cook = await client.post(URL, json=item_payload(), headers=as_cook)

    assert anonymous.status_code == 401
    assert cook.status_code == 403
    assert error(cook)["code"] == "FORBIDDEN_ROLE"


async def test_create_returns_the_item_with_the_initial_balance(client, as_admin, item_payload, category_a, group_a):
    """Inventory 02 · case 28 (packages ordered by name, case 54); Inventory 09 · case 01."""
    response = await client.post(URL, json=item_payload(), headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    packages = data.pop("packages")
    for key in ("id", "created_at", "updated_at"):
        assert data.pop(key)
    assert data == {
        "name": "Milho em conserva",
        "sku": "PRD-00124",
        "description": "Peso drenado. Marca preferida: Exemplo.",
        "category": {"id": str(category_a.id), "name": "Secos", "is_active": True},
        "group": {"id": str(group_a.id), "name": "Mercearia", "is_system": False},
        "unit": "kg",
        "base_unit": "g",
        "min_stock": "5.000",
        "max_stock": "30.000",
        "stock": "12.000",
        "stock_level": "ideal",
        "average_cost": "10.7500",
        "last_purchase_cost": "10.7500",
        "stock_value": "129.00",
        "is_active": True,
        "is_newly_created": True,  # Inventory 04 §4.1 (Inventory 02, revision 1)
        "kind": "raw",  # Inventory 11
        "correction_factor": "1.00",
        "is_resale": False,  # Inventory 24
        "unlotted_quantity": None,  # Inventory 17: semi-prepared only
        "expired_quantity": None,
        "last_counted_at": None,  # Inventory 28
        # Inventory 62
        "replaced_by": None,
        "replaces": None,
        "previous_packages": [],
    }
    assert [{k: v for k, v in p.items() if k != "id"} for p in packages] == [
        {"name": "Caixa", "factor": "14400.0000", "factor_display": "14.400", "is_active": True, "in_use": False},
        {"name": "Lata", "factor": "1200.0000", "factor_display": "1.200", "is_active": True, "in_use": True},
    ]


async def test_create_stores_base_quantities_and_the_ledger_line(
    client, as_admin, item_payload, db_session, company_a, admin_a
):
    """Inventory 02 · case 29."""
    response = await client.post(URL, json=item_payload(), headers=as_admin)
    item_id = uuid.UUID(response.json()["data"]["id"])

    item = await db_session.scalar(select(InventoryItem).where(InventoryItem.id == item_id))
    assert (item.base_unit, item.unit) == ("g", "kg")
    assert (str(item.min_stock), str(item.max_stock)) == ("5000.0000", "30000.0000")
    packages = {
        p.name: p
        for p in await db_session.scalars(select(InventoryItemPackage).where(InventoryItemPackage.item_id == item_id))
    }
    assert (str(packages["Lata"].factor), str(packages["Caixa"].factor)) == ("1200.0000", "14400.0000")
    [movement] = await db_session.scalars(select(StockMovement).where(StockMovement.item_id == item_id))
    assert movement.movement_type == "initial_balance"
    assert (str(movement.input_quantity), movement.input_unit, movement.package_id) == (
        "10.000",
        None,
        packages["Lata"].id,
    )
    assert (str(movement.applied_factor), str(movement.quantity), str(movement.total_value)) == (
        "1200.0000",
        "12000.0000",
        "129.00",
    )
    assert str(movement.unit_cost) == str(movement.average_cost_after) == "0.01075000"
    assert (movement.created_by, movement.company_id) == (admin_a[0].id, company_a.id)
    assert (movement.device_id, movement.lot_id) == (None, None)


async def test_create_audits_the_item_and_each_package(client, as_admin, item_payload, company_a, audit_rows):
    """Inventory 02 · case 30 (revision 1: item_id and entity_name)."""
    response = await client.post(URL, json=item_payload(), headers=as_admin)
    item_id = uuid.UUID(response.json()["data"]["id"])

    rows = await audit_rows(company_a)
    assert sorted((row.entity_type, row.action, row.entity_name) for row in rows) == [
        ("item", "create", "Milho em conserva"),
        ("package", "create", "Caixa"),
        ("package", "create", "Lata"),
    ]
    assert {row.item_id for row in rows} == {item_id}
    assert {row.actor_name for row in rows} == {"Admin A"}
    item_row = next(row for row in rows if row.entity_type == "item")
    assert item_row.entity_id == item_id
    assert item_row.changes["min_stock"] == {"from": None, "to": "5000.0000"}
    assert item_row.changes["category_id"]["to"] == response.json()["data"]["category"]["id"]
    assert set(item_row.changes) == {
        "name", "sku", "group_id", "category_id", "description", "base_unit", "unit",
        "min_stock", "max_stock", "is_active", "kind", "correction_factor", "is_resale",
    }  # fmt: skip
    lata = next(row for row in rows if row.entity_name == "Lata")
    assert lata.changes == {
        "factor": {"from": None, "to": "1200.0000"},
        "is_active": {"from": None, "to": True},
        "item_id": {"from": None, "to": str(item_id)},
        "name": {"from": None, "to": "Lata"},
    }


@pytest.mark.parametrize("method", ["last_purchase", "moving_average"])
async def test_a_deprecated_valuation_method_is_accepted_and_ignored(client, as_stockist, item_payload, method):
    """Inventory 09 · case 05 (Inventory 02 · case 31 before ADR-001)."""
    response = await client.post(URL, json=item_payload(valuation_method=method), headers=as_stockist)

    assert response.status_code == 201
    data = response.json()["data"]
    assert "valuation_method" not in data
    assert (data["average_cost"], data["stock_value"]) == ("10.7500", "129.00")


async def test_an_unknown_valuation_method_is_refused(client, as_stockist, item_payload):
    """Inventory 09 · case 05."""
    response = await client.post(URL, json=item_payload(valuation_method="fifo"), headers=as_stockist)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_create_with_unit_and_unit_price(client, as_admin, item_payload, db_session):
    """Inventory 02 · case 32."""
    body = item_payload(
        initial_stock={"quantity": "1.5", "unit": "kg"}, initial_cost={"unit_price": "45.00"}
    )

    response = await client.post(URL, json=body, headers=as_admin)

    data = response.json()["data"]
    assert data["average_cost"] == "45.0000"
    movement = await db_session.scalar(select(StockMovement).where(StockMovement.item_id == uuid.UUID(data["id"])))
    assert (str(movement.quantity), str(movement.total_value), movement.input_unit) == ("1500.0000", "67.50", "kg")


async def test_create_counted_item_with_a_box(client, as_admin, item_payload):
    """Inventory 02 · case 33."""
    body = item_payload(
        unit="un",
        min_stock="10",
        max_stock="100",
        packages=[{"name": "Caixa", "factor": {"quantity": "12", "unit": "un"}}],
        initial_stock={"quantity": "3", "package_index": 0},
        initial_cost={"total_value": "36.00"},
    )

    response = await client.post(URL, json=body, headers=as_admin)

    data = response.json()["data"]
    assert (data["stock"], data["average_cost"], data["base_unit"]) == ("36.000", "1.0000", "un")


async def test_create_without_initial_stock(client, as_admin, item_payload, db_session, company_a):
    """Inventory 02 · case 34."""
    body = item_payload(initial_stock={"quantity": "0", "unit": "kg"})
    del body["initial_cost"]

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["stock"], data["stock_level"], data["average_cost"], data["stock_value"]) == (
        "0.000",
        "out_of_stock",
        None,
        "0.00",
    )
    assert await _count(db_session, StockMovement, company_a) == 0


async def test_create_refuses_a_cost_without_initial_stock(client, as_admin, item_payload):
    """Inventory 02 · case 35."""
    response = await client.post(URL, json=item_payload(initial_stock={"quantity": "0", "unit": "kg"}), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert "initial_cost" in _detail_fields(response)


async def test_create_requires_the_initial_cost(client, as_admin, item_payload, db_session, company_a):
    """Inventory 02 · case 36."""
    body = item_payload()
    del body["initial_cost"]

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("INITIAL_COST_REQUIRED", "initial_cost")
    assert await _nothing_saved(db_session, company_a)


@pytest.mark.parametrize("cost", [{"total_value": "129.00", "unit_price": "12.90"}, {}])
async def test_create_needs_exactly_one_cost_form(client, as_admin, item_payload, cost):
    """Inventory 02 · case 37."""
    response = await client.post(URL, json=item_payload(initial_cost=cost), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "stock", [{"quantity": "10", "unit": "kg", "package_index": 0}, {"quantity": "10", "package_index": 5}]
)
async def test_create_needs_one_valid_unit_for_the_initial_stock(client, as_admin, item_payload, stock):
    """Inventory 02 · case 38."""
    response = await client.post(URL, json=item_payload(initial_stock=stock), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"initial_stock": {"quantity": "10", "unit": "ml"}}, "initial_stock.unit"),
        ({"packages": [{"name": "Lata", "factor": {"quantity": "1", "unit": "un"}}]}, "packages.0.factor.unit"),
    ],
)
async def test_create_refuses_units_of_another_quantity(
    client, as_admin, item_payload, db_session, company_a, overrides, field
):
    """Inventory 02 · case 39."""
    response = await client.post(URL, json=item_payload(**overrides), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("UNIT_NOT_ALLOWED", field)
    assert await _nothing_saved(db_session, company_a)


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"min_stock": "30", "max_stock": "30"}, "max_stock"),
        ({"min_stock": "-1"}, "min_stock"),
        ({"min_stock": "1.2345"}, "min_stock"),
        ({"min_stock": 5}, "min_stock"),
    ],
)
async def test_create_validates_the_stock_range(client, as_admin, item_payload, overrides, field):
    """Inventory 02 · case 40."""
    response = await client.post(URL, json=item_payload(**overrides), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert field in _detail_fields(response)


@pytest.mark.parametrize(
    "packages",
    [
        [
            {"name": "Lata", "factor": {"quantity": "1", "unit": "kg"}},
            {"name": "LATA", "factor": {"quantity": "2", "unit": "kg"}},
        ],
        [{"name": f"Pacote {i}", "factor": {"quantity": "1", "unit": "kg"}} for i in range(21)],
    ],
)
async def test_create_validates_the_packages(client, as_admin, item_payload, packages):
    """Inventory 02 · case 41."""
    body = item_payload(packages=packages, initial_stock={"quantity": "1", "unit": "kg"})

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("is_active", "message"),
    [
        (True, "Já existe um insumo com este nome."),
        (False, "Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro."),
    ],
)
async def test_create_refuses_a_duplicated_name(client, as_admin, item_payload, make_item, is_active, message):
    """Inventory 02 · case 42."""
    await make_item(name="MILHO EM CONSERVA", is_active=is_active)

    response = await client.post(URL, json=item_payload(), headers=as_admin)

    assert response.status_code == 409
    assert error(response) | {"details": []} == {
        "code": "ITEM_ALREADY_EXISTS",
        "message": message,
        "field": "name",
        "details": [],
    }


async def test_create_refuses_a_duplicated_or_invalid_sku(client, as_admin, item_payload, make_item):
    """Inventory 02 · case 43."""
    await make_item(name="Outro", sku="PRD-00124")

    duplicated = await client.post(URL, json=item_payload(sku="prd-00124"), headers=as_admin)
    invalid = await client.post(URL, json=item_payload(sku="PRD#1"), headers=as_admin)

    assert duplicated.status_code == 409
    assert (error(duplicated)["code"], error(duplicated)["field"]) == ("SKU_ALREADY_EXISTS", "sku")
    assert invalid.status_code == 422


async def test_create_name_race_falls_on_the_constraint(
    client, as_admin, item_payload, make_item, db_session, company_a, monkeypatch
):
    """Inventory 02 · case 44."""
    await make_item(name="Milho em conserva")

    async def not_found(*_args, **_kwargs):
        return None

    monkeypatch.setattr(repository, "find_item_by_normalized_name", not_found)

    response = await client.post(URL, json=item_payload(), headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "ITEM_ALREADY_EXISTS"
    assert await _count(db_session, InventoryItem, company_a) == 1
    assert await _count(db_session, InventoryItemPackage, company_a) == 0
    assert await _count(db_session, StockMovement, company_a) == 0
    assert await _count(db_session, InventoryAuditLog, company_a) == 0


async def test_create_with_a_category_of_another_company_or_unknown(
    client, as_admin, item_payload, make_category, company_b
):
    """Inventory 02 · case 45."""
    category_b = await make_category(company_b, name="Secos")

    for category_id in (category_b.id, uuid.uuid4()):
        response = await client.post(URL, json=item_payload(category_id=str(category_id)), headers=as_admin)
        assert response.status_code == 404
        assert (error(response)["code"], error(response)["field"]) == ("CATEGORY_NOT_FOUND", "category_id")


async def test_create_with_an_inactive_category(client, as_admin, item_payload, make_category):
    """Inventory 02 · case 46."""
    inactive = await make_category(name="Antiga", is_active=False)

    response = await client.post(URL, json=item_payload(category_id=str(inactive.id)), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("CATEGORY_INACTIVE", "category_id")


@pytest.mark.parametrize("extra", [{"company_id": str(uuid.uuid4())}, {"base_unit": "g"}, {"stock": "1"}])
async def test_create_refuses_extra_fields(client, as_admin, item_payload, extra):
    """Inventory 02 · case 47."""
    response = await client.post(URL, json=item_payload(**extra), headers=as_admin)

    assert response.status_code == 422


async def test_same_item_name_in_two_companies(
    client, as_admin, as_admin_b, item_payload, make_category, company_b, group_b, link_group_category
):
    """Inventory 02 · case 48."""
    category_b = await make_category(company_b, name="Secos")
    await link_group_category(group_b, category_b)

    in_a = await client.post(URL, json=item_payload(), headers=as_admin)
    in_b = await client.post(
        URL, json=item_payload(category_id=str(category_b.id), group_id=str(group_b.id)), headers=as_admin_b
    )

    assert (in_a.status_code, in_b.status_code) == (201, 201)


async def test_create_accepts_explicit_null_sku_and_description(client, as_admin, item_payload):
    """Regression (Inventory 04): null in the optional texts used to answer 500."""
    response = await client.post(URL, json=item_payload(sku=None, description=None), headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["sku"], data["description"]) == (None, None)


# --- item kind and default correction factor (Inventory 11) -----------------------------------


async def test_create_defaults_to_a_raw_item_with_factor_one(client, as_admin, item_payload):
    """Inventory 11 · case 01."""
    response = await client.post(URL, json=item_payload(), headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["kind"], data["correction_factor"]) == ("raw", "1.00")


async def test_create_stores_and_audits_the_correction_factor(
    client, as_admin, item_payload, company_a, audit_rows
):
    """Inventory 11 · case 02."""
    response = await client.post(URL, json=item_payload(correction_factor="1.15"), headers=as_admin)

    assert response.status_code == 201
    assert response.json()["data"]["correction_factor"] == "1.15"
    [item_row] = [row for row in await audit_rows(company_a) if row.entity_type == "item"]
    assert item_row.changes["correction_factor"] == {"from": None, "to": "1.15"}
    assert item_row.changes["kind"] == {"from": None, "to": "raw"}


@pytest.mark.parametrize("value", ["0.99", "100.00", "1.155", 1.2])
async def test_create_refuses_an_invalid_correction_factor(client, as_admin, item_payload, value):
    """Inventory 11 · case 03."""
    response = await client.post(URL, json=item_payload(correction_factor=value), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert "correction_factor" in _detail_fields(response)


async def test_create_refuses_the_kind_in_the_body(client, as_admin, item_payload):
    """Inventory 11 · case 04: semi-prepared items come only from a recipe."""
    response = await client.post(URL, json=item_payload(kind="semi_prepared"), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
