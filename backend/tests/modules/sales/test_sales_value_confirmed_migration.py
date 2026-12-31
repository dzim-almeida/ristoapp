"""Migration of the saved answer about the value columns (Sales 30 §6.5).

Runs on a scratch database of its own, local Postgres only (the pattern of test_sales_day_migration.py).
It leaves it at the previous revision; every run seeds a company of its own.
"""

import uuid

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "c8ffefdd8a8c"
MIGRATION = "142cf00e0f31"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_value_confirmed_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def test_a_saved_profile_starts_unconfirmed_and_goes_down(scratch):
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        company = _insert(conn, "companies", trade_name="Empresa")
        user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
        _insert(
            conn, "sale_column_profiles", company_id=company, created_by=user, code_column="codigo",
            name_column="nome", quantity_column="quantidade", price_column="valor",
        )  # fmt: skip
    profile = "SELECT price_column, value_confirmed FROM sale_column_profiles WHERE company_id = %s"
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            assert _rows(conn, profile, company) == [("valor", False)]
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        columns = _rows(
            conn,
            "SELECT 1 FROM information_schema.columns WHERE table_name = 'sale_column_profiles'"
            " AND column_name = 'value_confirmed'",
        )
        assert columns == []
