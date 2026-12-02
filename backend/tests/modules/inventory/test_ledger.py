"""Stock ledger: balance_after, actor_name and the guards of Transactions 01."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.services import ledger
from src.modules.inventory.units import to_display
from src.modules.inventory.valuation import STOCK_LEVEL_SEVERITY, stock_level
from tests.modules.inventory.conftest import ITEMS_URL, TO_UNITS

DEFAULT_CRITICAL_RATIO = Decimal("0.5")  # default critical_stock_percent of the settings (Inventory 27)

pytestmark = pytest.mark.anyio


async def _lines(session, item_id) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item_id).order_by(StockMovement.entry_number)
    return list((await session.scalars(stmt)).all())


async def test_registration_writes_balance_after_and_actor_name(client, as_admin, item_payload, db_session):
    """Transactions 01 · case 01: 10 cans of 1.2 kg = 12,000 g."""
    response = await client.post(ITEMS_URL, json=item_payload(), headers=as_admin)

    [line] = await _lines(db_session, uuid.UUID(response.json()["data"]["id"]))
    assert (str(line.balance_after), line.actor_name) == ("12000.0000", "Admin A")


async def test_registration_without_stock_writes_no_line(client, as_admin, item_payload, db_session):
    """Transactions 01 · case 02."""
    body = item_payload(initial_stock={"quantity": "0", "unit": "kg"})
    del body["initial_cost"]

    response = await client.post(ITEMS_URL, json=body, headers=as_admin)

    data = response.json()["data"]
    assert await _lines(db_session, uuid.UUID(data["id"])) == []
    assert data["stock"] == "0.000"


async def test_base_unit_change_keeps_balance_after_right(client, as_admin, created_item, db_session):
    """Transactions 01 · case 03: reversal back to zero, new initial balance of 2 boxes of 12."""
    response = await client.post(
        f"{ITEMS_URL}/{created_item['id']}/base-unit-change", json=TO_UNITS, headers=as_admin
    )

    assert response.status_code == 200
    original, reversal, new_balance = await _lines(db_session, uuid.UUID(created_item["id"]))
    assert (original.movement_type, reversal.movement_type, new_balance.movement_type) == (
        "initial_balance",
        "reversal",
        "initial_balance",
    )
    assert (reversal.balance_after, new_balance.balance_after) == (Decimal(0), Decimal(24))
    assert response.json()["data"]["stock"] == "24.000"


async def test_append_refuses_a_negative_balance(db_session, make_item, add_movement, company_a, admin_a):
    """Transactions 01 · case 04: the CHECK is the last defence."""
    item = await make_item()
    await add_movement(item, quantity="1000")
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    outgoing = StockMovement(
        item_id=item.id,
        movement_type="production_use",
        input_quantity=Decimal("-2000"),
        input_unit="g",
        applied_factor=Decimal(1),
        quantity=Decimal("-2000"),
    )

    with pytest.raises(IntegrityError, match="balance_after_not_negative"):
        async with db_session.begin_nested():
            await ledger.append(db_session, ctx, outgoing)


async def test_last_balance_after_equals_the_sum_of_the_ledger(db_session, make_item, add_movement):
    """Transactions 01 · case 05."""
    item = await make_item()
    for quantity in ("12000", "-2500", "4000", "-13500", "750"):
        await add_movement(item, quantity=quantity)

    total = await db_session.scalar(select(func.sum(StockMovement.quantity)).where(StockMovement.item_id == item.id))
    last = (await _lines(db_session, item.id))[-1]
    assert last.balance_after == total == Decimal(750)


async def test_list_reads_the_same_balances_and_levels_as_the_sum(
    client, as_admin, level_scenario, make_item, add_movement, db_session
):
    """Transactions 01 · case 06: 30 items with several lines each (level_scenario + 23)."""
    for index in range(23):
        item = await make_item(name=f"Insumo {index:02d}")
        for quantity in (index * 600 + 1000, 400, -(index * 150 + 200)):
            await add_movement(item, quantity=str(quantity))
    rows = (await db_session.execute(
        select(StockMovement.item_id, func.sum(StockMovement.quantity)).group_by(StockMovement.item_id)
    )).tuples().all()
    sums = dict(rows)

    listed = await client.get(ITEMS_URL, params={"status": "all", "page_size": 100, "sort": "stock_level"}, headers=as_admin)
    below = await client.get(
        ITEMS_URL, params={"status": "all", "page_size": 100, "stock_level": "below_minimum"}, headers=as_admin
    )

    data = listed.json()["data"]
    assert len(data) == 30
    expected_levels = {}
    for row in data:
        balance = sums.get(uuid.UUID(row["id"]), Decimal(0))
        level = stock_level(balance, Decimal(5000), Decimal(30000), DEFAULT_CRITICAL_RATIO)
        expected_levels[row["id"]] = level
        assert (row["stock"], row["stock_level"]) == (str(to_display(balance, Unit.KG)), level.value)
    severities = [STOCK_LEVEL_SEVERITY[expected_levels[row["id"]]] for row in data]
    assert severities == sorted(severities)
    below_ids = {row["id"] for row in below.json()["data"]}
    assert below_ids == {item_id for item_id, level in expected_levels.items() if STOCK_LEVEL_SEVERITY[level] <= 2}


async def test_a_line_is_reversed_only_once(db_session, make_item, add_movement):
    """Transactions 01 · case 07."""
    item = await make_item()
    original = await add_movement(item, movement_type="purchase", quantity="1000")
    await add_movement(item, movement_type="reversal", reversal_of_id=original.id, quantity="-1000")

    with pytest.raises(IntegrityError, match="uq_stock_movements_reversal_of_id"):
        async with db_session.begin_nested():
            await add_movement(item, movement_type="reversal", reversal_of_id=original.id, quantity="1000")


async def test_snapshots_never_read_another_company(db_session, make_item, make_category, add_balance, company_a, company_b):
    """Transactions 01 · case 08."""
    item_b = await make_item(company_b, await make_category(company_b, name="Secos"))
    await add_balance(item_b, 5000)

    snapshots = await repository.get_stock_snapshots(db_session, company_id=company_a.id, item_ids=[item_b.id])

    assert snapshots[item_b.id] == repository.StockSnapshot(
        balance=Decimal(0), average_cost=None, last_purchase_cost=None
    )
