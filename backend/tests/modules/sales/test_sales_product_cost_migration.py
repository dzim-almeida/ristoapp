"""Product costs migration (Sales 23 §6.2 and §10, cases 12 and 13).

Runs on a scratch database of its own, local Postgres only (the pattern of
test_item_groups_cmv_migration.py). Each test leaves it at the previous revision; every run seeds a
company of its own, so nothing is deleted.
"""

import uuid
from datetime import date

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "9c1e5a7f3b28"
MIGRATION = "5d2b8e60f1a4"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")

COLUMNS_SQL = (
    "SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name ="
    " 'sale_posting_products' AND column_name IN ('unit_cost', 'menu_price', 'missing_cost') ORDER BY column_name"
)
CHECK_SQL = "SELECT 1 FROM pg_constraint WHERE conname = 'ck_sale_posting_products_cost_columns_consistent'"
PRODUCTS_SQL = (
    "SELECT position, product_name, quantity, target_kind, recipe_id, item_id FROM sale_posting_products"
    " WHERE posting_id = %s ORDER BY position"
)


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_product_costs_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _seed(conn) -> uuid.UUID:
    """A posting with a dish, a resale item and an ignored product."""
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    company = _insert(conn, "companies", trade_name="Empresa")
    own = {"company_id": company, "created_by": user}
    category = _insert(conn, "inventory_categories", **own, name="Bebidas", normalized_name="bebidas")
    group = _insert(conn, "inventory_groups", **own, name="Bar", normalized_name="bar", is_system=False)
    item = _insert(
        conn, "inventory_items", **own, category_id=category, group_id=group, name="Coca", normalized_name="coca",
        base_unit="un", unit="un",
    )  # fmt: skip
    recipe_category = _insert(conn, "recipe_categories", **own, name="Pizzas", normalized_name="pizzas")
    recipe = _insert(
        conn, "recipes", **own, code_number=1, recipe_type="final_dish", name="Pizza", normalized_name="pizza",
        category_id=recipe_category, yield_quantity=1, yield_unit="un", yield_base=1, portions=1, labor_cost=0,
        additional_costs=0, other_fees=0, markup=2, menu_price=42,
    )  # fmt: skip
    posting = _insert(
        conn, "sale_postings", **own, code_year=2026, code_number=1, status="confirmed", source="manual",
        period_start=date(2026, 12, 1), period_end=date(2026, 12, 1), created_by_name="Admin", total_units=3,
        covered_units=2,
    )  # fmt: skip
    for position, (name, target) in enumerate(
        (
            ("Pizza", {"target_kind": "recipe", "recipe_id": recipe, "recipe_code": "REC-001", "recipe_name": "Pizza"}),
            ("Coca", {"target_kind": "resale_item", "item_id": item}),
            ("Taxa", {"target_kind": "ignore"}),
        ),
        start=1,
    ):
        _insert(
            conn, "sale_posting_products", company_id=company, posting_id=posting, position=position, product_name=name,
            quantity=1, **target,
        )  # fmt: skip
    return posting


def test_upgrade_leaves_the_old_postings_without_cost(scratch):
    """Case 12."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, COLUMNS_SQL) == []
        posting = _seed(conn)
        before = _rows(conn, PRODUCTS_SQL, posting)

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            assert _rows(conn, COLUMNS_SQL) == [
                ("menu_price", "numeric", "YES"),
                ("missing_cost", "boolean", "YES"),
                ("unit_cost", "numeric", "YES"),
            ]
            assert _rows(conn, CHECK_SQL) == [(1,)]
            costs = "SELECT unit_cost, menu_price, missing_cost FROM sale_posting_products WHERE posting_id = %s"
            assert _rows(conn, costs, posting) == [(None, None, None)] * 3
            assert _rows(conn, PRODUCTS_SQL, posting) == before
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_removes_the_columns_and_keeps_the_postings(scratch):
    """Case 13."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        posting = _seed(conn)
        before = _rows(conn, PRODUCTS_SQL, posting)
    _alembic(scratch, command.upgrade, MIGRATION)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        conn.execute(
            "UPDATE sale_posting_products SET unit_cost = 8.47, menu_price = 42, missing_cost = false"
            " WHERE posting_id = %s AND target_kind = 'recipe'",
            [posting],
        )

    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert _rows(conn, COLUMNS_SQL) == []
        assert _rows(conn, CHECK_SQL) == []
        assert len(before) == 3
        assert _rows(conn, PRODUCTS_SQL, posting) == before
