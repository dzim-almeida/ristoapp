"""Item groups migration (Inventory 46 §6.2 and §10.4, cases 60 to 62).

Runs on a scratch database of its own (D12), local Postgres only: the migration cannot run on
the schema the other tests share. Each test leaves it at the previous revision; every run seeds
companies of its own, so nothing is deleted.
"""

import os
import uuid

import psycopg
import pytest
from alembic.config import Config
from sqlalchemy.engine import make_url

from alembic import command
from tests.conftest import (
    ALEMBIC_INI,
    LOCAL_TEST_DATABASE_URL,
    TEST_DB,
    _admin_dsn,
    _ensure_local_database,
)

PREVIOUS = "a5ec30c7b330"
MIGRATION = "097ca7dd5579"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


def _alembic(url: str, action, revision: str) -> None:
    from src.core.config import get_settings

    os.environ["DATABASE_URL"] = url
    os.environ["DATABASE_URL_MIGRATIONS"] = url
    get_settings.cache_clear()
    try:
        action(Config(str(ALEMBIC_INI)), revision)
    finally:
        os.environ["DATABASE_URL"] = LOCAL_TEST_DATABASE_URL
        os.environ["DATABASE_URL_MIGRATIONS"] = ""
        get_settings.cache_clear()


def _insert(conn, table: str, **values) -> uuid.UUID:
    values.setdefault("id", uuid.uuid4())
    marks = ", ".join(["%s"] * len(values))
    conn.execute(f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})", list(values.values()))
    return values["id"]


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_groups_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


class Seeder:
    def __init__(self, conn) -> None:
        self.conn = conn
        self.user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
        self.codes = 0

    def company(self) -> uuid.UUID:
        return _insert(self.conn, "companies", trade_name="Empresa")

    def category(self, company, name: str, normalized: str, *, active: bool = True) -> uuid.UUID:
        return _insert(
            self.conn, "inventory_categories", company_id=company, created_by=self.user, name=name,
            normalized_name=normalized, is_active=active,
        )  # fmt: skip

    def item(self, company, category, name: str, *, kind: str = "raw") -> uuid.UUID:
        return _insert(
            self.conn, "inventory_items", company_id=company, created_by=self.user, category_id=category, name=name,
            normalized_name=name.lower(), base_unit="g", unit="kg", kind=kind,
        )  # fmt: skip

    def sub_recipe(self, company, item, recipe_category) -> None:
        self.codes += 1
        _insert(
            self.conn, "recipes", company_id=company, created_by=self.user, code_number=self.codes,
            recipe_type="sub_recipe", name=f"Ficha {self.codes}", normalized_name=f"ficha {self.codes}",
            category_id=recipe_category, yield_quantity=1, yield_unit="kg", yield_base=1000, portions=1,
            inventory_item_id=item, losses_cost=0,
        )  # fmt: skip

    def recipe_category(self, company, name: str, normalized: str) -> uuid.UUID:
        return _insert(
            self.conn, "recipe_categories", company_id=company, created_by=self.user, name=name,
            normalized_name=normalized,
        )  # fmt: skip


