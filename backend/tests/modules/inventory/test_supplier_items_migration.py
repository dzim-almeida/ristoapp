"""Supplier items migration (Inventory 53 §6.6 and §10, cases 29 and 30).

Runs on a scratch database of its own, local Postgres only (the pattern of
test_suppliers_migration.py). Each test leaves it at the previous revision.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows
from tests.modules.inventory.test_suppliers_migration import SCHEMA_SQL

PREVIOUS = "285bc109e4a9"
MIGRATION = "5f6c02bbb7de"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_supplier_items_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _schema(url: str) -> set[tuple]:
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        return set(_rows(conn, SCHEMA_SQL))


def _seed_item(conn) -> uuid.UUID:
    """A company with one item, as the production database has before the migration."""
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    company = _insert(conn, "companies", trade_name="Empresa")
    category = _insert(
        conn, "inventory_categories", company_id=company, created_by=user, name="Grãos", normalized_name="graos"
    )
    group = _insert(
        conn, "inventory_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos"
    )
    return _insert(
        conn, "inventory_items", company_id=company, created_by=user, category_id=category, group_id=group,
        name="Arroz", normalized_name="arroz", base_unit="g", unit="kg",
    )  # fmt: skip


def test_upgrade_with_existing_items_creates_the_constraint_tables_and_composite_keys(scratch):
    """Inventory 53 · case 29."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        _seed_item(conn)

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            tables = {
                name
                for (name,) in _rows(
                    conn,
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_name IN ('supplier_items', 'supplier_price_history')",
                )
            }
            constraints = {name for (name,) in _rows(conn, "SELECT conname FROM pg_constraint")}
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)

    assert tables == {"supplier_items", "supplier_price_history"}
    assert {
        "uq_inventory_items_company_id",
        "uq_supplier_items_supplier_item",
        "fk_supplier_items_supplier_suppliers",
        "fk_supplier_items_item_inventory_items",
        "fk_supplier_price_history_supplier_suppliers",
        "fk_supplier_price_history_item_inventory_items",
        "ck_supplier_items_price_positive",
        "ck_supplier_items_price_change_consistent",
        "ck_supplier_items_price_source_valid",
        "ck_supplier_price_history_price_positive",
        "ck_supplier_price_history_source_valid",
    } <= constraints


def test_downgrade_removes_the_tables_and_the_constraint_and_restores_the_schema(scratch):
    """Inventory 53 · case 30 (schema diff against the revision before)."""
    before = _schema(scratch)
    _alembic(scratch, command.upgrade, MIGRATION)
    assert _schema(scratch) != before

    _alembic(scratch, command.downgrade, PREVIOUS)

    assert _schema(scratch) == before
