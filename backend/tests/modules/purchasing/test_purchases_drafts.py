"""Create and edit the draft of a purchase (Purchasing 02 §10, cases 01 to 30)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from src.modules.inventory.database.supplier_model import SupplierItem
from src.modules.purchasing.database.model import PurchaseItem
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE, confirm, create, created, fields_of, get, line, patch

pytestmark = pytest.mark.anyio


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha de trigo")  # base g, shown in kg


async def _priced(make_supplier, link_supplier, item, price: str | None, name: str = "Alvorada"):
    supplier = await make_supplier(name=name)
    await link_supplier(supplier, item, Decimal(price) if price is not None else None)
    return supplier


async def _bought(add_movement, item, cost_per_gram: str, grams: str = "10000", **fields):
    """An Entrada in the ledger at R$ `cost_per_gram` per base unit: the last purchase of the item."""
    return await add_movement(
        item, movement_type="purchase", quantity=grams, unit_cost=Decimal(cost_per_gram),
        total_value=Decimal(cost_per_gram) * Decimal(grams), **fields,
    )  # fmt: skip


# --- create --------------------------------------------------------------------------------------


async def test_create_with_a_name_only(client, as_admin):
    """Case 01."""
    response = await create(client, as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["code"], data["status"], data["items"], data["estimated_total"]) == ("CP-0001", "draft", [], "0.00")
    assert (data["receiving"], data["orders"], data["items_without_price"]) == (False, [], 0)


async def test_codes_are_per_company(client, as_admin, as_admin_b):
    """Case 02."""
    await created(client, as_admin)
    second = await created(client, as_admin)
    other = await created(client, as_admin_b)

    assert (second["code"], other["code"]) == ("CP-0002", "CP-0001")


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "A"}, "name"),
        ({"name": "A" * 121}, "name"),
        ({"name": "   "}, "name"),
        ({"name": "Compra", "description": "d" * 501}, "description"),
    ],
)
async def test_name_and_description_are_validated(client, as_admin, body, field):
    """Case 03."""
    response = await client.post(BASE, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert field in fields_of(response)


async def test_a_hundred_and_one_lines_and_a_repeated_item_are_refused(client, as_admin, flour):
    """Case 04."""
    many = [line(type("Fake", (), {"id": uuid.uuid4()})) for _ in range(101)]
    twice = await create(client, as_admin, line(flour), line(flour, "3"))
    too_many = await create(client, as_admin, *many)

    assert twice.status_code == too_many.status_code == 422
    assert "items" in fields_of(twice) and "items" in fields_of(too_many)


@pytest.mark.parametrize(
    ("extra", "field"),
    [
        ({"package_id": str(uuid.uuid4())}, "items.0.package_id"),  # unit and package
        ({"unit": None}, "items.0.unit"),  # neither
        ({"quantity": "1.5", "unit": "g"}, "items.0.quantity"),
        ({"quantity": "1.5", "unit": None, "package_id": str(uuid.uuid4())}, "items.0.quantity"),
    ],
)
async def test_unit_and_package_rules_are_validated(client, as_admin, flour, extra, field):
    """Case 05."""
    body = {"item_id": str(flour.id), "quantity": "2", "unit": "kg"} | extra
    body = {key: value for key, value in body.items() if value is not None}

    response = await client.post(BASE, json={"name": "Compra", "items": [body]}, headers=as_admin)

    assert response.status_code == 422 and field in fields_of(response)


async def test_an_item_of_another_company_is_not_found(client, as_admin, make_item, make_category, company_b):
    """Case 06."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))

    response = await create(client, as_admin, line(other))

    assert response.status_code == 404
    assert (error(response)["code"], error(response)["field"]) == ("ITEM_NOT_FOUND", "items.0.item_id")


async def test_semi_prepared_and_inactive_items_are_refused(client, as_admin, make_item):
    """Case 07."""
    made = await make_item(name="Molho", kind="semi_prepared")
    inactive = await make_item(name="Antigo", is_active=False)

    semi = await create(client, as_admin, line(made))
    off = await create(client, as_admin, line(inactive))

    assert (semi.status_code, error(semi)["code"]) == (409, "SEMI_PREPARED_PURCHASE_NOT_ALLOWED")
    assert (off.status_code, error(off)["code"]) == (409, "ITEM_INACTIVE")


