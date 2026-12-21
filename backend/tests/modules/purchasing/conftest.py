"""Fixtures of the purchasing module tests (Purchasing 01 §3).

Companies, roles, headers, items and suppliers come from the inventory tests (imported by name,
which registers them in this folder too).
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, update

from src.modules.inventory.public import normalize_name
from src.modules.purchasing.database.model import (
    Purchase,
    PurchaseCounter,
    PurchaseDelivery,
    PurchaseItem,
    PurchaseList,
    PurchaseListItem,
    PurchaseReceipt,
)
from src.modules.purchasing.database.repository import next_code_number
from tests.modules.stock_count.conftest import make_execution  # noqa: F401
from tests.modules.stock_count.count_world import CountWorld

# Fixtures of the inventory tests reused here
from tests.modules.inventory.conftest import (  # noqa: F401
    add_balance,
    ADMIN_PASSWORD,  # noqa: F401
    add_movement,
    admin_a,
    admin_password,
    admin_b,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    category_a,
    committed_company,
    company_a,
    company_b,
    cook_a,
    count_ctx,
    error,
    group_a,
    group_b,
    headers_of,
    link_group_category,
    link_supplier,
    make_item_group,
    make_category,
    make_item,
    make_package,
    make_supplier,
    make_vendor,
    stockist_a,
    with_cost,
)

PURCHASING_URL = "/api/v1/purchasing"


def now() -> datetime:
    return datetime.now(UTC)


async def purge_purchasing(session, company_id) -> None:
    """Remove the purchasing data of a company committed by a test, before the inventory's purge_company
    (the module holds RESTRICT foreign keys to items, suppliers and the ledger)."""
    await session.execute(delete(PurchaseReceipt).where(PurchaseReceipt.company_id == company_id))
    await session.execute(
        update(PurchaseItem).where(PurchaseItem.company_id == company_id).values(missed_delivery_id=None)
    )
    await session.execute(delete(PurchaseDelivery).where(PurchaseDelivery.company_id == company_id))
    await session.execute(delete(PurchaseItem).where(PurchaseItem.company_id == company_id))
    await session.execute(delete(Purchase).where(Purchase.company_id == company_id))
    # The lists go after the purchases: the foreign key of the purchase to its list is RESTRICT
    await session.execute(delete(PurchaseListItem).where(PurchaseListItem.company_id == company_id))
    await session.execute(delete(PurchaseList).where(PurchaseList.company_id == company_id))
    await session.execute(delete(PurchaseCounter).where(PurchaseCounter.company_id == company_id))


@pytest.fixture
async def committed_purchasing_company(committed_company):
    """The inventory's committed_company, with the purchasing data removed before its own cleanup."""
    yield committed_company
    async with committed_company["factory"]() as session:
        await purge_purchasing(session, committed_company["company"].id)
        await session.commit()


@pytest.fixture
def make_purchase(db_session, company_a, admin_a):
    """Insert a purchase (company A, draft, created by admin A); columns given override the defaults.
    Code numbers come from the module's counter."""

    async def factory(company=None, *, user=None, **columns) -> Purchase:
        company = company or company_a
        user = user or admin_a
        name = columns.pop("name", "Compra da semana")
        values = {
            "company_id": company.id,
            "created_by": user[0].id,
            "created_by_name": user[0].name,
            "code_number": await next_code_number(db_session, company_id=company.id),
            "name": name,
            "normalized_name": normalize_name(name),
            "status": "draft",
        }
        purchase = Purchase(**(values | columns))
        db_session.add(purchase)
        await db_session.flush()
        return purchase

    return factory


@pytest.fixture
def make_purchase_list(db_session, company_a, admin_a):
    """Insert a purchase list (company A, weekly on Mondays, active, created by admin A) with its items in
    the order given; columns given override the defaults."""

    async def factory(company=None, *, user=None, items=(), **columns) -> PurchaseList:
        company = company or company_a
        user = user or admin_a
        name = columns.pop("name", "Compra de hortifruti")
        values = {
            "company_id": company.id,
            "created_by": user[0].id,
            "created_by_name": user[0].name,
            "updated_by_name": user[0].name,
            "name": name,
            "normalized_name": normalize_name(name),
            "frequency": "weekly",
            "weekdays": [1],
            "starts_on": date(2026, 12, 1),
        }
        purchase_list = PurchaseList(**(values | columns))
        db_session.add(purchase_list)
        await db_session.flush()
        for position, item in enumerate(items):
            db_session.add(
                PurchaseListItem(company_id=company.id, list_id=purchase_list.id, position=position, item_id=item.id)
            )
        await db_session.flush()
        return purchase_list

    return factory


