"""The inventory's part of the change of unit: the new item, the value and the lock of the old one
(Inventory 62 §10, cases 6 to 18)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryAuditLog,
    InventoryItem,
    InventoryItemReplacement,
    StockMovement,
)
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.inventory.public import get_item_lineage, get_last_purchases
from src.modules.inventory.schemas.items import BaseUnit, Unit
from src.modules.inventory.services import movements, resale
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.count_ledger import CountItemReplacedError
from src.modules.inventory.services.count_ledger import lock_items as lock_count_items
from src.modules.inventory.services.replacement import converted_limits, free_replaced_name, replaced_name
from src.modules.inventory.valuation import stock_value
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, error

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"
SUPPLIERS_URL = "/api/v1/inventory/suppliers"
REASON = "Lançado em duplicidade"


@pytest.fixture
async def cheese(make_item, add_movement):
    """10 kg at R$ 50.00/kg, bought once (R$ 500.00), minimum 2 kg and maximum 20 kg."""
    item = await make_item(
        name="Queijo", sku="QJ-01", description="Peça inteira", min_stock=Decimal(2000), max_stock=Decimal(20000),
        correction_factor=Decimal("1.10"), last_counted_at=datetime(2026, 12, 20, tzinfo=UTC),
    )  # fmt: skip
    await add_movement(
        item, movement_type="purchase", quantity="10000", total_value=Decimal(500), unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.05"),
    )  # fmt: skip
    return item


async def _lines(session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    return list(await session.scalars(stmt))


async def _snapshot(session, item) -> repository.StockSnapshot:
    return (await repository.get_stock_snapshots(session, company_id=item.company_id, item_ids=[item.id]))[item.id]


# --- value -----------------------------------------------------------------------------------------


async def test_the_balance_passes_with_its_value(db_session, cheese, replace_item):
    """Case 6: 10 kg worth R$ 500.00 become 50 un at R$ 10.00."""
    new = await replace_item(cheese, "un", "10000", "50")
    *_, out = await _lines(db_session, cheese)
    [entry] = await _lines(db_session, new)
    assert (out.movement_type, out.quantity, out.balance_after, out.total_value) == ("unit_change", -10000, 0, -500)
    assert out.reason == "Troca de unidade: passou para Queijo em un"
    assert (entry.movement_type, entry.quantity, entry.total_value) == ("unit_change", 50, 500)
    assert (entry.unit_cost, entry.average_cost_after) == (10, 10)
    assert entry.reason.startswith("Troca de unidade: veio de Queijo (antigo, kg, ")
    assert out.effective_at == entry.effective_at


@pytest.mark.parametrize("units", ["7", "30", "47", "333", "0.007", "999999"])
async def test_the_value_closes_to_the_cent_in_any_ratio(db_session, cheese, replace_item, units):
    """Case 7."""
    new = await replace_item(cheese, "un", "10000", units)
    [entry] = await _lines(db_session, new)
    snapshot = await _snapshot(db_session, new)
    assert entry.total_value == Decimal(500)
    assert stock_value(snapshot.balance, snapshot.average_cost) == Decimal("500.00")


async def test_a_large_stock_closes_to_the_cent(db_session, make_item, with_cost, replace_item):
    """Acceptance: 1,000 kg."""
    item = await make_item(name="Farinha", min_stock=None, max_stock=None)
    await with_cost(item, 1_000_000, "0.00437219")
    value = stock_value(Decimal(1_000_000), Decimal("0.00437219"))
    new = await replace_item(item, "un", "1000000", "39.871")
    snapshot = await _snapshot(db_session, new)
    assert stock_value(snapshot.balance, snapshot.average_cost) == value


async def test_the_last_gram_keeps_its_cost(db_session, make_item, with_cost, replace_item):
    """Revision 1: 1 g at R$ 0.004 is worth R$ 0.00, and the recipes still need its cost."""
    item = await make_item(name="Farinha")
    await with_cost(item, 1, "0.004")
    new = await replace_item(item, "un", "1", "0.001")
    [entry] = await _lines(db_session, new)
    assert (entry.quantity, entry.total_value, entry.average_cost_after) == (Decimal("0.001"), 0, 4)


async def test_without_balance_only_the_cost_passes(db_session, make_item, with_cost, add_movement, replace_item):
    """Case 8: the recipes keep the cost; without a cost there is nothing to write."""
    item = await make_item(name="Azeite")
    await with_cost(item, 1000, "0.05")
    await add_movement(
        item, movement_type="production_use", quantity="-1000", total_value=Decimal(-50), unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.05"), reason="Uso",
    )  # fmt: skip
    new = await replace_item(item, "un", "200", "1")
    [line] = await _lines(db_session, new)
    assert (line.movement_type, line.quantity, line.total_value, line.average_cost_after) == ("cost_adjustment", 0, 0, 10)
    assert line.reason.startswith("Custo trazido de Azeite (antigo, kg, ")
    assert len(await _lines(db_session, item)) == 2  # no line without a balance to take out
    bare = await replace_item(await make_item(name="Sálvia"), "un", "200", "1")
    assert await _lines(db_session, bare) == []


# --- what the new item takes -----------------------------------------------------------------------


async def test_the_new_item_takes_the_registration(db_session, cheese, replace_item, audit_rows):
    """Case 9."""
    new = await replace_item(cheese, "un", "10000", "50")
    await db_session.refresh(cheese)
    assert (new.name, new.sku, new.normalized_sku, new.description) == ("Queijo", "QJ-01", "qj-01", "Peça inteira")
    assert (new.unit, new.base_unit, new.kind, new.is_active) == ("un", "un", "raw", True)
    assert (new.group_id, new.category_id) == (cheese.group_id, cheese.category_id)
    assert (new.min_stock, new.max_stock, new.correction_factor) == (10, 100, Decimal("1.10"))
    assert new.last_counted_at == cheese.last_counted_at
    assert (cheese.sku, cheese.normalized_sku, cheese.is_active, cheese.replaced_by_id) == (None, None, False, new.id)
    assert cheese.name.startswith("Queijo (antigo, kg, ") and cheese.unit == "kg"
    link = await db_session.scalar(select(InventoryItemReplacement))
    assert (link.old_name, link.old_quantity, link.new_quantity, link.transferred_value) == ("Queijo", 10000, 50, 500)
    logs = list(await db_session.scalars(select(InventoryAuditLog).order_by(InventoryAuditLog.action)))
    assert [(log.action, log.entity_id) for log in logs] == [("create", new.id), ("update", cheese.id)]
    assert logs[0].changes["replaces"]["to"] == str(cheese.id)
    assert logs[1].changes["replaced_by_id"]["to"] == str(new.id)


@pytest.mark.parametrize(("unit", "kept"), [("un", True), ("l", False)])
async def test_only_a_unit_item_stays_for_resale(make_item, replace_item, unit, kept):
    item = await make_item(name="Refrigerante", is_resale=True)
    assert (await replace_item(item, unit, "1000", "10")).is_resale is kept


def test_a_minimum_never_turns_the_warning_off():
    few = UnitConversion(BaseUnit.G, BaseUnit.UN, Decimal(10000), Decimal("0.001"))
    assert converted_limits(Decimal(100), Decimal(200), few) == (Decimal("0.001"), Decimal("0.002"))
    assert converted_limits(Decimal(0), Decimal(200), few) == (0, Decimal("0.001"))
    assert converted_limits(None, None, few) == (None, None)


async def test_the_old_name_fits_and_does_not_repeat(db_session, count_ctx, make_item, replace_item):
    """Case 10: 120 places with the whole suffix; there and back on the same day."""
    long = await make_item(name="Q" * 120)
    await replace_item(long, "un", "10000", "50")
    assert len(long.name) == 120 and long.name.endswith(")") and "(antigo, kg, " in long.name

    first = await make_item(name="Presunto")
    second = await replace_item(first, "un", "10000", "50")
    third = await replace_item(second, "kg", "50", "10000")
    await replace_item(third, "un", "10000", "50")
    assert third.name == first.name.removesuffix(")") + " 2)"
    # The day is the one of the restaurant: 01:00 UTC is still the day before
    night = datetime(2026, 12, 24, 1, tzinfo=UTC)
    assert await free_replaced_name(db_session, count_ctx.company_id, "Ovo", Unit.KG, now=night) == (
        "Ovo (antigo, kg, 23/12/2026)"
    )
    assert replaced_name("Ovo", Unit.KG, "23/12/2026", 3) == "Ovo (antigo, kg, 23/12/2026 3)"


async def test_the_suppliers_follow_with_the_price_of_the_new_unit(
    db_session, cheese, replace_item, make_supplier, link_supplier
):
    """Case 11."""
    priced, unpriced = await make_supplier(name="Laticínios"), await make_supplier(name="Atacado", is_active=False)
    await link_supplier(priced, cheese, Decimal("0.05"))
    await link_supplier(unpriced, cheese)
    new = await replace_item(cheese, "un", "10000", "50")
    links = {
        link.supplier_id: link
        for link in await db_session.scalars(select(SupplierItem).where(SupplierItem.item_id == new.id))
    }
    assert (links[priced.id].price, links[priced.id].price_source) == (10, "unit_change")
    assert (links[unpriced.id].price, links[unpriced.id].price_source) == (None, None)
    history = list(await db_session.scalars(select(SupplierPriceHistory).where(SupplierPriceHistory.item_id == new.id)))
    assert [(row.price, row.source) for row in history] == [(10, "unit_change")]
    old = await db_session.scalars(select(SupplierItem.price).where(SupplierItem.item_id == cheese.id))
    assert set(old) == {Decimal("0.05"), None}


async def test_the_packages_are_asked_again(client, as_admin, cheese, make_package, replace_item):
    """Case 12, and the two sides of the link in ItemOut."""
    await make_package(cheese, name="Peça", factor="2000")
    await make_package(cheese, name="Fora de uso", factor="3000", is_active=False)
    new = await replace_item(cheese, "un", "10000", "50")
    body = (await client.get(f"{ITEMS_URL}/{new.id}", headers=as_admin)).json()["data"]
    assert (body["packages"], body["previous_packages"], body["replaced_by"]) == ([], ["Peça"], None)
    assert body["replaces"] == {"id": str(cheese.id), "name": cheese.name, "unit": "kg"}
    old = (await client.get(f"{ITEMS_URL}/{cheese.id}", headers=as_admin)).json()["data"]
    assert old["replaced_by"] == {"id": str(new.id), "name": "Queijo", "unit": "un"}
    assert (old["replaces"], old["previous_packages"], old["stock"]) == (None, [], "0.000")
    payload = {"name": "Caixa", "factor": {"quantity": "12", "unit": "un"}}
    created = await client.post(f"{ITEMS_URL}/{new.id}/packages", json=payload, headers=as_admin)
    assert created.status_code == 201, created.text
    assert created.json()["data"]["previous_packages"] == []


# --- the lock of the old item ----------------------------------------------------------------------


ITEM_EDIT = {
    "name": "Outro nome", "sku": None, "description": None, "unit": "kg", "min_stock": "1", "max_stock": "5",
}  # fmt: skip
MOVEMENT = {"quantity": "1", "unit": "kg"}
WRITES = {
    "edit": ("PATCH", "{items}/{item}", ITEM_EDIT),
    "reactivate": ("PATCH", "{items}/{item}/status", {"is_active": True}),
    "delete": ("DELETE", "{items}/{item}", None),
    "unit": (
        "POST", "{items}/{item}/unit-change",
        {"unit": "un", "new_quantity": "50", "review_token": "x", "password": ADMIN_PASSWORD},
    ),
    "unit preview": ("POST", "{items}/{item}/unit-change/preview", {"unit": "un", "new_quantity": "50"}),
    "cost": ("POST", "{items}/{item}/cost-adjustment", {"unit_cost": "60", "reason": REASON}),
    "new package": ("POST", "{items}/{item}/packages", {"name": "Caixa", "factor": {"quantity": "12", "unit": "kg"}}),
    "edit package": ("PATCH", "{items}/{item}/packages/{package}", {"name": "Caixa"}),
    "package status": ("PATCH", "{items}/{item}/packages/{package}/status", {"is_active": False}),
    "delete package": ("DELETE", "{items}/{item}/packages/{package}", None),
    "purchase": ("POST", "{movements}", MOVEMENT | {"movement_type": "purchase", "cost": {"total_value": "10"}}),
    "use": ("POST", "{movements}", MOVEMENT | {"movement_type": "production_use", "reason": "Uso"}),
    "waste": ("POST", "{movements}", MOVEMENT | {"movement_type": "waste", "reason": "Venceu"}),
    "adjustment": (
        "POST", "{movements}",
        MOVEMENT | {"movement_type": "stock_adjustment", "direction": "increase", "unit_price": "50", "reason": "Ajuste"},
    ),
    "reversal": ("POST", "{movements}/{movement}/reversal", {"reason": REASON, "password": ADMIN_PASSWORD}),
    "link supplier": ("POST", "{suppliers}/{free}/items", {"item_id": None}),
    "price": ("PATCH", "{suppliers}/{supplier}/items/{item}", {"price": "60"}),
    "unlink supplier": ("DELETE", "{suppliers}/{supplier}/items/{item}", None),
}  # fmt: skip


@pytest.mark.parametrize("write", list(WRITES))
async def test_nothing_is_written_in_the_old_item(
    client, db_session, admin_password, cheese, make_package, make_supplier, link_supplier, replace_item, write
):
    """Case 13: every write answers with the item that holds the stock, the last one of the chain."""
    package, supplier = await make_package(cheese), await make_supplier(name="Laticínios")
    free = await make_supplier(name="Atacado")
    await link_supplier(supplier, cheese, Decimal("0.05"))
    [movement] = await _lines(db_session, cheese)
    middle = await replace_item(cheese, "un", "10000", "50")
    newest = await replace_item(middle, "l", "50", "9000")
    lines = await db_session.scalar(select(func.count()).select_from(StockMovement))
    method, path, body = WRITES[write]
    url = path.format(
        items=ITEMS_URL, movements=MOVEMENTS_URL, suppliers=SUPPLIERS_URL, item=cheese.id, package=package.id,
        movement=movement.id, supplier=supplier.id, free=free.id,
    )  # fmt: skip
    if body is not None and (path == "{movements}" or "item_id" in body):
        body = body | {"item_id": str(cheese.id)}
    response = await client.request(method, url, json=body, headers=admin_password["headers"])
    assert response.status_code == 409, response.text
    found = error(response)
    assert found["code"] == "ITEM_REPLACED"
    assert found["message"] == (
        "Este insumo foi substituído por Queijo (L) e não pode mais ser alterado. Use o insumo novo."
    )
    assert found["details"] == [{"field": "replaced_by_id", "message": str(newest.id)}]
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == lines


async def test_the_other_modules_are_refused_too(db_session, count_ctx, cheese, replace_item):
    await replace_item(cheese, "un", "10000", "50")
    with pytest.raises(CountItemReplacedError) as refused:
        await lock_count_items(db_session, count_ctx, {cheese.id})
    assert refused.value.item_ids == [cheese.id]
    with pytest.raises(InventoryContractError, match="replaced"):
        await resale.mark_resale(db_session, count_ctx, cheese.id)


async def test_the_reversal_asks_the_password_first(client, db_session, admin_password, cheese, replace_item):
    [movement] = await _lines(db_session, cheese)
    await replace_item(cheese, "un", "10000", "50")
    body = {"reason": REASON, "password": "Errada@2026"}
    response = await client.post(f"{MOVEMENTS_URL}/{movement.id}/reversal", json=body, headers=admin_password["headers"])
    assert (response.status_code, error(response)["code"]) == (422, "INVALID_PASSWORD")


async def test_the_new_line_cannot_be_reversed(client, db_session, admin_password, cheese, replace_item):
    new = await replace_item(cheese, "un", "10000", "50")
    [line] = await _lines(db_session, new)
    listed = await client.get(MOVEMENTS_URL, params={"item_id": str(new.id)}, headers=admin_password["headers"])
    [row] = listed.json()["data"]
    assert (row["movement_type"], row["is_reversible"], row["total_value"]) == ("unit_change", False, "500.00")
    body = {"reason": REASON, "password": ADMIN_PASSWORD}
    response = await client.post(f"{MOVEMENTS_URL}/{line.id}/reversal", json=body, headers=admin_password["headers"])
    assert response.status_code == 409


async def test_the_database_is_the_last_defence(db_session, cheese, replace_item, add_movement):
    """Case 14: no path of the code, not even a new one, writes in the old item."""
    new = await replace_item(cheese, "un", "10000", "50")
    with pytest.raises(DBAPIError, match="was replaced"):
        async with db_session.begin_nested():
            await add_movement(cheese, quantity="1000")
    for change in ("is_active = true", "sku = 'QJ-01', normalized_sku = 'qj-01'"):
        with pytest.raises(IntegrityError, match="replaced_is_locked"):
            async with db_session.begin_nested():
                await db_session.execute(text(f"UPDATE inventory_items SET {change} WHERE id = :id"), {"id": cheese.id})
    for change in ("UPDATE inventory_item_replacements SET new_quantity = 1", "TRUNCATE inventory_item_replacements"):
        with pytest.raises(DBAPIError, match="append-only"):
            async with db_session.begin_nested():
                await db_session.execute(text(change))
    await add_movement(new, quantity="10", input_unit="un")  # the new one follows its life


async def test_a_failed_change_leaves_nothing(db_session, count_ctx, cheese, replace_item):
    async with db_session.begin_nested() as savepoint:
        await replace_item(cheese, "un", "10000", "50")
        await savepoint.rollback()
    await db_session.refresh(cheese)
    assert (cheese.name, cheese.is_active, cheese.replaced_by_id) == ("Queijo", True, None)
    assert not await get_item_lineage(db_session, count_ctx)


# --- reads -----------------------------------------------------------------------------------------


async def test_the_last_purchase_comes_from_the_old_item(
    client, db_session, count_ctx, as_admin, cheese, replace_item, add_movement, make_supplier
):
    """Case 15: inherited through the chain, until the item has its own."""
    supplier = await make_supplier(name="Laticínios")
    bought_at = datetime.now(UTC) - timedelta(days=1)
    await add_movement(
        cheese, movement_type="purchase", quantity="2000", total_value=Decimal(120), unit_cost=Decimal("0.06"),
        average_cost_after=Decimal("0.05166667"), supplier_id=supplier.id, effective_at=bought_at,
    )  # fmt: skip
    units = await replace_item(cheese, "un", "12000", "60")  # 200 g each
    litres = await replace_item(units, "l", "60", "6000")  # 100 ml each
    found = await get_last_purchases(db_session, count_ctx, {cheese.id, units.id, litres.id})
    assert (found[cheese.id].unit_cost, found[cheese.id].quantity_base) == (Decimal("0.06"), 2000)
    assert (found[units.id].unit_cost, found[units.id].quantity_base) == (12, 10)
    last = found[litres.id]
    assert (last.item_id, last.unit_cost, last.quantity_base) == (litres.id, Decimal("0.12"), 1000)
    assert (last.supplier_id, last.received_at) == (supplier.id, bought_at)
    body = (await client.get(f"{ITEMS_URL}/{litres.id}", headers=as_admin)).json()["data"]
    assert body["last_purchase_cost"] == "120.0000"  # per litre
    await add_movement(
        litres, movement_type="purchase", quantity="1000", input_unit="ml", total_value=Decimal(90),
        unit_cost=Decimal("0.09"), average_cost_after=Decimal("0.1"),
    )  # fmt: skip
    own = await get_last_purchases(db_session, count_ctx, {litres.id})
    assert own[litres.id].unit_cost == Decimal("0.09")


async def test_the_new_item_is_held_by_the_link(client, as_admin, make_item, replace_item):
    """Case 16: without a movement of its own, it still cannot be deleted."""
    new = await replace_item(await make_item(name="Sálvia"), "un", "200", "1")
    response = await client.delete(f"{ITEMS_URL}/{new.id}", headers=as_admin)
    assert (response.status_code, error(response)["code"]) == (409, "ITEM_IN_USE")


async def test_the_lineage_is_of_one_company(db_session, count_ctx, company_b, admin_b, cheese, replace_item):
    """Case 17."""
    from src.modules.auth.public import CompanyRole, SecurityContext

    new = await replace_item(cheese, "un", "10000", "50")
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    assert (await get_item_lineage(db_session, count_ctx)).family(cheese.id) == [new.id, cheese.id]
    assert not await get_item_lineage(db_session, other)


async def test_the_average_is_rebuilt_from_the_line_of_the_change(db_session, count_ctx, cheese, replace_item, add_movement):
    """Case 18: reversing a later purchase brings back the average that came with the balance."""
    new = await replace_item(cheese, "un", "10000", "50")
    purchase = await add_movement(
        new, movement_type="purchase", quantity="50", input_unit="un", total_value=Decimal(1000), unit_cost=Decimal(20),
        average_cost_after=Decimal(15),
    )  # fmt: skip
    await movements.stage_reversal(db_session, count_ctx, new, purchase, reason=REASON)
    snapshot = await _snapshot(db_session, new)
    assert (snapshot.balance, snapshot.average_cost) == (50, 10)


async def test_a_taken_name_does_not_stop_the_change(db_session, count_ctx, cheese, make_item, replace_item):
    """Someone already has an item with the name the old one would take."""
    taken = await free_replaced_name(db_session, count_ctx.company_id, "Queijo", Unit.KG)
    await make_item(name=taken)
    await replace_item(cheese, "un", "10000", "50")
    assert cheese.name == taken.removesuffix(")") + " 2)"
    names = await db_session.scalars(select(InventoryItem.name).where(InventoryItem.company_id == cheese.company_id))
    assert "Queijo" in set(names)


def test_the_token_is_the_key_of_a_confirmation():
    unique = {tuple(column.name for column in c.columns) for c in InventoryItemReplacement.__table__.constraints}
    assert ("company_id", "review_token") in unique
