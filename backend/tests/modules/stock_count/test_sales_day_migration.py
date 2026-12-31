"""Migration of the last day of sales of a closing (Stock-Count 59 §10, cases 24 to 26).

Runs on a scratch database of its own, local Postgres only (the pattern of test_cmv_groups_migration.py).
Each test leaves it at the previous revision; every run seeds a company of its own.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "e212c5a97d18"
MIGRATION = "c8ffefdd8a8c"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_sales_day_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _connect(url: str):
    return psycopg.connect(_admin_dsn(url), autocommit=True)


def _seed(conn) -> dict[str, uuid.UUID]:
    """A company with a closing and a regular count, both validated."""
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    common = {
        "scope": "all", "modality": "blind", "status": "completed", "responsible_id": user, "responsible_name": "Admin",
        "created_by_name": "Admin", "company_id": company, "created_by": user, "started_at": "2026-02-01T09:00:00Z",
        "submitted_at": "2026-02-01T10:00:00Z", "validated_at": "2026-02-01T11:00:00Z", "validated_by": user,
        "validated_by_name": "Admin",
    }  # fmt: skip
    closing = _insert(conn, "stock_count_executions", code_number=1, kind="closing", **common)
    regular = _insert(conn, "stock_count_executions", code_number=2, kind="regular", **common)
    return {"company": company, "user": user, "closing": closing, "regular": regular}


def _snapshot(conn, ids) -> list:
    return _rows(
        conn,
        "SELECT to_jsonb(e) - 'last_sales_day' FROM stock_count_executions e WHERE company_id = %s ORDER BY code_number",
        ids["company"],
    )


def _event(conn, ids) -> None:
    _insert(
        conn, "stock_count_events", company_id=ids["company"], created_by=ids["user"], execution_id=ids["closing"],
        event_type="sales_day_set", actor_name="Admin",
    )  # fmt: skip


def _forget(conn, ids) -> None:
    """Undo what a case recorded, so the scratch database can go back down."""
    conn.execute("UPDATE stock_count_executions SET last_sales_day = NULL WHERE company_id = %s", [ids["company"]])
    conn.execute(
        "DELETE FROM stock_count_events WHERE company_id = %s AND event_type = 'sales_day_set'", [ids["company"]]
    )


def test_upgrade_leaves_every_count_without_a_day(scratch):
    """Case 24."""
    with _connect(scratch) as conn:
        ids = _seed(conn)
        before = _snapshot(conn, ids)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with _connect(scratch) as conn:
            days = _rows(conn, "SELECT last_sales_day FROM stock_count_executions WHERE company_id = %s", ids["company"])
            assert days == [(None,), (None,)]
            assert _snapshot(conn, ids) == before
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_only_a_closing_takes_a_day(scratch):
    """Case 25."""
    with _connect(scratch) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with _connect(scratch) as conn:
            with pytest.raises(psycopg.errors.CheckViolation):
                conn.execute(
                    "UPDATE stock_count_executions SET last_sales_day = '2026-02-01' WHERE id = %s", [ids["regular"]]
                )
            conn.execute(
                "UPDATE stock_count_executions SET last_sales_day = '2026-02-01' WHERE id = %s", [ids["closing"]]
            )
            _forget(conn, ids)
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_refuses_while_a_day_is_recorded(scratch):
    """Case 26: with a day, with an event, and then goes down."""
    with _connect(scratch) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    with _connect(scratch) as conn:
        conn.execute("UPDATE stock_count_executions SET last_sales_day = '2026-02-01' WHERE id = %s", [ids["closing"]])
    try:
        with pytest.raises(RuntimeError, match="Cannot downgrade"):
            _alembic(scratch, command.downgrade, PREVIOUS)
        with _connect(scratch) as conn:
            _forget(conn, ids)
            _event(conn, ids)
        with pytest.raises(RuntimeError, match="Cannot downgrade"):
            _alembic(scratch, command.downgrade, PREVIOUS)
    finally:
        with _connect(scratch) as conn:
            _forget(conn, ids)
        _alembic(scratch, command.downgrade, PREVIOUS)

    with _connect(scratch) as conn:
        columns = _rows(
            conn,
            "SELECT 1 FROM information_schema.columns WHERE table_name = 'stock_count_executions'"
            " AND column_name = 'last_sales_day'",
        )
        assert columns == []
