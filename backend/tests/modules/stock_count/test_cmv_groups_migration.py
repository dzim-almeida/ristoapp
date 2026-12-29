"""Migration that lets a frozen group come from an item group (Stock-Count 38 §6.4, cases 09 and 10).

Runs on a scratch database of its own, local Postgres only (the pattern of test_closings_migration.py).
Each test leaves it at the previous revision; every run seeds a company of its own, so nothing is deleted.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "457aa0bc89c4"
MIGRATION = "da9b1aaa41cd"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_cmv_groups_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _seed(conn) -> dict[str, uuid.UUID]:
    """A company with a count group frozen in a count by groups."""
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    category = _insert(conn, "inventory_categories", name="Cat", normalized_name="cat", company_id=company, created_by=user)
    item_group = _insert(
        conn, "inventory_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos"
    )
    item = _insert(
        conn, "inventory_items", category_id=category, group_id=item_group, name="Arroz", normalized_name="arroz", base_unit="g", unit="kg",
        min_stock=0, max_stock=1000, company_id=company, created_by=user,
    )  # fmt: skip
    group = _insert(
        conn, "stock_count_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos",
        last_changed_by_name="Admin",
    )  # fmt: skip
    execution = _insert(
        conn, "stock_count_executions", code_number=1, scope="groups", modality="blind", status="in_progress",
        responsible_id=user, responsible_name="Admin", created_by_name="Admin", company_id=company, created_by=user,
        started_at="2026-02-01T09:00:00Z",
    )  # fmt: skip
    count_item = _insert(
        conn, "stock_count_items", execution_id=execution, item_id=item, position=0, item_name="Arroz", category_name="Cat",
        kind="raw", unit="kg", base_unit="g", company_id=company, status="pending",
    )  # fmt: skip
    frozen = _insert(
        conn, "stock_count_execution_groups", company_id=company, execution_id=execution, group_id=group, group_name="Secos",
        position=0,
    )  # fmt: skip
    _insert(
        conn, "stock_count_execution_group_items", company_id=company, execution_group_id=frozen, count_item_id=count_item,
        position=0,
    )  # fmt: skip
    return {"company": company, "execution": execution, "frozen": frozen, "count_item": count_item}


def _inventory_frozen(conn, ids) -> uuid.UUID:
    """A group frozen from an item group, as a complete count does after the migration."""
    frozen = _insert(
        conn, "stock_count_execution_groups", company_id=ids["company"], execution_id=ids["execution"],
        inventory_group_id=uuid.uuid4(), group_name="Bebidas", position=1,
    )  # fmt: skip
    _insert(
        conn, "stock_count_execution_group_items", company_id=ids["company"], execution_group_id=frozen,
        count_item_id=ids["count_item"], position=0,
    )  # fmt: skip
    return frozen


def test_upgrade_keeps_the_frozen_groups_and_accepts_an_item_group(scratch):
    """Case 09: the count group stays; a group frozen from an item group is accepted, both or none is not."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            (kept,) = _rows(conn, "SELECT group_id IS NOT NULL, inventory_group_id IS NULL FROM stock_count_execution_groups WHERE id = %s", ids["frozen"])
            assert kept == (True, True)
            _inventory_frozen(conn, ids)
            for values in ("NULL, NULL", "gen_random_uuid(), gen_random_uuid()"):
                with pytest.raises(psycopg.errors.CheckViolation):
                    conn.execute(
                        "INSERT INTO stock_count_execution_groups (id, company_id, execution_id, group_id, inventory_group_id, group_name, position) "
                        f"VALUES (gen_random_uuid(), %s, %s, {values}, 'X', 5)",
                        [ids["company"], ids["execution"]],
                    )
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_drops_the_groups_of_the_complete_counts_and_keeps_the_items(scratch):
    """Case 10: the count goes back to one list; the count group and the items stay."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        _inventory_frozen(conn, ids)

    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        groups = _rows(conn, "SELECT group_name FROM stock_count_execution_groups WHERE execution_id = %s", ids["execution"])
        assert groups == [("Secos",)]
        assert _rows(conn, "SELECT count(*) FROM stock_count_items WHERE execution_id = %s", ids["execution"]) == [(1,)]
        links = _rows(conn, "SELECT count(*) FROM stock_count_execution_group_items WHERE company_id = %s", ids["company"])
        assert links == [(1,)]
        (column,) = _rows(
            conn,
            "SELECT is_nullable FROM information_schema.columns WHERE table_name = 'stock_count_execution_groups' AND column_name = 'group_id'",
        )
        assert column == ("NO",)
        assert _rows(conn, "SELECT 1 FROM information_schema.columns WHERE table_name = 'stock_count_execution_groups' AND column_name = 'inventory_group_id'") == []
