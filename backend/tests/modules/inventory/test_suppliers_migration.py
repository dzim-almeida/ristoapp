"""Suppliers migration (Inventory 52 §6.8 and §10, cases 31 and 32).

Runs on a scratch database of its own, local Postgres only (the pattern of
test_item_groups_cmv_migration.py). Each test leaves it at the previous revision.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "da9b1aaa41cd"
MIGRATION = "285bc109e4a9"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")

SCHEMA_SQL = """
SELECT 'column', table_name || '.' || column_name || ' ' || data_type || ' ' || is_nullable
FROM information_schema.columns WHERE table_schema = 'public'
UNION ALL SELECT 'constraint', conrelid::regclass::text || ' ' || conname || ' ' || pg_get_constraintdef(oid)
FROM pg_constraint WHERE connamespace = 'public'::regnamespace
UNION ALL SELECT 'index', indexdef FROM pg_indexes WHERE schemaname = 'public'
"""


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_suppliers_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _schema(url: str) -> set[tuple]:
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        return set(_rows(conn, SCHEMA_SQL))


def test_upgrade_creates_the_tables_constraints_and_the_partial_primary_index(scratch):
    """Inventory 52 · case 31."""
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            tables = {
                name
                for (name,) in _rows(
                    conn, "SELECT table_name FROM information_schema.tables WHERE table_name IN ('suppliers', 'supplier_vendors')"
                )
            }
            constraints = {name for (name,) in _rows(conn, "SELECT conname FROM pg_constraint")}
            [(index_def,)] = _rows(conn, "SELECT indexdef FROM pg_indexes WHERE indexname = 'uq_supplier_vendors_primary'")
            user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
            company = _insert(conn, "companies", trade_name="Empresa")
            other = _insert(conn, "companies", trade_name="Outra")
            supplier = _insert(
                conn, "suppliers", company_id=company, created_by=user, name="Alvorada", normalized_name="alvorada"
            )
            with pytest.raises(psycopg.errors.ForeignKeyViolation):  # the composite key keeps one company
                _insert(
                    conn, "supplier_vendors", company_id=other, supplier_id=supplier, created_by=user,
                    name="Ana", normalized_name="ana", phone="11987654321",
                )  # fmt: skip
            conn.execute("DELETE FROM suppliers WHERE id = %s", [supplier])
            conn.execute("DELETE FROM companies WHERE id IN (%s, %s)", [company, other])
            conn.execute("DELETE FROM users WHERE id = %s", [user])
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)

    assert tables == {"suppliers", "supplier_vendors"}
    assert {
        "uq_suppliers_company_normalized_name",
        "uq_suppliers_company_id",
        "ck_suppliers_name_not_blank",
        "fk_supplier_vendors_supplier_suppliers",
        "ck_supplier_vendors_phone_digits",
        "ck_supplier_vendors_name_not_blank",
    } <= constraints
    assert "UNIQUE" in index_def and "WHERE is_primary" in index_def


def test_downgrade_removes_the_tables_and_leaves_the_rest_of_the_schema_as_before(scratch):
    """Inventory 52 · case 32 (schema diff against the revision before, `_shared` learning 2026-12-04)."""
    before = _schema(scratch)
    _alembic(scratch, command.upgrade, MIGRATION)
    assert _schema(scratch) != before

    _alembic(scratch, command.downgrade, PREVIOUS)

    assert _schema(scratch) == before
