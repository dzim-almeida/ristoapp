"""Closing cycles migration (Stock-Count 29 §10, cases 21 and 22).

Runs on a scratch database next to the test one (local Postgres only): the migration cannot run on
the schema the other tests share. The scratch database is created once and each test leaves it at
the previous revision; every run seeds a company of its own, so nothing is deleted.
"""

import os
import uuid

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

from tests.conftest import ALEMBIC_INI, LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database

PREVIOUS = "76c98ea50f7d"
MIGRATION = "92cabb983d32"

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
    url = make_url(LOCAL_TEST_DATABASE_URL).set(database="ristoapp_migration_test").render_as_string(hide_password=False)
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _seed(conn) -> dict[str, uuid.UUID]:
    """A company with 2 items and four completed executions: `all` (its second item excluded), `all`
    reversed, one by groups and a routine of every item."""
    company = _insert(conn, "companies", trade_name="Empresa")
    user = _insert(conn, "users", email=f"{uuid.uuid4()}@example.com", name="Admin", password_hash="x")
    category = _insert(conn, "inventory_categories", name="Cat", normalized_name="cat", company_id=company, created_by=user)
    items = [
        _insert(
            conn, "inventory_items", category_id=category, name=name, normalized_name=name.lower(), base_unit="g",
            unit="kg", min_stock=0, max_stock=1000, company_id=company, created_by=user,
        )
        for name in ("Arroz", "Feijao")
    ]  # fmt: skip
    routine = _insert(
        conn, "stock_count_routines", company_id=company, created_by=user, name="Todos", normalized_name="todos",
        default_responsible_id=user, default_responsible_name="Admin", modality="blind", frequency="daily",
        starts_on="2026-01-01", scheduled_time="08:00", status="active", last_changed_by_name="Admin", all_items=True,
    )  # fmt: skip
    ids: dict[str, uuid.UUID] = {"company": company}
    cases = [("all", "all", False, None), ("reversed", "all", True, None), ("groups", "groups", False, None), ("routine", "routine", False, routine)]
    for number, (key, scope, reversed_, routine_id) in enumerate(cases, start=1):
        extra = {"routine_id": routine_id, "routine_name": "Todos", "scheduled_for": "2026-02-01"} if routine_id else {}
        if reversed_:
            extra |= {"reversed_at": "2026-02-02T10:00:00Z", "reversed_by": user, "reversed_by_name": "Admin", "reversal_reason": "Motivo do estorno"}
        execution = _insert(
            conn, "stock_count_executions", code_number=number, scope=scope, modality="blind", status="completed",
            responsible_id=user, responsible_name="Admin", created_by_name="Admin", company_id=company, created_by=user,
            started_at="2026-02-01T09:00:00Z", submitted_at="2026-02-01T10:00:00Z", validated_at="2026-02-01T11:00:00Z",
            validated_by=user, validated_by_name="Admin", **extra,
        )  # fmt: skip
        ids[key] = execution
        for position, item in enumerate(items):
            excluded = key == "all" and position == 1
            exclusion = (
                {"excluded_at": "2026-02-01T09:30:00Z", "excluded_by": user, "excluded_by_name": "Admin", "excluded_reason": "Sem estoque"}
                if excluded
                else {}
            )
            _insert(
                conn, "stock_count_items", execution_id=execution, item_id=item, position=position, item_name=f"Item {position}",
                category_name="Cat", kind="raw", unit="kg", base_unit="g", company_id=company,
                status="excluded" if excluded else "counted", **exclusion,
            )  # fmt: skip
    return ids


def check_upgraded(url: str, ids: dict[str, uuid.UUID]) -> None:
    """What the upgrade did to the seeded data (case 21)."""
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        kinds = dict(conn.execute("SELECT id, kind FROM stock_count_executions WHERE company_id = %s", [ids["company"]]).fetchall())
        assert (kinds[ids["all"]], kinds[ids["reversed"]], kinds[ids["groups"]], kinds[ids["routine"]]) == (
            "closing", "closing", "regular", "closing",
        )  # fmt: skip
        rows = conn.execute(
            "SELECT closing_execution_id, measured_by_execution_id FROM stock_count_closing_items WHERE company_id = %s",
            [ids["company"]],
        ).fetchall()
        measured = {
            key: sorted((row[1] for row in rows if row[0] == ids[key]), key=lambda value: value is None)
            for key in ("all", "reversed", "groups", "routine")
        }
        assert len(rows) == 6  # three closings, two items each; none for the one by groups
        assert measured["all"] == [ids["all"], None]  # the excluded item has no measurement
        assert measured["reversed"] == [None, None]  # a reversed closing measured nothing
        assert measured["routine"] == [ids["routine"], ids["routine"]]
        assert measured["groups"] == []


def test_upgrade_classifies_the_existing_counts_and_records_who_measured_each_item(scratch):
    """Case 21."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)

    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        check_upgraded(scratch, ids)
    finally:
        _alembic(scratch, command.downgrade, PREVIOUS)


def test_downgrade_removes_the_table_the_indexes_and_the_columns(scratch):
    """Case 22."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        ids = _seed(conn)
    _alembic(scratch, command.upgrade, MIGRATION)

    _alembic(scratch, command.downgrade, PREVIOUS)

    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        assert conn.execute("SELECT to_regclass('stock_count_closing_items')").fetchone()[0] is None
        columns = {row[0] for row in conn.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'stock_count_executions'").fetchall()}
        assert not {"kind", "closing_execution_id"} & columns
        indexes = {row[0] for row in conn.execute("SELECT indexname FROM pg_indexes WHERE tablename = 'stock_count_executions'").fetchall()}
        assert not {"uq_stock_count_executions_open_closing", "uq_stock_count_executions_open_late"} & indexes
        count = conn.execute("SELECT count(*) FROM stock_count_executions WHERE company_id = %s", [ids["company"]]).fetchone()[0]
        assert count == 4  # the counts themselves stay
