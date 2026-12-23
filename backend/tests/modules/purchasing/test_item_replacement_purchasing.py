"""The purchases when the unit of an item changes (Purchasing 20 §10)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.database.supplier_model import SupplierItem
from src.modules.purchasing.database.model import PurchaseItem, PurchaseList, PurchaseListItem
from src.modules.purchasing.public import purchasing_replacement
from tests.item_replacement import assert_references_first, conversion_of, plan_of, recorded_statements, replace
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import (
    BASE, came, cancel_receipt, close, confirm, correct, created, deliver, get, line, line_of, patch,
)  # fmt: skip

pytestmark = pytest.mark.anyio

LISTS = "/api/v1/purchasing/purchase-lists"
HANDLERS = [purchasing_replacement]


@pytest.fixture
async def cheese(make_item, with_cost, make_supplier, link_supplier):
    """10 kg at R$ 50.00/kg, sold by Laticínios at R$ 50.00/kg."""
    item = await make_item(name="Queijo", sku="QJ-01")
    await with_cost(item, 10000, "0.05")
    supplier = await make_supplier(name="Laticínios")
    await link_supplier(supplier, item, Decimal("0.05"))
    item.supplier = supplier
    return item


def _bought(item, quantity: str = "5", unit: str | None = "kg", **extra) -> dict:
    return line(item, quantity, unit, supplier_id=str(item.supplier.id), **extra)


async def _stored(session, purchase) -> list[PurchaseItem]:
    stmt = select(PurchaseItem).where(PurchaseItem.purchase_id == uuid.UUID(purchase["id"])).order_by(PurchaseItem.position)
    return list(await session.scalars(stmt.execution_options(populate_existing=True)))


async def test_a_draft_passes_to_the_new_unit(client, db_session, count_ctx, as_admin, cheese):
    """Cases 1 and 9."""
    draft = await created(client, as_admin, _bought(cheese))
    before = draft["items"][0]
    plan = await plan_of(db_session, count_ctx, purchasing_replacement, cheese, conversion_of(cheese, "un", 10000, 50))
    assert (plan.moved, plan.blocks) == ({"purchases": 1, "purchase_lists": 0}, ())
    replaced = await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=HANDLERS)
    [row] = await _stored(db_session, draft)
    assert (row.item_id, row.item_name, row.item_sku, row.unit, row.base_unit) == (
        replaced.new.id, "Queijo", "QJ-01", "un", "un",
    )  # fmt: skip
    assert (row.quantity, row.input_unit, row.quantity_base, row.reference_price) == (25, "un", 25, 10)
    after = (await get(client, as_admin, draft["id"])).json()["data"]
    assert after["items"][0]["estimated_total"] == before["estimated_total"] == "250.00"
    stale = await patch(client, as_admin, draft, name="Outra")
    assert (stale.status_code, error(stale)["code"]) == (409, "PURCHASE_CHANGED")
    placed = await confirm(client, as_admin, after)  # the copies of now agree with the change
    assert placed.status_code == 200, placed.text
    assert placed.json()["data"]["items"][0]["estimated_total"] == "250.00"


async def test_packages_become_the_quantity_they_hold(client, db_session, count_ctx, as_admin, cheese, make_package):
    """Case 2."""
    box = await make_package(cheese, name="Caixa", factor="5000")
    draft = await created(client, as_admin, _bought(cheese, "2", None, package_id=str(box.id)))
    placed = (await confirm(client, as_admin, draft)).json()["data"]
    await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=HANDLERS)
    [row] = await _stored(db_session, placed)
    assert (row.quantity, row.input_unit, row.quantity_base) == (50, "un", 50)
    assert (row.package_id, row.package_name, row.package_factor) == (None, None, None)


async def test_only_what_is_still_open_changes(
    client, db_session, count_ctx, admin_password, cheese, make_item, link_supplier
):
    """Cases 3, 4 and 6: what was received or cancelled is history."""
    headers = admin_password["headers"]
    other = await make_item(name="Presunto")
    other.supplier = cheese.supplier
    await link_supplier(cheese.supplier, other, Decimal("0.04"))
    received = (await confirm(client, headers, await created(client, headers, _bought(cheese)))).json()["data"]
    received = (
        await deliver(client, headers, received, supplier=cheese.supplier, received=[came(received["items"][0]["id"], "5", total="250.00")])
    ).json()["data"]
    cancelled = (await confirm(client, headers, await created(client, headers, _bought(cheese)))).json()["data"]
    cancelled = (await close(client, headers, cancelled)).json()["data"]
    partial = (await confirm(client, headers, await created(client, headers, _bought(cheese), _bought(other)))).json()["data"]
    ham = line_of(partial, "Presunto")
    response = await deliver(
        client, headers, partial, supplier=cheese.supplier, received=[came(ham["id"], "5", total="200.00")],
        missed=[line_of(partial, "Queijo")["id"]],
    )  # fmt: skip
    assert response.status_code in (200, 201), response.text

    replaced = await replace(db_session, count_ctx, cheese, "un", 15000, 75, handlers=HANDLERS)
    for purchase in (received, cancelled):
        [row] = await _stored(db_session, purchase)
        assert (row.item_id, row.item_name, row.quantity, row.input_unit) == (cheese.id, "Queijo", 5, "kg")
        shown = (await get(client, headers, purchase["id"])).json()["data"]
        assert shown["items"][0]["quantity"] == purchase["items"][0]["quantity"]
    rows = {row.item_name: row for row in await _stored(db_session, partial)}
    assert (rows["Queijo"].item_id, rows["Queijo"].quantity) == (replaced.new.id, 25)
    assert (rows["Presunto"].item_id, rows["Presunto"].quantity) == (other.id, 5)

    for write in (cancel_receipt, correct):
        refused = await write(client, headers, received, received["items"][0])
        assert (refused.status_code, error(refused)["code"]) == (409, "ITEM_REPLACED"), refused.text


async def test_a_purchase_made_before_is_received_in_the_new_unit(client, db_session, count_ctx, as_admin, cheese):
    """Case 5."""
    placed = (await confirm(client, as_admin, await created(client, as_admin, _bought(cheese)))).json()["data"]
    replaced = await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=HANDLERS)
    row = came(placed["items"][0]["id"], "25", "un", total="275.00")
    response = await deliver(client, as_admin, placed, supplier=cheese.supplier, received=[row])
    assert response.status_code in (200, 201), response.text
    last = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == replaced.new.id).order_by(StockMovement.entry_number.desc()).limit(1)
    )
    assert (last.movement_type, last.quantity, last.balance_after, last.total_value) == ("purchase", 25, 75, 275)
    price = await db_session.scalar(select(SupplierItem.price).where(SupplierItem.item_id == replaced.new.id))
    assert price == 11


async def test_a_line_never_vanishes(client, db_session, count_ctx, as_admin, cheese):
    """Case 7."""
    draft = await created(client, as_admin, _bought(cheese, "0.001"))
    await replace(db_session, count_ctx, cheese, "un", 10000, 2, handlers=HANDLERS)
    [row] = await _stored(db_session, draft)
    assert (row.quantity, row.quantity_base) == (Decimal("0.001"), Decimal("0.001"))


async def test_the_lists_keep_the_place_of_the_item(client, db_session, count_ctx, as_admin, cheese, make_item):
    """Case 8."""
    first, last = await make_item(name="Arroz"), await make_item(name="Feijão")
    body = {
        "name": "Semanal", "frequency": "weekly", "weekdays": [1], "item_ids": [str(each.id) for each in (first, cheese, last)],
    }  # fmt: skip
    response = await client.post(LISTS, json=body, headers=as_admin)
    assert response.status_code == 201, response.text
    list_id = uuid.UUID(response.json()["data"]["id"])
    before = await db_session.scalar(select(PurchaseList.updated_at).where(PurchaseList.id == list_id))
    replaced = await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=HANDLERS)
    rows = await db_session.scalars(
        select(PurchaseListItem.item_id).where(PurchaseListItem.list_id == list_id).order_by(PurchaseListItem.position)
    )
    assert list(rows) == [first.id, replaced.new.id, last.id]
    assert await db_session.scalar(select(PurchaseList.updated_at).where(PurchaseList.id == list_id)) > before


async def test_another_company_is_left_alone(
    client, db_session, count_ctx, as_admin_b, company_b, make_category, make_item, cheese
):
    """Case 10."""
    foreign = await make_item(company_b, await make_category(company_b, name="Frios"), name="Queijo")
    draft = await created(client, as_admin_b, line(foreign, "5"))
    plan = await plan_of(db_session, count_ctx, purchasing_replacement, cheese, conversion_of(cheese, "un", 10000, 50))
    assert plan.moved == {"purchases": 0, "purchase_lists": 0}
    await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=HANDLERS)
    [row] = await _stored(db_session, draft)
    assert (row.item_id, row.quantity) == (foreign.id, 5)


async def test_the_fingerprint_follows_the_purchases_of_the_item(client, db_session, count_ctx, as_admin, cheese, make_item):
    conversion = conversion_of(cheese, "un", 10000, 50)

    async def fingerprint() -> str:
        return (await plan_of(db_session, count_ctx, purchasing_replacement, cheese, conversion)).fingerprint

    empty = await fingerprint()
    await created(client, as_admin, line(await make_item(name="Arroz")))
    assert await fingerprint() == empty
    draft = await created(client, as_admin, _bought(cheese))
    first = await fingerprint()
    assert first != empty
    await patch(client, as_admin, draft, name="Outra")
    assert await fingerprint() != first


async def test_the_lock_of_the_references_comes_first(client, admin_password, cheese):
    """Case 11: every use case that writes a row pointing to an item."""
    headers = admin_password["headers"]

    async def first(call):
        with recorded_statements() as statements:
            response = await call
        assert response.status_code in (200, 201), response.text
        assert_references_first(statements)
        return response.json()["data"]

    draft = await first(client.post(BASE, json={"name": "Semana", "items": [_bought(cheese)]}, headers=headers))
    draft = await first(patch(client, headers, draft, name="Outra"))
    placed = await first(confirm(client, headers, draft))
    row = came(placed["items"][0]["id"], "5", total="250.00")
    received = await first(deliver(client, headers, placed, supplier=cheese.supplier, received=[row]))
    corrected = await first(correct(client, headers, received, received["items"][0], quantity="5"))
    await first(cancel_receipt(client, headers, corrected, corrected["items"][0]))
    second = (await confirm(client, headers, await created(client, headers, _bought(cheese)))).json()["data"]
    await first(close(client, headers, second))
    body = {"name": "Semanal", "frequency": "weekly", "weekdays": [1], "item_ids": [str(cheese.id)]}
    purchase_list = await first(client.post(LISTS, json=body, headers=headers))
    edit = {"name": "Outra", "expected_updated_at": purchase_list["updated_at"]}
    await first(client.patch(f"{LISTS}/{purchase_list['id']}", json=edit, headers=headers))