async def test_a_unit_of_another_magnitude_is_refused(client, as_admin, flour):
    """Case 08."""
    response = await create(client, as_admin, line(flour, "2", "ml"))

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("UNIT_NOT_ALLOWED", "items.0.unit")


async def test_a_package_of_another_item_and_an_inactive_one_are_refused(client, as_admin, flour, make_item, make_package):
    """Case 09."""
    other = await make_item(name="Açúcar")
    foreign = await make_package(other, name="Saco")
    inactive = await make_package(flour, name="Caixa", is_active=False)

    missing = await create(client, as_admin, line(flour, "1", None, package_id=str(foreign.id)))
    off = await create(client, as_admin, line(flour, "1", None, package_id=str(inactive.id)))

    assert (missing.status_code, error(missing)["code"], error(missing)["field"]) == (404, "PACKAGE_NOT_FOUND", "items.0.package_id")
    assert (off.status_code, error(off)["code"]) == (409, "PACKAGE_INACTIVE")


async def test_a_supplier_not_linked_or_of_another_company_is_refused(client, as_admin, flour, make_supplier, company_b):
    """Case 10."""
    free = await make_supplier(name="Solto")
    foreign = await make_supplier(company_b, name="De outra empresa")

    for supplier in (free, foreign):
        response = await create(client, as_admin, line(flour, supplier_id=str(supplier.id)))
        assert response.status_code == 422
        assert (error(response)["code"], error(response)["field"]) == ("SUPPLIER_NOT_LINKED", "items.0.supplier_id")


async def test_a_linked_but_inactive_supplier_is_refused(client, as_admin, flour, make_supplier, link_supplier):
    """Case 11."""
    supplier = await make_supplier(name="Parado", is_active=False)
    await link_supplier(supplier, flour)

    response = await create(client, as_admin, line(flour, supplier_id=str(supplier.id)))

    assert (response.status_code, error(response)["code"]) == (409, "SUPPLIER_INACTIVE")


async def test_an_error_on_the_third_line_writes_nothing_and_keeps_the_counter(client, as_admin, db_session, make_item):
    """Case 12."""
    first, second = await make_item(name="Farinha"), await make_item(name="Açúcar")
    third = await make_item(name="Antigo", is_active=False)

    response = await create(client, as_admin, line(first), line(second), line(third))
    after = await created(client, as_admin)

    assert error(response)["field"] == "items.2.item_id"
    assert after["code"] == "CP-0001"
    assert list(await db_session.scalars(select(PurchaseItem))) == []


async def test_quantity_in_a_unit_keeps_what_was_typed_and_the_base_in_the_database(client, as_admin, db_session, flour):
    """Case 13."""
    data = await created(client, as_admin, line(flour, "2", "kg"))

    [item] = data["items"]
    assert (item["quantity"], item["unit"], item["quantity_display"], item["package"]) == ("2.000", "kg", "2.000", None)
    stored = await db_session.scalar(select(PurchaseItem.quantity_base))
    assert stored == Decimal(2000)


async def test_quantity_in_packages(client, as_admin, make_item, make_package):
    """Case 14."""
    cans = await make_item(name="Lata de milho", base_unit="un", unit="un")
    box = await make_package(cans, name="Caixa 12 un", factor="12")

    data = await created(client, as_admin, line(cans, "3", None, package_id=str(box.id)))

    [item] = data["items"]
    assert item["unit"] is None and item["quantity_display"] == "36.000"
    assert item["package"] == {"id": str(box.id), "name": "Caixa 12 un", "factor": "12.0000"}


async def test_the_draft_shows_the_copy_taken_when_it_was_saved(client, as_admin, db_session, flour):
    """Case 15."""
    data = await created(client, as_admin, line(flour))
    flour.name, flour.normalized_name = "Farinha integral", "farinha integral"
    await db_session.flush()

    shown = (await get(client, as_admin, data["id"])).json()["data"]

    assert shown["items"][0]["item"]["name"] == "Farinha de trigo"


