"""Inventory 27: critical stock and "vence em breve" from the parameters of the company."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.modules.inventory.public import StockLevel
from src.modules.inventory.services.lots import lot_status
from src.modules.inventory.thresholds import InventoryThresholds, load_thresholds
from src.modules.inventory.valuation import stock_level
from src.modules.inventory.schemas.lots import LotStatus
from src.modules.settings.database.model import ParameterVersion
from tests.modules.recipes.test_recipe_costing import count_queries

pytestmark = pytest.mark.anyio

ITEMS_URL = "/api/v1/inventory/items"
LOTS_URL = "/api/v1/inventory/lots"
D = Decimal


async def save_parameters(db_session, company, admin, **values) -> None:
    defaults = {
        "cmv_profitable_below": D("28.00"),
        "cmv_alert_above": D("35.00"),
        "margin_critical_below": D("20.00"),
        "margin_target_above": D("40.00"),
        "default_markup": D("2.80"),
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


def test_stock_level_uses_the_critical_ratio():
    """Inventory 27 · case 1."""
    assert stock_level(D(4), D(10), D(100), D("0.3")) is StockLevel.LOW
    assert stock_level(D(3), D(10), D(100), D("0.3")) is StockLevel.CRITICAL


def test_lot_status_uses_the_expiring_soon_window():
    """Inventory 27 · case 2."""
    now = datetime.now(UTC)
    soon = SimpleNamespace(balance=D(1), expires_at=now + timedelta(hours=30))
    later = SimpleNamespace(balance=D(1), expires_at=now + timedelta(hours=50))

    assert lot_status(soon, now, timedelta(hours=48)) is LotStatus.EXPIRING
    assert lot_status(later, now, timedelta(hours=48)) is LotStatus.VALID


async def _names(client, headers, **params) -> list[str]:
    response = await client.get(ITEMS_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return [row["name"] for row in response.json()["data"]]


async def test_critical_filter_uses_the_percent_of_the_company(
    client, db_session, as_admin, level_scenario, company_a, admin_a
):
    """Inventory 27 · case 3: minimum 5000 g; Batata 1500 g, Cebola 2500 g."""
    assert await _names(client, as_admin, stock_level="critical") == ["Batata", "Cebola"]

    await save_parameters(db_session, company_a, admin_a[0], critical_stock_percent=30)

    assert await _names(client, as_admin, stock_level="critical") == ["Batata"]
    assert "Cebola" in await _names(client, as_admin, stock_level="low")


async def test_sort_by_level_uses_the_same_limit_as_the_filter(
    client, db_session, as_admin, level_scenario, company_a, admin_a
):
    """Inventory 27 · case 4: Batata sits exactly on 30% of the minimum."""
    await save_parameters(db_session, company_a, admin_a[0], critical_stock_percent=30)

    response = await client.get(ITEMS_URL, params={"sort": "stock_level"}, headers=as_admin)

    levels = {row["name"]: row["stock_level"] for row in response.json()["data"]}
    assert (levels["Batata"], levels["Cebola"]) == ("critical", "low")
    names = [row["name"] for row in response.json()["data"]]
    assert names.index("Batata") < names.index("Cebola")


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


async def test_lots_filter_and_summary_use_the_window_of_the_company(
    client, db_session, as_admin, molho, make_lot, company_a, admin_a
):
    """Inventory 27 · case 5: a lot expiring in 30 h."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=30)
    before = await client.get(LOTS_URL, params={"status": "expiring"}, headers=as_admin)
    assert before.json()["data"] == []

    await save_parameters(db_session, company_a, admin_a[0], expiring_soon_hours=48)

    listed = await client.get(LOTS_URL, params={"status": "expiring"}, headers=as_admin)
    summary = await client.get(f"{LOTS_URL}/summary", headers=as_admin)
    detail = await client.get(f"{LOTS_URL}/{lot.id}", headers=as_admin)
    assert [row["code"] for row in listed.json()["data"]] == ["OP-2026-001"]
    assert listed.json()["data"][0]["status"] == "expiring"
    assert summary.json()["data"]["expiring_count"] == 1
    assert detail.json()["data"]["status"] == "expiring"


async def test_other_company_keeps_the_default_window(
    client, db_session, as_admin_b, company_a, company_b, admin_a, make_item, make_category, make_lot
):
    """Inventory 27 · case 6."""
    await save_parameters(db_session, company_a, admin_a[0], expiring_soon_hours=48)
    category_b = await make_category(company_b, name="Bases")
    molho_b = await make_item(company_b, category_b, name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await make_lot(molho_b, code="OP-2026-002", quantity=1000, expires_in=30)

    response = await client.get(LOTS_URL, params={"status": "expiring"}, headers=as_admin_b)

    assert response.json()["data"] == []


async def test_a_list_reads_the_parameters_once(client, db_session, as_admin, make_item, add_balance):
    """Inventory 27 · case 7."""
    for index in range(20):
        await add_balance(await make_item(name=f"Item {index:02d}"), 1000)

    with count_queries(db_session) as statements:
        response = await client.get(ITEMS_URL, params={"page_size": 50}, headers=as_admin)

    assert len(response.json()["data"]) == 20
    assert sum("settings_parameter_versions" in statement for statement in statements) == 1


async def test_load_thresholds_without_version_returns_the_defaults(db_session, company_a):
    """Inventory 27 · case 8."""
    assert await load_thresholds(db_session, company_a.id) == InventoryThresholds(
        critical_ratio=D("0.5"), expiring_soon=timedelta(hours=24)
    )
