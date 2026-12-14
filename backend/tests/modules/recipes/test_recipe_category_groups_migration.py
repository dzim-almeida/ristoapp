"""Recipe category groups and the produced item resync (Tech-spec 20 §6.2 and §10.6, cases 51 to 53).

Scratch database of its own, local Postgres only; each test leaves it at the previous revision.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "e613dfa46e9b"  # Inventory 47
GROUPS = "ea03d8e7e882"
RESYNC = "ca51f522588d"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_recipe_groups_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _resync_steps() -> tuple[str, ...]:
    """The SQL of the data revision, read from its file (the versions folder is not a package)."""
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[3] / "alembic" / "versions" / "ca51f522588d_inventory_resync_produced_item_categories.py"
    spec = importlib.util.spec_from_file_location("resync_produced_item_categories", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.STEPS


class Seed:
    def __init__(self, conn) -> None:
        self.conn = conn
        self.user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
        self.company = _insert(conn, "companies", trade_name="Empresa")
        self.codes = 0

    def recipe_category(self, name: str) -> uuid.UUID:
        return _insert(
            self.conn, "recipe_categories", company_id=self.company, created_by=self.user, name=name,
            normalized_name=name.lower(),
        )  # fmt: skip

    def recipe(self, category, recipe_type: str, item=None) -> uuid.UUID:
        self.codes += 1
        extra = (
            {"inventory_item_id": item, "losses_cost": 0}
            if recipe_type == "sub_recipe"
            else {"additional_costs": 0, "other_fees": 0, "markup": 2, "menu_price": 10}
        )
        return _insert(
            self.conn, "recipes", company_id=self.company, created_by=self.user, code_number=self.codes,
            recipe_type=recipe_type, name=f"Ficha {self.codes}", normalized_name=f"ficha {self.codes}",
            category_id=category, yield_quantity=1, yield_unit="kg", yield_base=1000, portions=1, **extra,
        )  # fmt: skip


def test_upgrade_links_each_category_to_the_types_in_use(scratch):
    """Tech-spec 20 · case 51."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        s = Seed(conn)
        mixed, dishes, empty = s.recipe_category("Mista"), s.recipe_category("Pratos"), s.recipe_category("Vazia")
        group = _insert(conn, "inventory_groups", company_id=s.company, created_by=s.user, name="Produção", normalized_name="producao", is_system=True)
        stock = _insert(conn, "inventory_categories", company_id=s.company, created_by=s.user, name="Mista", normalized_name="mista")
        item = _insert(
            conn, "inventory_items", company_id=s.company, created_by=s.user, category_id=stock, group_id=group,
            name="Base", normalized_name="base", base_unit="g", unit="kg", kind="semi_prepared",
        )  # fmt: skip
        s.recipe(mixed, "final_dish")
        s.recipe(mixed, "final_dish")
        s.recipe(mixed, "sub_recipe", item)
        s.recipe(dishes, "final_dish")

    _alembic(scratch, command.upgrade, GROUPS)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            links = sorted(_rows(conn, "SELECT category_id, recipe_group FROM recipe_category_groups WHERE company_id = %s", s.company))
            assert links == sorted([(mixed, "dish"), (mixed, "production"), (dishes, "dish")])
            assert empty not in {category for category, _ in links}
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_resync_moves_the_produced_item_to_its_sub_recipe_category(scratch):
    """Tech-spec 20 · cases 52 and 53."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        s = Seed(conn)
        group = _insert(conn, "inventory_groups", company_id=s.company, created_by=s.user, name="Produção", normalized_name="producao", is_system=True)
        semi = _insert(conn, "inventory_categories", company_id=s.company, created_by=s.user, name="Semi-preparados", normalized_name="semi-preparados")
        _insert(conn, "inventory_group_categories", company_id=s.company, created_by=s.user, group_id=group, category_id=semi)
        item = _insert(
            conn, "inventory_items", company_id=s.company, created_by=s.user, category_id=semi, group_id=group,
            name="Fundo", normalized_name="fundo", base_unit="g", unit="kg", kind="semi_prepared",
        )  # fmt: skip
        s.recipe(s.recipe_category("Bases"), "sub_recipe", item)

    _alembic(scratch, command.upgrade, RESYNC)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        state = "SELECT c.name FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id WHERE i.id = %s"
        assert _rows(conn, state, item) == [("Bases",)]
        linked = _rows(
            conn,
            "SELECT c.name FROM inventory_group_categories l JOIN inventory_categories c ON c.id = l.category_id "
            "WHERE l.group_id = %s ORDER BY c.name",
            group,
        )
        assert linked == [("Bases",)]  # "Semi-preparados" went with its link
        # Idempotent: running the steps again changes nothing
        for step in _resync_steps():
            conn.execute(step)
        assert _rows(conn, state, item) == [("Bases",)]
        assert _rows(conn, "SELECT count(*) FROM inventory_group_categories WHERE group_id = %s", group) == [(1,)]

    _alembic(scratch, command.downgrade, PREVIOUS)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, "SELECT to_regclass('recipe_category_groups')") == [(None,)]
        assert _rows(conn, state, item) == [("Bases",)]  # the data revision does not undo
