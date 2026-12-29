"""Supplier on the ledger migration (Inventory 54 §6.8 and §10, cases 35 and 36).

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

PREVIOUS = "5f6c02bbb7de"
MIGRATION = "d301118bfa41"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_movement_supplier_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _schema(url: str) -> set[tuple]:
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        return set(_rows(conn, SCHEMA_SQL))


def _seed_ledger(conn) -> uuid.UUID:
    """A company with an item and one line in the ledger, as production has before the migration."""
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    company = _insert(conn, "companies", trade_name="Empresa")
    category = _insert(
        conn, "inventory_categories", company_id=company, created_by=user, name="Grãos", normalized_name="graos"
    )
    group = _insert(conn, "inventory_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos")
    item = _insert(
        conn, "inventory_items", company_id=company, created_by=user, category_id=category, group_id=group,
        name="Arroz", normalized_name="arroz", base_unit="g", unit="kg",
    )  # fmt: skip
    return _insert(
        conn, "stock_movements", company_id=company, created_by=user, item_id=item, movement_type="initial_balance",
        input_quantity=1000, input_unit="g", applied_factor=1, quantity=1000, balance_after=1000, actor_name="Admin",
    )  # fmt: skip


def test_upgrade_with_ledger_lines_adds_a_null_column_and_the_new_constraints(scratch):
    """Inventory 54 · case 35."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        line = _seed_ledger(conn)

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            [(supplier_id,)] = _rows(conn, "SELECT supplier_id FROM stock_movements WHERE id = %s", line)
            constraints = {name for (name,) in _rows(conn, "SELECT conname FROM pg_constraint")}
            [(origin_check,)] = _rows(
                conn,
                "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'ck_stock_movements_origin_valid'",
            )
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)

    assert supplier_id is None
    assert {
        "fk_stock_movements_supplier_suppliers",
        "ck_stock_movements_supplier_only_on_purchase",
        "ck_stock_movements_purchasing_origin_types",
    } <= constraints
    assert "purchasing" in origin_check


def test_downgrade_without_purchasing_lines_restores_the_schema(scratch):
    """Inventory 54 · case 36 (schema diff against the revision before)."""
    before = _schema(scratch)
    _alembic(scratch, command.upgrade, MIGRATION)
    assert _schema(scratch) != before

    _alembic(scratch, command.downgrade, PREVIOUS)

    assert _schema(scratch) == before
