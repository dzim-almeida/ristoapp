"""Purchasing migration (Purchasing 01 §6.5 and §10, cases 15 and 16).

Runs on a scratch database of its own, local Postgres only (the pattern of test_suppliers_migration.py).
Each test leaves it at the previous revision.
"""

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _rows

PREVIOUS = "d301118bfa41"
MIGRATION = "345c6ac08893"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")

SCHEMA_SQL = """
SELECT 'column', table_name || '.' || column_name || ' ' || data_type || ' ' || is_nullable
FROM information_schema.columns WHERE table_schema = 'public'
UNION ALL SELECT 'constraint', conrelid::regclass::text || ' ' || conname || ' ' || pg_get_constraintdef(oid)
FROM pg_constraint WHERE connamespace = 'public'::regnamespace
UNION ALL SELECT 'index', indexdef FROM pg_indexes WHERE schemaname = 'public'
"""

TABLES = {"purchase_counters", "purchases", "purchase_deliveries", "purchase_items", "purchase_receipts"}


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_purchasing_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _schema(url: str) -> set[tuple]:
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        return set(_rows(conn, SCHEMA_SQL))


def test_upgrade_creates_the_five_tables_with_their_constraints_and_indexes(scratch):
    """Purchasing 01 · case 15."""
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            tables = {
                name
                for (name,) in _rows(
                    conn, "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_name LIKE 'purchase%%'"
                )
            }
            constraints = {name for (name,) in _rows(conn, "SELECT conname FROM pg_constraint")}
            indexes = {name: definition for name, definition in _rows(conn, "SELECT indexname, indexdef FROM pg_indexes")}
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)

    assert tables == TABLES
    assert {
        "uq_purchases_company_code", "uq_purchases_company_id", "ck_purchases_status_columns", "ck_purchases_status_valid",
        "uq_purchase_deliveries_company_id", "ck_purchase_deliveries_supplier_name", "fk_purchase_deliveries_supplier_suppliers",
        "uq_purchase_items_purchase_item", "uq_purchase_items_purchase_position", "ck_purchase_items_unit_or_package",
        "ck_purchase_items_missed_pending", "fk_purchase_items_item_inventory_items", "fk_purchase_items_missed_delivery_purchase_deliveries",
        "ck_purchase_receipts_reversal_columns", "uq_purchase_receipts_movement_id", "uq_purchase_receipts_replaces_receipt_id",
        "fk_purchase_receipts_delivery_purchase_deliveries",
    } <= constraints
    assert "UNIQUE" in indexes["uq_purchase_receipts_active_item"] and "WHERE" in indexes["uq_purchase_receipts_active_item"]
    assert {"ix_purchases_company_status_created", "ix_purchases_company_created", "ix_purchase_items_company_item"} <= set(indexes)


def test_downgrade_removes_the_tables_and_leaves_the_rest_of_the_schema_as_before(scratch):
    """Purchasing 01 · case 16 (schema diff against the revision before, `_shared` learning 2026-12-04)."""
    before = _schema(scratch)
    _alembic(scratch, command.upgrade, MIGRATION)
    assert _schema(scratch) != before

    _alembic(scratch, command.downgrade, PREVIOUS)

    assert _schema(scratch) == before
