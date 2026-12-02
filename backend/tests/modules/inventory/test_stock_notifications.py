"""Inventory 28: stock notices on write and the lots sweep (through the settings module)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from src.core.notifications import notification_sources
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.database.model import MovementType, StockMovement
from src.modules.inventory.public import SaleConsumptionRequest, StockOrigin, StockReference, post_sale_consumption
from src.modules.inventory.services import ledger
from src.modules.settings.database.model import Notification, NotificationSweep, ParameterVersion
from tests.modules.inventory.conftest import ADMIN_PASSWORD
from tests.modules.recipes.test_recipe_costing import count_queries
from tests.modules.team.conftest import create_member

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"
NOTIFICATIONS_URL = "/api/v1/settings/notifications"


@pytest.fixture
async def stockist(db_session, company_a):
    user, _ = await create_member(db_session, company_a, name="Estoquista", role="stockist")
    return user


@pytest.fixture
async def flour(make_item, add_balance, stockist):
    """Farinha: minimum 10 kg (10000 g), 12 kg in stock; critical at 50% = 5 kg."""
    item = await make_item(name="Farinha de trigo", min_stock=Decimal(10000), max_stock=Decimal(50000))
    await add_balance(item, 12000)
    return item


@pytest.fixture
def take(client, as_admin, flour):
    async def post(quantity: str, item=None, headers=None):
        body = {
            "movement_type": "production_use",
            "item_id": str((item or flour).id),
            "quantity": quantity,
            "unit": "kg",
            "reason": "Requisição",
        }
        response = await client.post(MOVEMENTS_URL, json=body, headers=headers or as_admin)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return post


async def notices(db_session, company, *, kind=None) -> list[Notification]:
    stmt = select(Notification).where(Notification.company_id == company.id).order_by(Notification.created_at)
    if kind:
        stmt = stmt.where(Notification.kind == kind)
    return list(await db_session.scalars(stmt))


async def save_parameters(db_session, company, admin, **values) -> None:
    defaults = {
        "cmv_profitable_below": Decimal("28.00"),
        "cmv_alert_above": Decimal("35.00"),
        "margin_critical_below": Decimal("20.00"),
        "margin_target_above": Decimal("40.00"),
        "default_markup": Decimal("2.80"),
        "critical_stock_percent": 50,
        "expiring_soon_hours": 24,
    }
    db_session.add(
        ParameterVersion(
            company_id=company.id,
            created_by=admin.id,
            created_by_name=admin.name,
            effective_from=datetime.now(UTC) - timedelta(minutes=1),
            **(defaults | values),
        )
    )
    await db_session.flush()


# --- crossing on write -----------------------------------------------------------------------


async def test_crossing_the_minimum_notifies_admins_and_stockists(db_session, company_a, admin_a, stockist, cook_a, take):
    """Inventory 28 · case 1: 12 kg -> 8 kg, minimum 10 kg."""
    await take("4")

    rows = await notices(db_session, company_a)
    assert sorted(row.user_id for row in rows) == sorted([admin_a[0].id, stockist.id])
    assert {(row.kind, row.title, row.detail, row.entity_type, row.due_at) for row in rows} == {
        ("stock_low", "Estoque abaixo do mínimo: Farinha de trigo", "Saldo de 8 kg · Mínimo de 10 kg", "item", None)
    }


async def test_crossing_the_critical_level(db_session, company_a, take):
    """Inventory 28 · case 2: 8 kg -> 4 kg."""
    await take("4")
    await take("4")

    critical = await notices(db_session, company_a, kind="stock_critical")
    assert {(row.title, row.detail) for row in critical} == {
        ("Estoque crítico: Farinha de trigo", "Saldo de 4 kg · Mínimo de 10 kg")
    }


async def test_jump_to_critical_notifies_only_critical(db_session, company_a, take):
    """Inventory 28 · case 3: 12 kg -> 3 kg."""
    await take("9")

    assert {row.kind for row in await notices(db_session, company_a)} == {"stock_critical"}


async def test_out_of_stock_is_critical_with_its_own_text(db_session, company_a, take):
    """Inventory 28 · case 4."""
    await take("12")

    assert {(row.kind, row.title, row.detail) for row in await notices(db_session, company_a)} == {
        ("stock_critical", "Sem estoque: Farinha de trigo", "Mínimo de 10 kg")
    }


async def test_already_below_the_minimum_does_not_repeat(db_session, company_a, take):
    """Inventory 28 · case 5: 8 kg -> 7 kg."""
    await take("4")
    before = len(await notices(db_session, company_a))

    await take("1")

    assert len(await notices(db_session, company_a)) == before


async def test_entry_and_reversal_never_notify(client, db_session, company_a, flour, take, admin_password):
    """Inventory 28 · case 6."""
    headers = admin_password["headers"]
    entry = await client.post(
        MOVEMENTS_URL,
        json={
            "movement_type": "purchase",
            "item_id": str(flour.id),
            "quantity": "1",
            "unit": "kg",
            "cost": {"unit_price": "5.00"},
        },
        headers=headers,
    )
    assert entry.status_code == 201, entry.text
    outgoing = await take("1")  # 13 kg -> 12 kg: still above the minimum
    reversal = await client.post(
        f"{MOVEMENTS_URL}/{outgoing['id']}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Lançado por engano"},
        headers=headers,
    )

    assert reversal.status_code == 201, reversal.text
    assert await notices(db_session, company_a) == []


async def test_sale_with_many_lines_notifies_crossings_and_reads_parameters_once(
    db_session, company_a, admin_a, make_item, add_balance, flour
):
    """Inventory 28 · case 7."""
    sugar = await make_item(name="Açúcar", min_stock=Decimal(10000), max_stock=Decimal(50000))
    await add_balance(sugar, 30000)
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    reference = StockReference(origin=StockOrigin.SALES, id=uuid.uuid4(), code="VD-2026-001")
    requests = [
        SaleConsumptionRequest(item_id=flour.id, quantity=Decimal(4000)),  # 12 -> 8 kg: crosses
        SaleConsumptionRequest(item_id=sugar.id, quantity=Decimal(1000)),  # 30 -> 29 kg: does not
    ]

    with count_queries(db_session) as statements:
        await post_sale_consumption(db_session, ctx, reference, requests, reason=None)

    assert {row.entity_id for row in await notices(db_session, company_a)} == {flour.id}
    assert sum("settings_parameter_versions" in statement for statement in statements) == 1


async def test_device_movement_notifies_the_same(db_session, company_a, admin_a, flour):
    """Inventory 28 · case 8: a line written by the operational device (device_id)."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    movement = StockMovement(
        item_id=flour.id,
        movement_type=MovementType.PRODUCTION_USE,
        input_quantity=Decimal("-4"),
        input_unit="kg",
        applied_factor=Decimal(1000),
        quantity=Decimal(-4000),
        total_value=Decimal("-40.00"),
        reason="Requisição do tablet",
    )

    await ledger.append(db_session, ctx, movement, device_id=uuid.uuid4())

    assert {row.kind for row in await notices(db_session, company_a)} == {"stock_low"}


