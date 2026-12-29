"""Migration of Stock-Count 49 (§6.8, cases 18 and 19): the name, the card responsible and the routine archive mark.

Runs on a scratch database of its own, local Postgres only (the pattern of test_cmv_groups_migration.py). Each
test leaves it at the previous revision; every run seeds a company of its own, so nothing is deleted.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "7d6ec646cf40"
MIGRATION = "7b8f707fa0d9"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_remodel_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _seed(conn) -> dict[str, uuid.UUID]:
    """A company with one open count and one completed count, each with a frozen group, and a routine."""
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    group = _insert(
        conn, "stock_count_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos",
        last_changed_by_name="Admin",
    )  # fmt: skip
    ids = {"company": company, "user": user}
    for key, number, status, extra in (
        ("open", 1, "in_progress", {"started_at": "2026-02-01T09:00:00Z"}),
        (
            "done", 2, "completed",
            {
                "started_at": "2026-01-01T09:00:00Z", "submitted_at": "2026-01-01T10:00:00Z",
                "validated_at": "2026-01-01T11:00:00Z", "validated_by": user, "validated_by_name": "Admin",
            },
        ),
    ):  # fmt: skip
        execution = _insert(
            conn, "stock_count_executions", code_number=number, scope="groups", modality="blind", status=status,
            responsible_id=user, responsible_name="Admin", created_by_name="Admin", company_id=company,
            created_by=user, **extra,
        )  # fmt: skip
        ids[key] = execution
        ids[f"{key}_card"] = _insert(
            conn, "stock_count_execution_groups", company_id=company, execution_id=execution, group_id=group,
            group_name="Secos", position=0,
        )  # fmt: skip
    return ids


def test_upgrade_fills_only_the_cards_of_the_open_counts(scratch):
    """Case 18: no name is filled and no routine is archived."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            (open_card,) = _rows(conn, "SELECT responsible_id, responsible_name FROM stock_count_execution_groups WHERE id = %s", ids["open_card"])
            (done_card,) = _rows(conn, "SELECT responsible_id, responsible_name FROM stock_count_execution_groups WHERE id = %s", ids["done_card"])
            assert open_card == (ids["user"], "Admin")
            assert done_card == (None, None)
            assert _rows(conn, "SELECT count(*) FROM stock_count_executions WHERE company_id = %s AND name IS NOT NULL", ids["company"]) == [(0,)]
            assert _rows(conn, "SELECT count(*) FROM stock_count_routines WHERE archived_at IS NOT NULL") == [(0,)]
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_and_upgrade_again_go_back_to_the_same_schema(scratch):
    """Case 19."""
    _alembic(scratch, command.upgrade, MIGRATION)
    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, "SELECT 1 FROM information_schema.columns WHERE table_name = 'stock_count_executions' AND column_name = 'name'") == []

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            assert _rows(conn, "SELECT 1 FROM information_schema.columns WHERE table_name = 'stock_count_executions' AND column_name = 'name'") == [(1,)]
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)
