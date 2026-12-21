"""Purchase lists migration (Purchasing 10 §6.9 and §10, cases 54 and 55).

Runs on a scratch database of its own, local Postgres only (the pattern of test_purchasing_migration.py).
Each test leaves it at the revision before the migration. The `downgrade` erases every list (§6.9)."""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "345c6ac08893"
MIGRATION = "7d6ec646cf40"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")

SCHEMA_SQL = """
SELECT 'column', table_name || '.' || column_name || ' ' || data_type || ' ' || is_nullable
FROM information_schema.columns WHERE table_schema = 'public'
UNION ALL SELECT 'constraint', conrelid::regclass::text || ' ' || conname || ' ' || pg_get_constraintdef(oid)
FROM pg_constraint WHERE connamespace = 'public'::regnamespace
UNION ALL SELECT 'index', indexdef FROM pg_indexes WHERE schemaname = 'public'
"""

NEW_INDEXES = {
    "ix_purchase_lists_company_status", "ix_purchase_list_items_company_item", "ix_purchases_company_source_list",
    "ix_purchases_company_placed", "ix_purchase_items_company_supplier", "ix_purchase_receipts_company_active_received",
}  # fmt: skip


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_purchase_lists_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _schema(url: str) -> set[tuple]:
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        return set(_rows(conn, SCHEMA_SQL))


def _seed(conn) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """A user, a company and a placed-by-nobody draft of wave 2 (a draft needs no placed columns)."""
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    company = _insert(conn, "companies", trade_name="Empresa")
    purchase = _insert(
        conn, "purchases", company_id=company, created_by=user, created_by_name="Admin", code_number=1,
        name="Compra da onda 2", normalized_name="compra da onda 2", status="draft",
    )  # fmt: skip
    return user, company, purchase


def _clean(conn, user, company, *, lists: bool = True) -> None:
    conn.execute("DELETE FROM purchases WHERE company_id = %s", [company])
    if lists:
        conn.execute("DELETE FROM purchase_lists WHERE company_id = %s", [company])
    conn.execute("DELETE FROM companies WHERE id = %s", [company])
    conn.execute("DELETE FROM users WHERE id = %s", [user])


def test_upgrade_creates_the_tables_columns_constraints_and_indexes_and_keeps_the_old_purchases(scratch):
    """Case 54."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        user, company, purchase = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            tables = {
                name
                for (name,) in _rows(
                    conn, "SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'purchase_list%%'"
                )
            }
            constraints = {name for (name,) in _rows(conn, "SELECT conname FROM pg_constraint")}
            indexes = {name: definition for name, definition in _rows(conn, "SELECT indexname, indexdef FROM pg_indexes")}
            [row] = _rows(conn, "SELECT source_list_id, source_list_name, name FROM purchases WHERE id = %s", purchase)
            _clean(conn, user, company)
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)

    assert tables == {"purchase_lists", "purchase_list_items"}
    assert {
        "uq_purchase_lists_company_name", "uq_purchase_lists_company_id", "ck_purchase_lists_name_not_blank",
        "ck_purchase_lists_frequency_valid", "ck_purchase_lists_status_valid", "ck_purchase_lists_weekdays_match",
        "ck_purchase_lists_month_day_match", "fk_purchase_list_items_list_purchase_lists",
        "fk_purchase_list_items_item_inventory_items", "uq_purchase_list_items_list_item",
        "uq_purchase_list_items_list_position", "ck_purchases_source_list_copy", "fk_purchases_source_list_purchase_lists",
        "ck_purchases_status_valid", "ck_purchases_status_columns",
    } <= constraints  # the CHECKs of the purchase stay: nothing existing changes
    assert NEW_INDEXES <= set(indexes)
    for name in ("ix_purchases_company_source_list", "ix_purchases_company_placed", "ix_purchase_items_company_supplier"):
        assert "WHERE" in indexes[name]
    assert "'active'" in indexes["ix_purchase_receipts_company_active_received"]
    assert row == (None, None, "Compra da onda 2")


def test_downgrade_erases_the_lists_keeps_the_purchase_and_restores_the_schema(scratch):
    """Case 55 (schema diff against the revision before, `_shared` learning 2026-12-04)."""
    before = _schema(scratch)
    _alembic(scratch, command.upgrade, MIGRATION)
    assert _schema(scratch) != before
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        user, company, purchase = _seed(conn)
        purchase_list = _insert(
            conn, "purchase_lists", company_id=company, created_by=user, created_by_name="Admin", updated_by_name="Admin",
            name="Hortifruti", normalized_name="hortifruti", frequency="daily", starts_on="2026-12-19",
        )  # fmt: skip
        conn.execute(
            "UPDATE purchases SET source_list_id = %s, source_list_name = 'Hortifruti' WHERE id = %s", [purchase_list, purchase]
        )

    _alembic(scratch, command.downgrade, PREVIOUS)

    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            [(name,)] = _rows(conn, "SELECT name FROM purchases WHERE id = %s", purchase)
            columns = {
                column
                for (column,) in _rows(
                    conn, "SELECT column_name FROM information_schema.columns WHERE table_name = 'purchases'"
                )
            }
            tables = {
                table
                for (table,) in _rows(conn, "SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'purchase_list%%'")
            }
        assert (name, tables) == ("Compra da onda 2", set())
        assert not {"source_list_id", "source_list_name"} & columns
        assert _schema(scratch) == before
    finally:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            _clean(conn, user, company, lists=False)