async def test_failed_movement_leaves_no_notification(db_session, company_a, admin_a, flour):
    """Inventory 28 · case 9: the notice lives and dies with the movement (D3)."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    movement = StockMovement(
        item_id=flour.id,
        movement_type=MovementType.PRODUCTION_USE,
        input_quantity=Decimal("-4"),
        input_unit="kg",
        applied_factor=Decimal(1000),
        quantity=Decimal(-4000),
        total_value=Decimal("-40.00"),
        reason="Requisição",
    )

    with pytest.raises(RuntimeError):
        async with db_session.begin_nested():
            await ledger.append(db_session, ctx, movement)
            raise RuntimeError("the use case fails after the append")

    assert await notices(db_session, company_a) == []


async def test_crossing_uses_the_critical_percent_of_the_company(db_session, company_a, admin_a, take):
    """Inventory 28 · case 10: with 30%, 4 kg of a 10 kg minimum is low, not critical."""
    await save_parameters(db_session, company_a, admin_a[0], critical_stock_percent=30)

    await take("8")  # 12 -> 4 kg

    assert {row.kind for row in await notices(db_session, company_a)} == {"stock_low"}


# --- lots sweep ------------------------------------------------------------------------------


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de tomate", kind="semi_prepared", base_unit="ml", unit="l")


async def test_sweep_lists_expiring_and_expired_lots(db_session, company_a, molho, make_lot):
    """Inventory 28 · case 11."""
    expiring = await make_lot(molho, code="OP-2026-084", quantity=2000, expires_in=10)
    expired = await make_lot(molho, code="OP-2026-070", quantity=500, expires_in=-3, produced_ago=80)
    depleted = await make_lot(molho, code="OP-2026-060", quantity=1000, expires_in=5)
    depleted.balance = Decimal(0)
    await make_lot(molho, code="OP-2026-090", quantity=1000, expires_in=72)
    await db_session.flush()

    events = await inventory_public.lots_notification_source.sweep(db_session, company_a.id, datetime.now(UTC))

    assert {(event.kind.value, event.entity_id) for event in events} == {
        ("lot_expiring", expiring.id),
        ("lot_expired", expired.id),
    }
    assert {event.due_at for event in events} == {expiring.expires_at, expired.expires_at}


async def test_two_sweeps_do_not_duplicate(
    client, db_session, as_admin, company_a, molho, make_lot, clean_notification_sources
):
    """Inventory 28 · case 12: through the Central, with the 15-minute control forced."""
    from src.core.notifications import register_notification_source

    register_notification_source(inventory_public.lots_notification_source)
    await make_lot(molho, code="OP-2026-084", quantity=2000, expires_in=10)

    await client.get(NOTIFICATIONS_URL, headers=as_admin)
    await db_session.execute(
        update(NotificationSweep)
        .where(NotificationSweep.company_id == company_a.id)
        .values(swept_at=datetime.now(UTC) - timedelta(minutes=16))
    )
    response = await client.get(NOTIFICATIONS_URL, headers=as_admin)

    assert [item["kind"] for item in response.json()["data"]] == ["lot_expiring"]


async def test_lot_text_has_code_and_balance_and_no_money(db_session, company_a, molho, make_lot):
    """Inventory 28 · case 13."""
    await make_lot(molho, code="OP-2026-084", quantity=2000, expires_in=10, cost="9.99")

    [event] = await inventory_public.lots_notification_source.sweep(db_session, company_a.id, datetime.now(UTC))

    assert (event.title, event.detail) == ("Lote de Molho de tomate vence em breve", "Lote OP-2026-084 · 2 L")
    assert "R$" not in event.title + event.detail


def test_main_registers_the_lots_source():
    """Inventory 28 · case 14."""
    import src.main  # noqa: F401  # composition registers the sources

    assert inventory_public.lots_notification_source in notification_sources()
