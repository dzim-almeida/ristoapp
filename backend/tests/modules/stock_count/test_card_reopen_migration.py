"""Migration of the event of a reopened card (Stock-Count 71 §10, case 15).

Runs on a scratch database of its own, local Postgres only (the pattern of test_sales_day_migration.py).
The test leaves it at the previous revision; every run seeds a company of its own.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert

PREVIOUS = "704806558b05"
MIGRATION = "a7d2c9f4b1e3"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_card_reopen_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _event(conn, event_type: str) -> uuid.UUID:
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    execution = _insert(
        conn, "stock_count_executions", code_number=1, kind="regular", scope="all", modality="blind",
        status="in_progress", responsible_id=user, responsible_name="Admin", created_by_name="Admin",
        company_id=company, created_by=user, started_at="2026-02-01T09:00:00Z",
    )  # fmt: skip
    return _insert(
        conn, "stock_count_events", company_id=company, created_by=user, execution_id=execution,
        event_type=event_type, actor_name="Admin",
    )  # fmt: skip


def test_the_downgrade_refuses_while_a_reopening_is_recorded(scratch):
    """Case 15."""
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        event = _event(conn, "card_reopened")
        _event(conn, "sales_day_set")  # the types of before stay accepted

        with pytest.raises(RuntimeError, match="reopened"):
            _alembic(scratch, command.downgrade, PREVIOUS)

        conn.execute("DELETE FROM stock_count_events WHERE id = %s", [event])
    _alembic(scratch, command.downgrade, PREVIOUS)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn, pytest.raises(psycopg.errors.CheckViolation):
        _event(conn, "card_reopened")