@pytest.fixture
def make_purchase_item(db_session):
    """Insert a line of a purchase for an inventory item (2 kg typed in kg, pending); columns override."""

    async def factory(purchase, item, *, position: int = 0, **columns) -> PurchaseItem:
        values = {
            "company_id": purchase.company_id,
            "purchase_id": purchase.id,
            "position": position,
            "item_id": item.id,
            "item_name": item.name,
            "unit": item.unit,
            "base_unit": item.base_unit,
            "quantity": Decimal("2"),
            "input_unit": "kg",
            "quantity_base": Decimal("2000"),
        }
        row = PurchaseItem(**(values | columns))
        db_session.add(row)
        await db_session.flush()
        return row

    return factory


@pytest.fixture
def make_delivery(db_session, admin_a):
    """Insert a delivery of a purchase (without supplier unless given)."""

    async def factory(purchase, **columns) -> PurchaseDelivery:
        values = {
            "company_id": purchase.company_id,
            "purchase_id": purchase.id,
            "received_at": now(),
            "received_by_name": admin_a[0].name,
            "created_by": admin_a[0].id,
        }
        delivery = PurchaseDelivery(**(values | columns))
        db_session.add(delivery)
        await db_session.flush()
        return delivery

    return factory


@pytest.fixture
def make_receipt(db_session, admin_a, add_movement):
    """Insert a receipt of a line in a delivery, with a real Entrada in the ledger (an active receipt)."""

    async def factory(purchase_item, delivery, *, movement, **columns) -> PurchaseReceipt:
        values = {
            "company_id": purchase_item.company_id,
            "purchase_id": purchase_item.purchase_id,
            "purchase_item_id": purchase_item.id,
            "delivery_id": delivery.id,
            "movement_id": movement.id,
            "movement_code": f"MV-{uuid.uuid4().hex[:8]}",
            "quantity": Decimal("2"),
            "input_unit": "kg",
            "quantity_base": Decimal("2000"),
            "total_value": Decimal("70.00"),
            "unit_cost": Decimal("0.03500000"),
            "received_at": now(),
            "received_by_name": admin_a[0].name,
            "status": "active",
            "created_by": admin_a[0].id,
        }
        receipt = PurchaseReceipt(**(values | columns))
        db_session.add(receipt)
        await db_session.flush()
        return receipt

    return factory


@pytest.fixture
def now_origin() -> datetime:
    """The instant the counts of a test are measured from (read once, so the windows are exact)."""
    return datetime.now(UTC)


@pytest.fixture
def count_world(db_session, admin_a, make_execution, add_movement, now_origin):
    """Validated counts of the stock count and ledger lines between them; `days` count from now."""
    return CountWorld(db_session, admin_a, make_execution, add_movement, lambda days: now_origin + timedelta(days=days))


@pytest.fixture
def count_queries(db_session):
    """`with count_queries() as statements:` records the statements the session runs inside the block."""
    from contextlib import contextmanager

    from sqlalchemy import event

    engine = db_session.sync_session.get_bind()

    @contextmanager
    def counting():
        statements: list[str] = []

        def record(conn, cursor, statement, *args):
            statements.append(statement)

        event.listen(engine, "before_cursor_execute", record)
        try:
            yield statements
        finally:
            event.remove(engine, "before_cursor_execute", record)

    return counting


@pytest.fixture
def placed_columns(admin_a):
    """The columns a placed purchase needs (Purchasing 01 `ck_purchases_status_columns`)."""
    return {
        "status": "placed", "placed_at": now(), "placed_by": admin_a[0].id, "placed_by_name": admin_a[0].name,
        "estimated_total": Decimal("10.00"),
    }  # fmt: skip


@pytest.fixture
async def order_world(client, as_admin, make_item, make_package, make_supplier, link_supplier, make_vendor):
    """Farinha (g, shown in kg) and Milho em lata (un, with a Caixa of 12), both sold by Alvorada, which has
    a primary vendor. `place(*lines)` creates and confirms a purchase; `place_default()` buys 2 kg of flour
    and 1 box of cans from Alvorada."""
    from tests.modules.purchasing.purchase_helpers import confirm, created, line

    flour = await make_item(name="Farinha")
    tins = await make_item(name="Milho em lata", base_unit="un", unit="un")
    box = await make_package(tins, name="Caixa 12 un", factor="12")
    alvorada = await make_supplier(name="Alvorada")
    await link_supplier(alvorada, flour, Decimal("0.0329"))
    await link_supplier(alvorada, tins, Decimal("3.5"))
    await make_vendor(alvorada, name="José Santos", phone="11984321120", is_primary=True)

    class World:
        pass

    world = World()
    world.flour, world.tins, world.box, world.supplier = flour, tins, box, alvorada

    async def place(*lines, name="Compra da semana"):
        data = await created(client, as_admin, *lines, name=name)
        response = await confirm(client, as_admin, data)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    async def place_default():
        return await place(
            line(flour, "2", "kg", supplier_id=str(alvorada.id)),
            line(tins, "1", None, package_id=str(box.id), supplier_id=str(alvorada.id)),
        )

    world.place, world.place_default = place, place_default
    return world
