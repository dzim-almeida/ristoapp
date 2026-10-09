"""Constraints and triggers of the inventory tables."""

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from src.modules.inventory.database.model import InventoryAuditLog, InventoryCategory

pytestmark = pytest.mark.anyio


def _constraint(exc_info) -> str | None:
    return exc_info.value.orig.diag.constraint_name


def _category(company, user, *, name="Carnes", normalized="carnes") -> InventoryCategory:
    return InventoryCategory(
        company_id=company.id, created_by=user.id, name=name, normalized_name=normalized
    )


def _audit(company, user, **overrides) -> InventoryAuditLog:
    values = {
        "company_id": company.id,
        "created_by": user.id,
        "actor_name": "Admin A",
        "entity_type": "category",
        "entity_id": uuid.uuid4(),
        "item_id": None,
        "entity_name": "Carnes",
        "action": "create",
        "changes": None,
    }
    return InventoryAuditLog(**(values | overrides))


async def test_category_normalized_name_is_unique_per_company(db_session, company_a, admin_a):
    """Inventory 01 · case 05."""
    db_session.add(_category(company_a, admin_a[0]))
    await db_session.flush()

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_category(company_a, admin_a[0], name="CARNES"))
            await db_session.flush()

    assert _constraint(exc_info) == "uq_inventory_categories_company_normalized_name"


async def test_category_same_normalized_name_is_accepted_in_another_company(
    db_session, company_a, company_b, admin_a, admin_b
):
    """Inventory 01 · case 06."""
    db_session.add_all([_category(company_a, admin_a[0]), _category(company_b, admin_b[0])])
    await db_session.flush()


async def test_category_blank_name_is_refused(db_session, company_a, admin_a):
    """Inventory 01 · case 07."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_category(company_a, admin_a[0], name="", normalized=""))
            await db_session.flush()

    assert _constraint(exc_info) == "ck_inventory_categories_name_not_blank"


async def test_audit_log_unknown_entity_type_is_refused(db_session, company_a, admin_a):
    """Inventory 01 · case 08."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_audit(company_a, admin_a[0], entity_type="supplier"))
            await db_session.flush()

    assert _constraint(exc_info) == "ck_inventory_audit_logs_entity_type_valid"


async def test_audit_log_unknown_action_is_refused(db_session, company_a, admin_a):
    """Inventory 01 · case 09."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_audit(company_a, admin_a[0], action="purge"))
            await db_session.flush()

    assert _constraint(exc_info) == "ck_inventory_audit_logs_action_valid"


@pytest.mark.parametrize(
    ("statement", "operation"),
    [
        ("UPDATE inventory_audit_logs SET action = 'update' WHERE id = :id", "UPDATE"),
        ("DELETE FROM inventory_audit_logs WHERE id = :id", "DELETE"),
        ("TRUNCATE inventory_audit_logs", "TRUNCATE"),
    ],
)
async def test_audit_log_is_append_only(db_session, company_a, admin_a, statement, operation):
    """Inventory 01 · cases 10 to 12 (revision 1: ProgrammingError, not IntegrityError)."""
    entry = _audit(company_a, admin_a[0])
    db_session.add(entry)
    await db_session.flush()

    with pytest.raises(ProgrammingError) as exc_info:
        async with db_session.begin_nested():
            await db_session.execute(text(statement), {"id": entry.id} if ":id" in statement else {})

    assert f"{operation} on inventory_audit_logs is not allowed" in str(exc_info.value)


async def test_category_is_active_defaults_to_true(db_session, company_a, admin_a):
    """Inventory 01 · case 13."""
    category = _category(company_a, admin_a[0])
    db_session.add(category)
    await db_session.flush()
    await db_session.refresh(category, ["is_active"])

    assert category.is_active is True
