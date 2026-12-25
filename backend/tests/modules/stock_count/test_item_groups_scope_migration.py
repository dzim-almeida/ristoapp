"""Migration of Stock-Count 52 (§6.5, case 21): the `item_groups` scope of an execution.

Runs on a scratch database of its own, local Postgres only (the pattern of test_remodel_migration.py). The test
leaves it at the previous revision; every run seeds a company of its own, and deletes only the row it made with the
new scope, because the downgrade refuses to run while a count holds it (it never erases data).
"""

import uuid

import psycopg
import pytest
from alembic import command
from psycopg import errors
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "7b8f707fa0d9"
MIGRATION = "3c9d2e51a7b4"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_item_groups_scope_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _execution(conn, company, user, number: int, scope: str) -> uuid.UUID:
    return _insert(
        conn, "stock_count_executions", code_number=number, scope=scope, modality="blind", status="draft",
        responsible_id=user, responsible_name="Admin", created_by_name="Admin", company_id=company, created_by=user,
    )  # fmt: skip


def test_the_item_groups_scope_is_accepted_and_the_old_scopes_stay_valid(scratch):
    """Case 21."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        company = _insert(conn, "companies", trade_name="Empresa")
        user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
        old = {scope: _execution(conn, company, user, number, scope) for number, scope in enumerate(("categories", "groups"), 1)}
        with pytest.raises(errors.CheckViolation):
            _execution(conn, company, user, 3, "item_groups")  # the previous schema does not know it
    _alembic(scratch, command.upgrade, MIGRATION)
    created = None
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            created = _execution(conn, company, user, 3, "item_groups")
            kept = _rows(conn, "SELECT scope FROM stock_count_executions WHERE id = ANY(%s) ORDER BY scope", list(old.values()))
            assert kept == [("categories",), ("groups",)]
            assert _rows(conn, "SELECT scope FROM stock_count_executions WHERE id = %s", created) == [("item_groups",)]
            with pytest.raises(errors.CheckViolation):
                _execution(conn, company, user, 4, "unknown")
    finally:
        if created is not None:
            with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
                conn.execute("DELETE FROM stock_count_executions WHERE id = %s", (created,))
        _alembic(scratch, command.downgrade, PREVIOUS)
