"""Migration of Stock-Count 53 (§6.1, cases 09 and 10): every routine is archived, nothing is deleted.

Runs on a scratch database of its own, local Postgres only (the pattern of test_remodel_migration.py). Each test
leaves it at the previous revision; every run seeds a company of its own.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "3c9d2e51a7b4"
MIGRATION = "5e8a1d4b7c93"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_archive_routines_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _seed(conn) -> dict:
    """A company with an active and a paused routine, each with a group, and a count of the active one."""
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    group = _insert(
        conn, "stock_count_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos",
        last_changed_by_name="Admin",
    )  # fmt: skip
    routines = {}
    for status in ("active", "paused"):
        routine = _insert(
            conn, "stock_count_routines", company_id=company, created_by=user, name=f"Rotina {status}",
            normalized_name=f"rotina {status}", status=status, modality="blind", frequency="daily",
            starts_on="2026-01-01", scheduled_time="08:00", default_responsible_id=user, default_responsible_name="Admin",
            last_changed_by_name="Admin",
        )  # fmt: skip
        _insert(conn, "stock_count_routine_groups", company_id=company, routine_id=routine, group_id=group, position=0)
        routines[status] = routine
    execution = _insert(
        conn, "stock_count_executions", code_number=1, scope="routine", modality="blind", status="completed",
        responsible_id=user, responsible_name="Admin", created_by_name="Admin", company_id=company, created_by=user,
        routine_id=routines["active"], routine_name="Rotina active", scheduled_for="2026-02-01",
        started_at="2026-02-01T09:00:00Z", submitted_at="2026-02-01T10:00:00Z", validated_at="2026-02-01T11:00:00Z",
        validated_by=user, validated_by_name="Admin",
    )  # fmt: skip
    return {"company": company, "routines": routines, "execution": execution}


def test_upgrade_archives_every_routine_and_changes_nothing_else(scratch):
    """Case 09."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
        before = _rows(conn, "SELECT id, status FROM stock_count_routines WHERE company_id = %s ORDER BY status", ids["company"])
        assert _rows(conn, "SELECT count(*) FROM stock_count_routines WHERE company_id = %s AND archived_at IS NOT NULL", ids["company"]) == [(0,)]
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            company = ids["company"]
            assert _rows(conn, "SELECT count(*) FROM stock_count_routines WHERE company_id = %s AND archived_at IS NULL", company) == [(0,)]
            assert _rows(conn, "SELECT id, status FROM stock_count_routines WHERE company_id = %s ORDER BY status", company) == before
            assert _rows(conn, "SELECT count(*) FROM stock_count_routine_groups WHERE company_id = %s", company) == [(2,)]
            assert _rows(conn, "SELECT count(*) FROM stock_count_groups WHERE company_id = %s", company) == [(1,)]
            assert _rows(conn, "SELECT routine_id, routine_name FROM stock_count_executions WHERE id = %s", ids["execution"]) == [
                (ids["routines"]["active"], "Rotina active")
            ]
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_the_downgrade_does_not_touch_the_data(scratch):
    """Case 10: a no-op, the archive is a product decision and not a schema rollback."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, "SELECT count(*) FROM stock_count_routines WHERE company_id = %s AND archived_at IS NOT NULL", ids["company"]) == [(2,)]
