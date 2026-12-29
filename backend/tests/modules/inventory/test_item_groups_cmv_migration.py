"""Group CMV flag migration (Inventory 50 §6.6 and §10, cases 15 and 16).

Runs on a scratch database of its own, local Postgres only (the pattern of
test_item_groups_migration.py). Each test leaves it at the previous revision; every run seeds a
company of its own, so nothing is deleted.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "ca51f522588d"
MIGRATION = "457aa0bc89c4"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")

COLUMN_SQL = (
    "SELECT data_type, is_nullable, column_default FROM information_schema.columns "
    "WHERE table_name = 'inventory_groups' AND column_name = 'counts_in_cmv'"
)


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_group_cmv_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _seed(conn) -> dict:
    """A company with two groups (one is the system group) and an item in each."""
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    company = _insert(conn, "companies", trade_name="Empresa")
    category = _insert(
        conn, "inventory_categories", company_id=company, created_by=user, name="Grãos", normalized_name="graos"
    )
    groups = {
        "Secos": _insert(
            conn, "inventory_groups", company_id=company, created_by=user, name="Secos", normalized_name="secos",
            is_system=False,
        ),
        "Produção": _insert(
            conn, "inventory_groups", company_id=company, created_by=user, name="Produção",
            normalized_name="producao", is_system=True,
        ),
    }  # fmt: skip
    items = {
        name: _insert(
            conn, "inventory_items", company_id=company, created_by=user, category_id=category, group_id=group_id,
            name=name, normalized_name=name.lower(), base_unit="g", unit="kg",
        )
        for name, group_id in (("Arroz", groups["Secos"]), ("Molho", groups["Produção"]))
    }  # fmt: skip
    return {"company": company, "groups": groups, "items": items}


def _group_names(conn, company) -> dict[str, bool]:
    return dict(_rows(conn, "SELECT name, is_system FROM inventory_groups WHERE company_id = %s", company))


def test_upgrade_creates_the_column_marked_for_every_group(scratch):
    """Inventory 50 · case 15 (L1: every group starts marked, the system one included)."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, COLUMN_SQL) == []
        ids = _seed(conn)

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            [(data_type, nullable, default)] = _rows(conn, COLUMN_SQL)
            assert (data_type, nullable, default) == ("boolean", "NO", "true")
            flags = dict(
                _rows(conn, "SELECT name, counts_in_cmv FROM inventory_groups WHERE company_id = %s", ids["company"])
            )
            assert flags == {"Secos": True, "Produção": True}
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_removes_the_column_and_keeps_groups_and_items(scratch):
    """Inventory 50 · case 16."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
        groups_before = _group_names(conn, ids["company"])
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        conn.execute("UPDATE inventory_groups SET counts_in_cmv = false WHERE name = 'Secos'")

    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, COLUMN_SQL) == []
        assert _group_names(conn, ids["company"]) == groups_before == {"Secos": False, "Produção": True}
        items = _rows(
            conn, "SELECT name, group_id FROM inventory_items WHERE company_id = %s ORDER BY name", ids["company"]
        )
        assert items == [("Arroz", ids["groups"]["Secos"]), ("Molho", ids["groups"]["Produção"])]