def _seed(conn) -> dict:
    """The seed of §10.4: three companies."""
    s = Seeder(conn)
    one, two, three = s.company(), s.company(), s.company()
    ids: dict = {"companies": (one, two, three), "items": {}}
    laticinios = s.category(one, "Laticínios", "laticinios")
    carnes = s.category(one, "Carnes", "carnes", active=False)
    s.category(one, "Vazia", "vazia")
    producao = s.category(one, "Produção", "producao")
    producao_comprados = s.category(one, "Produção (comprados)", "producao (comprados)")
    molhos = s.category(one, "Molhos", "molhos")
    semi_one = s.category(one, "Semi-preparados", "semi-preparados")
    ids["semi_one"] = semi_one
    for name, category in [
        ("Leite", laticinios), ("Queijo", laticinios), ("Alcatra", carnes), ("Fubá", producao),
        ("Polvilho", producao_comprados), ("Extrato", molhos),
    ]:  # fmt: skip
        ids["items"][name] = (s.item(one, category, name), category)
    rc_molhos = s.recipe_category(one, "Molhos", "molhos")
    rc_bases = s.recipe_category(one, "Bases", "bases")
    for name, recipe_category in [("Molho vermelho", rc_molhos), ("Fundo escuro", rc_bases)]:
        item = s.item(one, semi_one, name, kind="semi_prepared")
        s.sub_recipe(one, item, recipe_category)
        ids["items"][name] = (item, semi_one)
    ids["items"]["Órfão"] = (s.item(one, semi_one, "Órfão", kind="semi_prepared"), semi_one)

    semi_two = s.category(two, "Semi-preparados", "semi-preparados")
    item = s.item(two, semi_two, "Caldo", kind="semi_prepared")
    s.sub_recipe(two, item, s.recipe_category(two, "Bases", "bases"))
    ids["items"]["Caldo"] = (item, semi_two)

    upper = s.category(three, "PRODUÇÃO", "producao")
    ids["items"]["Goma"] = (s.item(three, upper, "Goma"), upper)
    return ids


def _rows(conn, sql: str, *params) -> list[tuple]:
    return conn.execute(sql, list(params)).fetchall()


def _state(conn, ids) -> dict:
    """Per item: (group name, group is_system, category name)."""
    rows = _rows(
        conn,
        """
        SELECT i.name, g.name, g.is_system, c.name FROM inventory_items i
        JOIN inventory_groups g ON g.id = i.group_id JOIN inventory_categories c ON c.id = i.category_id
        WHERE i.company_id = ANY(%s)
        """,
        list(ids["companies"]),
    )
    return {name: (group, system, category) for name, group, system, category in rows}


def check_upgraded(url: str, ids) -> None:
    one, two, three = ids["companies"]
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        groups = {
            company: sorted((name, system) for name, system in _rows(
                conn, "SELECT name, is_system FROM inventory_groups WHERE company_id = %s", company
            ))  # fmt: skip
            for company in ids["companies"]
        }
        assert groups[one] == [
            ("Carnes", False), ("Laticínios", False), ("Molhos", False), ("Produção", True),
            ("Produção (comprados)", False),
        ]  # fmt: skip
        assert groups[two] == [("Produção", True)]
        assert groups[three] == [("PRODUÇÃO (comprados)", False)]

        assert _state(conn, ids) == {
            "Leite": ("Laticínios", False, "Laticínios"),
            "Queijo": ("Laticínios", False, "Laticínios"),
            "Alcatra": ("Carnes", False, "Carnes"),
            "Fubá": ("Produção (comprados)", False, "Produção"),
            "Polvilho": ("Produção (comprados)", False, "Produção (comprados)"),
            "Extrato": ("Molhos", False, "Molhos"),
            "Molho vermelho": ("Produção", True, "Molhos"),
            "Fundo escuro": ("Produção", True, "Bases"),
            "Órfão": ("Produção", True, "Semi-preparados"),
            "Caldo": ("Produção", True, "Bases"),
            "Goma": ("PRODUÇÃO (comprados)", False, "PRODUÇÃO"),
        }
        links = sorted(_rows(
            conn,
            """
            SELECT g.name, c.name FROM inventory_group_categories l JOIN inventory_groups g ON g.id = l.group_id
            JOIN inventory_categories c ON c.id = l.category_id WHERE l.company_id = ANY(%s)
            """,
            list(ids["companies"]),
        ))  # fmt: skip
        assert links == sorted([
            ("Laticínios", "Laticínios"), ("Carnes", "Carnes"), ("Produção (comprados)", "Produção"),
            ("Produção (comprados)", "Produção (comprados)"), ("Molhos", "Molhos"), ("Produção", "Molhos"),
            ("Produção", "Bases"), ("Produção", "Semi-preparados"), ("Produção", "Bases"),
            ("PRODUÇÃO (comprados)", "PRODUÇÃO"),
        ])  # fmt: skip
        semi = _rows(conn, "SELECT company_id FROM inventory_categories WHERE normalized_name = 'semi-preparados' AND company_id = ANY(%s)", list(ids["companies"]))  # fmt: skip
        assert [row[0] for row in semi] == [one]  # kept by the orphan; gone in company 2
        audits = _rows(conn, "SELECT count(*) FROM inventory_audit_logs WHERE company_id = ANY(%s)", list(ids["companies"]))
        assert audits == [(0,)]
        changed = _rows(
            conn,
            "SELECT count(*) FROM inventory_items WHERE company_id = ANY(%s) AND updated_at <> created_at",
            list(ids["companies"]),
        )
        assert changed == [(0,)]  # the SQL updates leave updated_at as it was


