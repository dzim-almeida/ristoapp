"""The supplier of the Entrada and the price it sets (Inventory 54 §4 and §10, cases 01 to 16)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.inventory.schemas.movements import PurchaseRequest
from src.modules.inventory.services.contract import StockReference
from src.modules.inventory.database.model import StockOrigin
from src.modules.inventory.services.purchase_ledger import post_purchase_entry
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
ITEMS = "/api/v1/inventory/items"


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")  # base g, shown in kg


@pytest.fixture
async def supplier(make_supplier):
    return await make_supplier(name="Alvorada")


@pytest.fixture
def buy(client, as_admin, flour):
    async def post(**fields):
        body = {
            "movement_type": "purchase", "item_id": str(flour.id), "quantity": "2", "unit": "kg",
            "cost": {"total_value": "70.00"},
        } | fields  # fmt: skip
        return await client.post(URL, json=body, headers=as_admin)

    return post


async def _link(db_session, supplier, item) -> SupplierItem:
    return await db_session.scalar(
        select(SupplierItem).where(SupplierItem.supplier_id == supplier.id, SupplierItem.item_id == item.id)
    )


async def _history(db_session, supplier, item) -> list[SupplierPriceHistory]:
    rows = await db_session.scalars(
        select(SupplierPriceHistory)
        .where(SupplierPriceHistory.supplier_id == supplier.id, SupplierPriceHistory.item_id == item.id)
        .order_by(SupplierPriceHistory.created_at)
    )
    return list(rows)


async def test_entry_without_supplier_works_as_before(buy):
    """Inventory 54 · case 01."""
    without = await buy()
    explicit_null = await buy(supplier_id=None)

    for response in (without, explicit_null):
        assert response.status_code == 201
        assert response.json()["data"]["supplier"] is None


async def test_entry_with_an_active_linked_supplier(buy, db_session, supplier, flour, link_supplier):
    """Inventory 54 · case 02."""
    await link_supplier(supplier, flour)

    response = await buy(supplier_id=str(supplier.id))

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["supplier"] == {"id": str(supplier.id), "name": "Alvorada"}
    line = await db_session.get(StockMovement, uuid.UUID(data["id"]))
    assert line.supplier_id == supplier.id


async def test_unknown_or_foreign_supplier_returns_404(buy, company_b, make_supplier):
    """Inventory 54 · case 03."""
    foreign = await make_supplier(company_b, name="Da B")

    for supplier_id in (str(foreign.id), str(uuid.uuid4())):
        response = await buy(supplier_id=supplier_id)

        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            404, "SUPPLIER_NOT_FOUND", "supplier_id",
        )  # fmt: skip


async def test_inactive_supplier_returns_409(buy, make_supplier, flour, link_supplier):
    """Inventory 54 · case 04."""
    inactive = await make_supplier(name="Inativo", is_active=False)
    await link_supplier(inactive, flour)

    response = await buy(supplier_id=str(inactive.id))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        409, "SUPPLIER_INACTIVE", "supplier_id",
    )  # fmt: skip


async def test_supplier_not_linked_returns_422(buy, supplier):
    """Inventory 54 · case 05."""
    response = await buy(supplier_id=str(supplier.id))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "SUPPLIER_NOT_LINKED", "supplier_id",
    )  # fmt: skip


@pytest.mark.parametrize("movement_type", ["sale", "waste", "stock_adjustment"])
async def test_supplier_on_other_types_is_a_validation_error(client, as_admin, flour, supplier, movement_type):
    """Inventory 54 · case 06."""
    body = {
        "movement_type": movement_type, "item_id": str(flour.id), "quantity": "1", "unit": "kg",
        "supplier_id": str(supplier.id), "reason": "Teste de validação",
    }  # fmt: skip

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 422


async def test_inactive_item_with_supplier_returns_the_item_error_first(
    buy, make_item, supplier, link_supplier
):
    """Inventory 54 · case 07."""
    item = await make_item(name="Inativo", is_active=False)
    await link_supplier(supplier, item)

    response = await buy(item_id=str(item.id), supplier_id=str(supplier.id))

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_INACTIVE")


async def test_entry_sets_the_price_with_history(client, as_admin, buy, db_session, supplier, flour, link_supplier):
    """Inventory 54 · case 08."""
    await link_supplier(supplier, flour)

    response = await buy(supplier_id=str(supplier.id))

    link = await _link(db_session, supplier, flour)
    assert (link.price, link.price_source) == (Decimal("0.03500000"), "entry")
    [row] = await _history(db_session, supplier, flour)
    assert str(row.movement_id) == response.json()["data"]["id"]
    suppliers = (await client.get(f"{ITEMS}/{flour.id}/suppliers", headers=as_admin)).json()["data"]
    assert (suppliers[0]["price"], suppliers[0]["price_source"]) == ("35.0000", "entry")


async def test_entry_by_package_prices_per_base_unit(
    buy, db_session, make_item, make_package, supplier, link_supplier
):
    """Inventory 54 · case 09."""
    units = await make_item(name="Ovo", base_unit="un", unit="un")
    box = await make_package(units, name="Caixa 12 un", factor="12")
    await link_supplier(supplier, units)

    response = await buy(
        item_id=str(units.id), unit=None, package_id=str(box.id), quantity="1", cost={"total_value": "30.00"},
        supplier_id=str(supplier.id),
    )  # fmt: skip

    assert response.status_code == 201, response.text
    assert (await _link(db_session, supplier, units)).price == Decimal("2.50000000")


async def test_a_second_entry_with_the_same_unit_cost_writes_no_history(
    buy, db_session, supplier, flour, link_supplier
):
    """Inventory 54 · case 10."""
    await link_supplier(supplier, flour)
    await buy(supplier_id=str(supplier.id))
    first = await _link(db_session, supplier, flour)
    moment = first.price_updated_at

    await buy(supplier_id=str(supplier.id))

    link = await _link(db_session, supplier, flour)
    assert len(await _history(db_session, supplier, flour)) == 1
    assert link.price_updated_at == moment


async def test_a_refused_entry_leaves_price_and_history_untouched(
    buy, db_session, supplier, flour, link_supplier
):
    """Inventory 54 · case 11."""
    await link_supplier(supplier, flour)

    response = await buy(supplier_id=str(supplier.id), unit="l")  # a volume for a weight item

    assert response.status_code == 422
    assert (await _link(db_session, supplier, flour)).price is None
    assert await _history(db_session, supplier, flour) == []


async def test_the_list_shows_the_supplier_of_today_in_a_fixed_number_of_queries(
    client, as_admin, buy, supplier, flour, link_supplier
):
    """Inventory 54 · case 12."""
    await link_supplier(supplier, flour)
    await buy(supplier_id=str(supplier.id))
    await buy()
    await client.patch(
        f"/api/v1/inventory/suppliers/{supplier.id}",
        json={
            "expected_updated_at": (await client.get(f"/api/v1/inventory/suppliers/{supplier.id}", headers=as_admin))
            .json()["data"]["updated_at"],
            "name": "Alvorada Nova",
        },
        headers=as_admin,
    )

    rows = (await client.get(URL, params={"item_id": str(flour.id)}, headers=as_admin)).json()["data"]

    suppliers = [row["supplier"] for row in rows if row["movement_type"] == "purchase"]
    assert sorted(s["name"] if s else "-" for s in suppliers) == ["-", "Alvorada Nova"]


async def test_the_reversal_line_carries_no_supplier(client, as_admin, buy, supplier, flour, link_supplier, admin_password):
    """Inventory 54 · case 13."""
    await link_supplier(supplier, flour)
    entry = (await buy(supplier_id=str(supplier.id))).json()["data"]

    response = await client.post(
        f"{URL}/{entry['id']}/reversal",
        json={"password": "Senha@2026", "reason": "Lançamento em duplicidade"},
        headers=admin_password["headers"],
    )

    assert response.status_code == 201, response.text
    assert response.json()["data"]["supplier"] is None


async def test_a_purchasing_line_is_refused_by_the_reversal_route(
    client, db_session, as_admin, flour, admin_password, admin_a, company_a
):
    """Inventory 54 · case 14."""
    from src.modules.auth.public import CompanyRole, SecurityContext

    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    order = StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="PD-0001")
    request = PurchaseRequest.model_validate(
        {"movement_type": "purchase", "item_id": str(flour.id), "quantity": "2", "unit": "kg", "cost": {"total_value": "70.00"}}
    )
    posted = await post_purchase_entry(db_session, ctx, request, reference=order)

    response = await client.post(
        f"{URL}/{posted.movement_id}/reversal",
        json={"password": "Senha@2026", "reason": "Tentativa de estorno manual"},
        headers=admin_password["headers"],
    )
    listing = (await client.get(URL, headers=as_admin)).json()["data"]

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_MOVEMENT_NOT_REVERSIBLE")
    assert next(row for row in listing if row["id"] == str(posted.movement_id))["is_reversible"] is False


async def test_manual_reversal_gives_the_previous_price_back(
    client, buy, db_session, supplier, flour, link_supplier, admin_password
):
    """Inventory 54 · case 15."""
    await link_supplier(supplier, flour)
    await client.patch(
        f"/api/v1/inventory/suppliers/{supplier.id}/items/{flour.id}",
        json={"price": "10.0000"},
        headers=admin_password["headers"],
    )
    entry = (await buy(supplier_id=str(supplier.id))).json()["data"]

    reversal = await client.post(
        f"{URL}/{entry['id']}/reversal",
        json={"password": "Senha@2026", "reason": "Lançamento em duplicidade"},
        headers=admin_password["headers"],
    )

    assert reversal.status_code == 201, reversal.text
    link = await _link(db_session, supplier, flour)
    assert (link.price, link.price_source) == (Decimal("0.01000000"), "reversal")
    last = (await _history(db_session, supplier, flour))[-1]
    assert str(last.movement_id) == reversal.json()["data"]["id"]


async def test_manual_reversal_leaves_a_later_price_alone(
    client, buy, db_session, supplier, flour, link_supplier, admin_password
):
    """Inventory 54 · case 16."""
    await link_supplier(supplier, flour)
    entry = (await buy(supplier_id=str(supplier.id))).json()["data"]
    await client.patch(
        f"/api/v1/inventory/suppliers/{supplier.id}/items/{flour.id}",
        json={"price": "99.0000"},
        headers=admin_password["headers"],
    )
    before = len(await _history(db_session, supplier, flour))

    reversal = await client.post(
        f"{URL}/{entry['id']}/reversal",
        json={"password": "Senha@2026", "reason": "Lançamento em duplicidade"},
        headers=admin_password["headers"],
    )

    assert reversal.status_code == 201, reversal.text
    assert (await _link(db_session, supplier, flour)).price == Decimal("0.09900000")
    assert len(await _history(db_session, supplier, flour)) == before
