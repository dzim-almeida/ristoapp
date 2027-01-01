"""Group color position migration (Inventory 66 §6.3 and §10, cases 11 to 13).

Runs on a scratch database of its own, local Postgres only (the pattern of
test_item_groups_cmv_migration.py). Each test leaves it at the previous revision; every run seeds
companies of its own, so nothing is deleted.
"""

import uuid
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "5d2b8e60f1a4"
MIGRATION = "e6a3c91d7f52"
START = datetime(2026, 12, 1, 12, tzinfo=UTC)

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")

COLUMN_SQL = (
    "SELECT data_type, is_nullable FROM information_schema.columns"
    " WHERE table_name = 'inventory_groups' AND column_name = 'color_position'"
)
CONSTRAINTS_SQL = "SELECT conname FROM pg_constraint WHERE conname LIKE '%%inventory_groups%%color_position%%' ORDER BY conname"
POSITIONS_SQL = "SELECT name, color_position FROM inventory_groups WHERE company_id = %s"


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_group_colors_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _company(conn, groups: list[tuple[str, int]], *, system: bool = False) -> dict:
    """A company with groups [(name, minutes after START)] and, on demand, "Produção" as the oldest."""
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    company = _insert(conn, "companies", trade_name="Empresa")
    own = {"company_id": company, "created_by": user}
    if system:
        _insert(conn, "inventory_groups", **own, name="Produção", normalized_name="producao", is_system=True, created_at=START)
    ids = {
        name: _insert(
            conn, "inventory_groups", **own, name=name, normalized_name=name.lower(), is_system=False,
            created_at=START + timedelta(minutes=minutes),
        )
        for name, minutes in groups
    }  # fmt: skip
    return {**own, "groups": ids}


# Eight groups of a single transaction, then four created later; written out of the order of the names
TWELVE = [(f"G{n:02d}", 0) for n in (8, 3, 1, 6, 2, 7, 5, 4)] + [("Zeta", 5), ("Alfa", 9), ("Beta", 7), ("Gama", 6)]
EXPECTED = {f"G{n:02d}": n for n in range(1, 9)} | {"Zeta": 9, "Gama": 10, "Beta": 11, "Alfa": 12, "Produção": None}


def test_upgrade_numbers_the_groups_by_creation_and_then_by_name(scratch):
    """Cases 11 and 12."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, COLUMN_SQL) == []
        big = _company(conn, TWELVE, system=True)
        small = _company(conn, [("Secos", 3), ("Bar", 1)])

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            assert _rows(conn, COLUMN_SQL) == [("integer", "YES")]
            assert dict(_rows(conn, POSITIONS_SQL, big["company_id"])) == EXPECTED
            assert dict(_rows(conn, POSITIONS_SQL, small["company_id"])) == {"Bar": 1, "Secos": 2}
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_removes_the_column_and_keeps_groups_and_items(scratch):
    """Case 13."""
    groups_sql = "SELECT id, name, is_system, counts_in_cmv, created_at FROM inventory_groups WHERE company_id = %s ORDER BY id"
    items_sql = "SELECT id, name, group_id FROM inventory_items WHERE company_id = %s"
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        seeded = _company(conn, [("Secos", 1), ("Bar", 2)], system=True)
        company = seeded["company_id"]
        own = {"company_id": company, "created_by": seeded["created_by"]}
        category = _insert(conn, "inventory_categories", **own, name="Grãos", normalized_name="graos")
        _insert(
            conn, "inventory_items", **own, category_id=category, group_id=seeded["groups"]["Secos"], name="Arroz",
            normalized_name="arroz", base_unit="g", unit="kg",
        )  # fmt: skip
        before = (_rows(conn, groups_sql, company), _rows(conn, items_sql, company))
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert len(_rows(conn, CONSTRAINTS_SQL)) == 2

    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, COLUMN_SQL) == []
        assert _rows(conn, CONSTRAINTS_SQL) == []
        assert (len(before[0]), len(before[1])) == (3, 1)
        assert (_rows(conn, groups_sql, company), _rows(conn, items_sql, company)) == before