def test_upgrade_creates_groups_links_and_moves_the_produced_items(scratch):
    """Inventory 46 · case 60."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        check_upgraded(scratch, ids)
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_removes_the_groups_and_restores_the_system_category(scratch):
    """Inventory 46 · case 61."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
        before = _rows(conn, "SELECT count(*) FROM inventory_items WHERE company_id = ANY(%s)", list(ids["companies"]))
    _alembic(scratch, command.upgrade, MIGRATION)
    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        tables = _rows(conn, "SELECT to_regclass('inventory_groups'), to_regclass('inventory_group_categories')")
        assert tables == [(None, None)]
        column = _rows(conn, "SELECT 1 FROM information_schema.columns WHERE table_name = 'inventory_items' AND column_name = 'group_id'")
        assert column == []
        (check,) = _rows(conn, "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'ck_inventory_audit_logs_entity_type_valid'")
        assert "conservation_mode" in check[0] and "'group'" not in check[0]
        categories = dict(_rows(
            conn,
            "SELECT i.name, c.name FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id WHERE i.company_id = ANY(%s)",
            list(ids["companies"]),
        ))  # fmt: skip
        for name in ("Molho vermelho", "Fundo escuro", "Órfão", "Caldo"):
            assert categories[name] == "Semi-preparados"
        for name in ("Leite", "Alcatra", "Fubá", "Polvilho", "Extrato", "Goma"):
            assert categories[name] == {"Fubá": "Produção", "Goma": "PRODUÇÃO", "Leite": "Laticínios",
                                        "Alcatra": "Carnes", "Polvilho": "Produção (comprados)",
                                        "Extrato": "Molhos"}[name]  # fmt: skip
        bases = _rows(conn, "SELECT count(*) FROM inventory_categories WHERE normalized_name = 'bases' AND company_id = %s", ids["companies"][0])
        assert bases == [(1,)]  # the category created by the upgrade stays
        after = _rows(conn, "SELECT count(*) FROM inventory_items WHERE company_id = ANY(%s)", list(ids["companies"]))
        assert after == before


def test_downgrade_refuses_with_group_audit_history(scratch):
    """Inventory 46 · case 62 (D6)."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    entry = uuid.uuid4()
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            company = ids["companies"][0]
            user = _rows(conn, "SELECT created_by FROM inventory_items WHERE company_id = %s LIMIT 1", company)[0][0]
            _insert(
                conn, "inventory_audit_logs", id=entry, company_id=company, created_by=user, actor_name="Admin",
                entity_type="group", entity_id=uuid.uuid4(), entity_name="Grupo", action="create",
            )  # fmt: skip

        with pytest.raises(Exception, match="inventory groups have audit history; refusing to downgrade"):
            _alembic(scratch, command.downgrade, PREVIOUS)
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            assert _rows(conn, "SELECT version_num FROM alembic_version") == [(MIGRATION,)]
    finally:
        with psycopg.connect(_admin_dsn(scratch)) as conn:  # one transaction, as purge_company
            conn.execute("ALTER TABLE inventory_audit_logs DISABLE TRIGGER USER")
            conn.execute("DELETE FROM inventory_audit_logs WHERE id = %s", [entry])
            conn.execute("ALTER TABLE inventory_audit_logs ENABLE TRIGGER USER")
        _alembic(scratch, command.downgrade, PREVIOUS)
