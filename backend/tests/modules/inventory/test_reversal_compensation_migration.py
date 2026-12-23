"""Reversal compensation migration (Transactions 25 §5 and §10, cases 22 and 23).

Runs on a scratch database of its own, local Postgres only (the pattern of test_suppliers_migration.py).
Each test leaves it at the previous revision.
"""

import uuid

import psycopg
import pytest
from alembic import command
from psycopg import errors as pg_errors
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows
from tests.modules.inventory.test_movements_supplier_migration import _schema, _seed_ledger

PREVIOUS = "e3a91c5d7b20"
MIGRATION = "4b7d2f9a6c13"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    """The scratch database at the revision before the migration."""
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_compensation_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _line(conn, first: uuid.UUID, **values) -> uuid.UUID:
    """One more line in the ledger of the seeded one."""
    [(company, user, item)] = _rows(
        conn, "SELECT company_id, created_by, item_id FROM stock_movements WHERE id = %s", first
    )
    return _insert(
        conn, "stock_movements",
        **{"company_id": company, "created_by": user, "item_id": item, "input_unit": "g", "applied_factor": 1, "actor_name": "Admin"},
        **values,
    )  # fmt: skip


ADJUSTMENT = {
    "movement_type": "cost_adjustment", "input_quantity": 0, "quantity": 0, "balance_after": 0, "total_value": 1,
    "reason": "Compensação do estorno",
}  # fmt: skip


def test_the_shape_of_a_compensation(scratch):
    """Case 22, and an adjustment written before the migration goes through."""
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        first = _seed_ledger(conn)
        _line(conn, first, **ADJUSTMENT, unit_cost=2, average_cost_after=2)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            reversal = _line(
                conn, first, movement_type="reversal", reversal_of_id=first, input_quantity=-1000, quantity=-1000, balance_after=0
            )
            # Without a link the cost is still required; with it, the cost may be missing
            with pytest.raises(pg_errors.CheckViolation, match="cost_adjustment_shape"):
                _line(conn, first, **ADJUSTMENT)
            with pytest.raises(pg_errors.CheckViolation, match="cost_adjustment_shape"):
                _line(conn, first, **(ADJUSTMENT | {"reason": None}), compensates_id=reversal)
            with pytest.raises(pg_errors.CheckViolation, match="cost_adjustment_shape"):
                _line(conn, first, **ADJUSTMENT, compensates_id=reversal, unit_cost=2)
            with pytest.raises(pg_errors.CheckViolation, match="cost_adjustment_shape"):
                _line(conn, first, **(ADJUSTMENT | {"quantity": 1}), compensates_id=reversal)
            with pytest.raises(pg_errors.CheckViolation, match="compensates_only_cost_adjustment"):
                _line(
                    conn, first, movement_type="purchase", input_quantity=1, quantity=1, balance_after=1, compensates_id=reversal
                )
            _line(conn, first, **ADJUSTMENT, compensates_id=reversal)
            with pytest.raises(pg_errors.UniqueViolation, match="uq_stock_movements_compensates_id"):
                _line(conn, first, **ADJUSTMENT, compensates_id=reversal)
    finally:
        _undo(scratch, first)


def _undo(url: str, first: uuid.UUID) -> None:
    """Drops the seeded item with its lines (the only deletion the ledger lets through) and goes back."""
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        conn.execute("DELETE FROM inventory_items WHERE id = (SELECT item_id FROM stock_movements WHERE id = %s)", [first])
    _alembic(url, command.downgrade, PREVIOUS)


def test_the_downgrade_refuses_a_compensation_and_undoes_the_rest(scratch):
    """Case 23."""
    before = _schema(scratch)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        first = _seed_ledger(conn)
    _alembic(scratch, command.upgrade, MIGRATION)
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            reversal = _line(
                conn, first, movement_type="reversal", reversal_of_id=first, input_quantity=-1000, quantity=-1000, balance_after=0
            )
            _line(conn, first, **ADJUSTMENT, compensates_id=reversal)
        with pytest.raises(RuntimeError, match="compensations"):
            _alembic(scratch, command.downgrade, PREVIOUS)
    finally:
        _undo(scratch, first)
    assert _schema(scratch) == before