# --- edit ----------------------------------------------------------------------------------------


async def test_patch_the_name_moves_the_token(client, as_admin):
    """Case 16."""
    data = await created(client, as_admin)

    response = await patch(client, as_admin, data, name="Compra de dezembro")

    assert response.status_code == 200
    new = response.json()["data"]
    assert new["name"] == "Compra de dezembro" and new["updated_at"] != data["updated_at"]


async def test_patch_items_replaces_the_whole_list(client, as_admin, make_item):
    """Case 17."""
    flour, sugar, salt = [await make_item(name=name) for name in ("Farinha", "Açúcar", "Sal")]
    data = await created(client, as_admin, line(flour), line(sugar))

    response = await patch(client, as_admin, data, items=[line(salt, "1"), line(flour, "5")])

    items = response.json()["data"]["items"]
    assert [(each["position"], each["item"]["name"], each["quantity"]) for each in items] == [
        (0, "Sal", "1.000"),
        (1, "Farinha", "5.000"),
    ]


async def test_patch_without_an_effective_change_writes_nothing(client, as_admin, flour):
    """Case 18."""
    data = await created(client, as_admin, line(flour), name="Compra", description="Semana")

    response = await patch(client, as_admin, data, name="Compra", description="Semana", items=[line(flour)])

    assert response.status_code == 200
    assert response.json()["data"]["updated_at"] == data["updated_at"]


async def test_patch_description_null_clears_and_absent_keeps(client, as_admin):
    """Case 19."""
    data = await created(client, as_admin, description="Semana")

    kept = (await patch(client, as_admin, data, name="Nova")).json()["data"]
    cleared = (await patch(client, as_admin, kept, description=None)).json()["data"]

    assert (kept["description"], cleared["description"]) == ("Semana", None)


@pytest.mark.parametrize("body", [{"name": None}, {"items": None}])
async def test_patch_refuses_explicit_nulls_and_a_missing_token(client, as_admin, body):
    """Case 20."""
    data = await created(client, as_admin)

    explicit = await patch(client, as_admin, data, **body)
    no_token = await client.patch(f"{BASE}/{data['id']}", json={"name": "Outro"}, headers=as_admin)

    assert explicit.status_code == no_token.status_code == 422


# --- reference price and supplier ----------------------------------------------------------------


async def test_supplier_price_is_the_reference(client, as_admin, flour, make_supplier, link_supplier):
    """Case 21: R$ 32.90 per kg, 2 kg."""
    supplier = await _priced(make_supplier, link_supplier, flour, "0.0329")

    data = await created(client, as_admin, line(flour, supplier_id=str(supplier.id)))

    [item] = data["items"]
    assert (item["reference_price"], item["reference_source"], item["estimated_total"]) == ("32.9000", "supplier", "65.80")
    assert (data["estimated_total"], item["supplier"]["name"]) == ("65.80", "Alvorada")


async def test_a_supplier_without_a_price_falls_to_the_last_purchase(
    client, as_admin, flour, make_supplier, link_supplier, add_movement
):
    """Case 22."""
    supplier = await _priced(make_supplier, link_supplier, flour, None)
    await _bought(add_movement, flour, "0.03")

    [item] = (await created(client, as_admin, line(flour, supplier_id=str(supplier.id))))["items"]

    assert (item["reference_price"], item["reference_source"]) == ("30.0000", "last_purchase")


async def test_a_line_without_supplier_uses_the_last_purchase(client, as_admin, flour, add_movement):
    """Case 23."""
    await _bought(add_movement, flour, "0.03")

    [item] = (await created(client, as_admin, line(flour)))["items"]

    assert (item["reference_source"], item["supplier"]) == ("last_purchase", None)


async def test_without_supplier_and_without_purchase_the_line_has_no_price(client, as_admin, flour):
    """Case 24."""
    data = await created(client, as_admin, line(flour))

    [item] = data["items"]
    assert (item["reference_price"], item["reference_source"], item["estimated_total"]) == (None, None, None)
    assert (data["items_without_price"], data["estimated_total"]) == (1, "0.00")


