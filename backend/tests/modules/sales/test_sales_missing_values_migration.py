"""Migration of the revenue confirmation (Sales 31 §10, cases 24 and 25).

Runs on a scratch database of its own, local Postgres only (the pattern of test_sales_day_migration.py).
It leaves it at the previous revision; every run seeds a company of its own.
"""

import uuid
from decimal import Decimal

import psycopg
import pytest
from alembic import command
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows

PREVIOUS = "142cf00e0f31"
MIGRATION = "a77b57b483d2"
CHECKS = ("ck_sale_postings_missing_value_valid", "ck_sale_postings_value_confirmation_consistent")

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_revenue_confirmation_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _connect(url: str):
    return psycopg.connect(_admin_dsn(url), autocommit=True)


def _posting(conn, company, user, number: int, *, source: str, total: str | None, revenues: list[str | None]):
    columns = {
        "company_id": company, "created_by": user, "code_year": 2026, "code_number": number, "source": source,
        "period_start": "2026-02-01", "period_end": "2026-02-01", "created_by_name": "Admin",
        "total_revenue": total, "covered_revenue": total, "total_units": 1, "covered_units": 0,
    }  # fmt: skip
    if source == "file":
        columns |= {"file_name": "v.csv", "file_size": 1, "file_hash": uuid.uuid4().hex * 2, "uploaded_at": "2026-02-01T12:00:00Z"}
    posting = _insert(conn, "sale_postings", **columns)
    for position, revenue in enumerate(revenues, start=1):
        _insert(
            conn, "sale_posting_products", company_id=company, posting_id=posting, position=position,
            product_name=f"P{position}", quantity=1, target_kind="ignore", revenue=revenue,
        )  # fmt: skip
    return posting


def _seed(conn) -> uuid.UUID:
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    _posting(conn, company, user, 1, source="file", total="10.00", revenues=["10.00", None, None])
    _posting(conn, company, user, 2, source="file", total="30.00", revenues=["10.00", "20.00"])
    _posting(conn, company, user, 3, source="file", total=None, revenues=[None, None])
    _posting(conn, company, user, 4, source="manual", total="50.00", revenues=[None])
    return company


def _state(conn, company) -> list[tuple]:
    return _rows(
        conn,
        "SELECT total_revenue, covered_revenue FROM sale_postings WHERE company_id = %s ORDER BY code_number",
        company,
    )


def test_upgrade_counts_the_existing_products_without_value(scratch):
    """Case 24."""
    with _connect(scratch) as conn:
        company = _seed(conn)
        before = _state(conn, company)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with _connect(scratch) as conn:
            counts = _rows(
                conn,
                "SELECT missing_value_products, value_confirmed_at FROM sale_postings WHERE company_id = %s"
                " ORDER BY code_number",
                company,
            )
            assert counts == [(2, None), (0, None), (0, None), (0, None)]
            assert _state(conn, company) == before
            assert before[0] == (Decimal("10.00"), Decimal("10.00"))
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_drops_the_columns_and_keeps_the_postings(scratch):
    """Case 25."""
    with _connect(scratch) as conn:
        company = _seed(conn)
        before = _state(conn, company)
    _alembic(scratch, command.upgrade, MIGRATION)
    _alembic(scratch, command.downgrade, PREVIOUS)

    with _connect(scratch) as conn:
        assert _state(conn, company) == before
        columns = _rows(
            conn,
            "SELECT column_name FROM information_schema.columns WHERE (table_name = 'sale_postings' AND column_name IN"
            " ('missing_value_products', 'value_confirmed_at', 'value_confirmed_by', 'value_confirmed_by_name'))"
            " OR (table_name = 'sale_product_links' AND column_name = 'sold_without_value')",
        )
        assert columns == []
        checks = _rows(conn, "SELECT conname FROM pg_constraint WHERE conname = ANY(%s)", list(CHECKS))
        assert checks == []
