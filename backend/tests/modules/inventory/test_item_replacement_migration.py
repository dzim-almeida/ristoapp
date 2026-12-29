"""Item replacement migration (Inventory 62 §5). Runs on a scratch database of its own, local Postgres only
(the pattern of test_suppliers_migration.py). Each test leaves it at the previous revision."""

import uuid

import psycopg
import pytest
from alembic import command
from psycopg import errors as pg_errors
from sqlalchemy.engine import make_url

from tests.conftest import LOCAL_TEST_DATABASE_URL, TEST_DB, _admin_dsn, _ensure_local_database
from tests.modules.inventory.test_item_groups_migration import _alembic, _insert, _rows
from tests.modules.inventory.test_movements_supplier_migration import _schema, _seed_ledger

PREVIOUS = "4b7d2f9a6c13"
MIGRATION = "9c1e5a7f3b28"

pytestmark = pytest.mark.skipif(TEST_DB != "local", reason="the migration test needs the local Postgres")


@pytest.fixture
def scratch() -> str:
    url = (
        make_url(LOCAL_TEST_DATABASE_URL)
        .set(database="ristoapp_migration_replacement_test")
        .render_as_string(hide_password=False)
    )
    _ensure_local_database(url)
    _alembic(url, command.upgrade, PREVIOUS)  # a no-op when it is already there
    return url


def _new_item(conn, old: uuid.UUID) -> uuid.UUID:
    """Another item with the registration of the seeded one."""
    [row] = _rows(conn, "SELECT * FROM inventory_items WHERE id = %s", old)
    names = [column.name for column in conn.execute("SELECT * FROM inventory_items LIMIT 0").description]
    values = dict(zip(names, row, strict=True))
    for each in ("id", "sku", "normalized_sku", "created_at", "updated_at", "replaced_by_id"):
        values.pop(each, None)
    return _insert(conn, "inventory_items", **(values | {"name": "Novo", "normalized_name": "novo"}))


def _line(conn, first: uuid.UUID, item: uuid.UUID, **values) -> uuid.UUID:
    [(company, user)] = _rows(conn, "SELECT company_id, created_by FROM stock_movements WHERE id = %s", first)
    return _insert(
        conn, "stock_movements",
        **{
            "company_id": company, "created_by": user, "item_id": item, "input_unit": "g", "applied_factor": 1,
            "actor_name": "Admin", "movement_type": "unit_change", "input_quantity": 5, "quantity": 5,
            "balance_after": 5, "total_value": 10, "unit_cost": 2, "average_cost_after": 2, "reason": "Troca de unidade",
        } | values,
    )  # fmt: skip


def _link(conn, first: uuid.UUID, old: uuid.UUID, new: uuid.UUID, **values) -> uuid.UUID:
    [(company, user)] = _rows(conn, "SELECT company_id, created_by FROM stock_movements WHERE id = %s", first)
    return _insert(
        conn, "inventory_item_replacements",
        **{
            "company_id": company, "created_by": user, "old_item_id": old, "new_item_id": new, "old_name": "Antigo",
            "old_base_unit": "g", "new_base_unit": "un", "old_quantity": 1000, "new_quantity": 5, "from_balance": True,
            "transferred_value": 10, "review_token": uuid.uuid4().hex, "actor_name": "Admin",
        } | values,
    )  # fmt: skip


def _undo(url: str, items: list[uuid.UUID]) -> None:
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        conn.execute("DELETE FROM inventory_item_replacements WHERE old_item_id = ANY(%s)", [items])
        conn.execute("DELETE FROM inventory_items WHERE id = ANY(%s)", [items])
    _alembic(url, command.downgrade, PREVIOUS)


def test_the_shapes_the_locks_and_the_way_back(scratch):
    before = _schema(scratch)
    with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
        first = _seed_ledger(conn)
        [(old,)] = _rows(conn, "SELECT item_id FROM stock_movements WHERE id = %s", first)
    _alembic(scratch, command.upgrade, MIGRATION)
    items = [old]
    try:
        with psycopg.connect(_admin_dsn(scratch), autocommit=True) as conn:
            new = _new_item(conn, old)
            items.append(new)
            for wrong in ({"total_value": None}, {"unit_cost": None}, {"reason": None}):
                with pytest.raises(pg_errors.CheckViolation, match="unit_change_shape"):
                    _line(conn, first, new, **wrong)
            _line(conn, first, new)
            for wrong, name in (
                ({"new_item_id": old}, "two_items"),
                ({"new_base_unit": "g"}, "base_units_valid"),
                ({"new_quantity": 0}, "quantities_positive"),
                ({"transferred_value": -1}, "value_not_negative"),
            ):
                with pytest.raises(pg_errors.CheckViolation, match=name):
                    _link(conn, first, old, new, **wrong)
            _link(conn, first, old, new)
            with pytest.raises(pg_errors.UniqueViolation, match="old_item"):
                _link(conn, first, old, new)
            # An active item cannot be marked as replaced, and a marked one takes no line
            with pytest.raises(pg_errors.CheckViolation, match="replaced_is_locked"):
                conn.execute("UPDATE inventory_items SET replaced_by_id = %s WHERE id = %s", [new, old])
            conn.execute(
                "UPDATE inventory_items SET is_active = false, sku = NULL, normalized_sku = NULL, replaced_by_id = %s"
                " WHERE id = %s",
                [new, old],
            )
            with pytest.raises(pg_errors.RaiseException, match="was replaced"):
                _line(conn, first, old)
        with pytest.raises(RuntimeError, match="unit of measure was changed"):
            _alembic(scratch, command.downgrade, PREVIOUS)
    finally:
        _undo(scratch, items)
    assert _schema(scratch) == before
