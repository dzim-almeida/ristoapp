"""Required item group migration (Inventory 47 §6.1 and §10.7, cases 52 to 54).

Runs on a scratch database of its own (D11), local Postgres only. Each test leaves it at the
previous revision; every run seeds companies of its own, so nothing is deleted.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "097ca7dd5579"
MIGRATION = "e613dfa46e9b"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_groups47_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _base(conn) -> tuple[uuid.UUID, uuid.UUID]:
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    return _insert(conn, "companies", trade_name="Empresa"), user


def _category(conn, company, user, name: str) -> uuid.UUID:
    return _insert(
        conn, "inventory_categories", company_id=company, created_by=user, name=name, normalized_name=name.lower()
    )


def _item(conn, company, user, name: str, *, category=None, group=None, kind: str = "raw") -> uuid.UUID:
    return _insert(
        conn, "inventory_items", company_id=company, created_by=user, category_id=category, group_id=group,
        name=name, normalized_name=name.lower(), base_unit="g", unit="kg", kind=kind,
    )  # fmt: skip


def _group(conn, company, user, name: str, *, system: bool = False) -> uuid.UUID:
    return _insert(
        conn, "inventory_groups", company_id=company, created_by=user, name=name, normalized_name=name.lower(),
        is_system=system,
    )  # fmt: skip


def _nullable(conn, column: str) -> bool:
    (row,) = _rows(
        conn,
        "SELECT is_nullable FROM information_schema.columns WHERE table_name = 'inventory_items' AND column_name = %s",
        column,
    )
    return row[0] == "YES"


def test_upgrade_fills_the_items_left_without_a_group(scratch):
    """Inventory 47 · case 52."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        company, user = _base(conn)
        bebidas, secos, semi = (_category(conn, company, user, name) for name in ("Bebidas", "Secos", "Semi-preparados"))
        mercearia = _group(conn, company, user, "Mercearia")
        _insert(conn, "inventory_group_categories", company_id=company, created_by=user, group_id=mercearia, category_id=secos)
        loose = _item(conn, company, user, "Suco", category=bebidas)
        grouped = _item(conn, company, user, "Arroz", category=secos, group=mercearia)
        produced = _item(conn, company, user, "Molho", category=semi, kind="semi_prepared")

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            groups = dict(_rows(conn, "SELECT i.id, g.name FROM inventory_items i JOIN inventory_groups g ON g.id = i.group_id WHERE i.company_id = %s", company))  # fmt: skip
            assert groups == {loose: "Bebidas", grouped: "Mercearia", produced: "Produção"}
            system = _rows(conn, "SELECT is_system FROM inventory_groups WHERE company_id = %s AND name = 'Produção'", company)
            assert system == [(True,)]
            links = sorted(_rows(
                conn,
                "SELECT g.name, c.name FROM inventory_group_categories l JOIN inventory_groups g ON g.id = l.group_id "
                "JOIN inventory_categories c ON c.id = l.category_id WHERE l.company_id = %s",
                company,
            ))  # fmt: skip
            assert links == [("Bebidas", "Bebidas"), ("Mercearia", "Secos"), ("Produção", "Semi-preparados")]
            assert (_nullable(conn, "group_id"), _nullable(conn, "category_id")) == (False, True)
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_gives_back_a_category_from_the_group(scratch):
    """Inventory 47 · case 53."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        company, user = _base(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        mercearia = _group(conn, company, user, "Mercearia")
        system = _group(conn, company, user, "Produção", system=True)
        raw = _item(conn, company, user, "Arroz", group=mercearia)
        produced = _item(conn, company, user, "Molho", group=system, kind="semi_prepared")

    _alembic(scratch, command.downgrade, PREVIOUS)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        categories = dict(_rows(conn, "SELECT i.id, c.name FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id WHERE i.company_id = %s", company))  # fmt: skip
        assert categories == {raw: "Mercearia", produced: "Semi-preparados"}
        links = sorted(_rows(
            conn,
            "SELECT g.name, c.name FROM inventory_group_categories l JOIN inventory_groups g ON g.id = l.group_id "
            "JOIN inventory_categories c ON c.id = l.category_id WHERE l.company_id = %s",
            company,
        ))  # fmt: skip
        assert links == [("Mercearia", "Mercearia"), ("Produção", "Semi-preparados")]
        assert (_nullable(conn, "group_id"), _nullable(conn, "category_id")) == (True, False)


def test_downgrade_reuses_an_existing_category(scratch):
    """Inventory 47 · case 54."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        company, user = _base(conn)
        existing = _category(conn, company, user, "Mercearia")
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        _item(conn, company, user, "Arroz", group=_group(conn, company, user, "Mercearia"))

    _alembic(scratch, command.downgrade, PREVIOUS)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, "SELECT id FROM inventory_categories WHERE company_id = %s", company) == [(existing,)]
        assert _rows(conn, "SELECT category_id FROM inventory_items WHERE company_id = %s", company) == [(existing,)]