async def test_the_draft_keeps_its_price_until_the_next_effective_edit(
    client, as_admin, db_session, flour, make_supplier, link_supplier
):
    """Case 25."""
    supplier = await _priced(make_supplier, link_supplier, flour, "0.0329")
    data = await created(client, as_admin, line(flour, supplier_id=str(supplier.id)))
    await db_session.execute(update(SupplierItem).values(price=Decimal("0.0400")))

    shown = (await get(client, as_admin, data["id"])).json()["data"]
    same = (await patch(client, as_admin, shown, items=[line(flour, supplier_id=str(supplier.id))])).json()["data"]
    edited = (await patch(client, as_admin, same, items=[line(flour, "3", supplier_id=str(supplier.id))])).json()["data"]

    assert shown["items"][0]["reference_price"] == same["items"][0]["reference_price"] == "32.9000"
    assert edited["items"][0]["reference_price"] == "40.0000"


async def test_the_total_rounds_half_up_to_two_places(client, as_admin, flour, make_supplier, link_supplier):
    """Case 26: 0.1 kg at R$ 10.05/kg is R$ 1.005."""
    supplier = await _priced(make_supplier, link_supplier, flour, "0.01005")

    [item] = (await created(client, as_admin, line(flour, "0.1", supplier_id=str(supplier.id))))["items"]

    assert item["estimated_total"] == "1.01"


async def test_the_price_comes_per_display_unit(client, as_admin, make_item, make_supplier, link_supplier):
    """Case 27: an item shown in g."""
    spice = await make_item(name="Cominho", unit="g")
    supplier = await _priced(make_supplier, link_supplier, spice, "0.0329")

    [item] = (await created(client, as_admin, line(spice, "100", "g", supplier_id=str(supplier.id))))["items"]

    assert (item["reference_price"], item["estimated_total"]) == ("0.0329", "3.29")


async def test_patch_on_a_placed_purchase_is_refused(client, as_admin, flour, make_purchase_item):
    """Case 28."""
    data = await created(client, as_admin, line(flour))
    placed = (await confirm(client, as_admin, data)).json()["data"]

    response = await patch(client, as_admin, placed, name="Outro nome")

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_DRAFT")


async def test_the_cook_gets_403_on_every_route(client, as_cook, flour):
    """Case 29."""
    fake = uuid.uuid4()
    calls = [
        client.post(BASE, json={"name": "Compra"}, headers=as_cook),
        client.get(BASE, headers=as_cook),
        client.get(f"{BASE}/{fake}", headers=as_cook),
        client.get(f"{BASE}/item-options", params={"search": "far"}, headers=as_cook),
        client.patch(f"{BASE}/{fake}", json={"expected_updated_at": "2026-01-01T00:00:00Z"}, headers=as_cook),
        client.post(f"{BASE}/{fake}/confirm", json={"expected_updated_at": "2026-01-01T00:00:00Z"}, headers=as_cook),
        client.post(f"{BASE}/{fake}/cancel", json={"reason": "Motivo qualquer"}, headers=as_cook),
        client.delete(f"{BASE}/{fake}", headers=as_cook),
    ]

    for call in calls:
        response = await call
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_purchase_of_another_company_is_not_found_on_every_route(client, as_admin, as_admin_b):
    """Case 30."""
    other = await created(client, as_admin_b)
    stamp = {"expected_updated_at": other["updated_at"]}
    calls = [
        client.get(f"{BASE}/{other['id']}", headers=as_admin),
        client.patch(f"{BASE}/{other['id']}", json=stamp, headers=as_admin),
        client.post(f"{BASE}/{other['id']}/confirm", json=stamp, headers=as_admin),
        client.post(f"{BASE}/{other['id']}/cancel", json={"reason": "Motivo qualquer"}, headers=as_admin),
        client.delete(f"{BASE}/{other['id']}", headers=as_admin),
    ]

    for call in calls:
        response = await call
        assert (response.status_code, error(response)["code"]) == (404, "PURCHASE_NOT_FOUND")
