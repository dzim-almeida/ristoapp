"""Item group models (Inventory 46 §10.1, cases 01 to 09)."""

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import (
    InventoryAuditLog,
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
)

pytestmark = pytest.mark.anyio


def _constraint(exc_info) -> str | None:
    return exc_info.value.orig.diag.constraint_name


def _group(company, user, *, name="Hortifrúti", normalized="hortifruti", **values) -> InventoryGroup:
    return InventoryGroup(
        company_id=company.id, created_by=user.id, name=name, normalized_name=normalized, **values
    )


async def test_group_name_is_unique_per_company(db_session, company_a, company_b, admin_a, admin_b):
    """Inventory 46 · case 01."""
    db_session.add(_group(company_a, admin_a[0], color_position=1))
    db_session.add(_group(company_b, admin_b[0], color_position=1))
    await db_session.flush()  # another company: accepted

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_group(company_a, admin_a[0], name="HORTIFRUTI", color_position=2))
            await db_session.flush()

    assert _constraint(exc_info) == "uq_inventory_groups_company_normalized_name"


async def test_group_blank_name_is_refused(db_session, company_a, admin_a):
    """Inventory 46 · case 02."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_group(company_a, admin_a[0], name="", normalized="", color_position=1))
            await db_session.flush()

    assert _constraint(exc_info) == "ck_inventory_groups_name_not_blank"


async def test_only_one_system_group_per_company(db_session, company_a, company_b, admin_a, admin_b):
    """Inventory 46 · case 03."""
    db_session.add(_group(company_a, admin_a[0], name="Produção", normalized="producao", is_system=True))
    db_session.add(_group(company_b, admin_b[0], name="Produção", normalized="producao", is_system=True))
    await db_session.flush()

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_group(company_a, admin_a[0], name="Outro", normalized="outro", is_system=True))
            await db_session.flush()

    assert _constraint(exc_info) == "uq_inventory_groups_company_system"


async def test_group_is_not_system_by_default(db_session, company_a, admin_a):
    """Inventory 46 · case 04."""
    group = _group(company_a, admin_a[0], color_position=1)
    db_session.add(group)
    await db_session.flush()
    await db_session.refresh(group)

    assert group.is_system is False


async def test_same_link_twice_is_refused(db_session, make_item_group, make_category, link_group_category):
    """Inventory 46 · case 05."""
    group = await make_item_group(name="Hortifrúti")
    category = await make_category(name="Folhas")
    await link_group_category(group, category)

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await link_group_category(group, category)

    assert _constraint(exc_info) == "uq_inventory_group_categories_group_category"


async def test_group_with_items_cannot_be_deleted(db_session, make_item_group, make_item):
    """Inventory 46 · case 06."""
    group = await make_item_group(name="Secos")
    await make_item(group=group)

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await db_session.delete(group)
            await db_session.flush()

    assert _constraint(exc_info) == "fk_inventory_items_group_id_inventory_groups"


async def _links_of(db_session, **where) -> int:
    stmt = select(func.count()).select_from(InventoryGroupCategory).filter_by(**where)
    return await db_session.scalar(stmt)


async def test_deleting_a_group_takes_its_links_and_keeps_the_categories(
    db_session, make_item_group, make_category, link_group_category
):
    """Inventory 46 · case 07."""
    group = await make_item_group(name="Hortifrúti")
    folhas, frutas = await make_category(name="Folhas"), await make_category(name="Frutas")
    await link_group_category(group, folhas)
    await link_group_category(group, frutas)

    await db_session.delete(group)
    await db_session.flush()

    assert await _links_of(db_session, group_id=group.id) == 0
    ids = set(await db_session.scalars(select(InventoryCategory.id).where(InventoryCategory.id.in_([folhas.id, frutas.id]))))
    assert ids == {folhas.id, frutas.id}


async def test_deleting_a_category_takes_its_links_and_keeps_the_groups(
    db_session, make_item_group, make_category, link_group_category
):
    """Inventory 46 · case 08."""
    first, second = await make_item_group(name="G1"), await make_item_group(name="G2")
    category = await make_category(name="Molhos")
    await link_group_category(first, category)
    await link_group_category(second, category)

    await db_session.delete(category)
    await db_session.flush()

    assert await _links_of(db_session, category_id=category.id) == 0
    ids = set(await db_session.scalars(select(InventoryGroup.id).where(InventoryGroup.id.in_([first.id, second.id]))))
    assert ids == {first.id, second.id}


def _audit(company, user, entity_type: str) -> InventoryAuditLog:
    return InventoryAuditLog(
        company_id=company.id,
        created_by=user.id,
        actor_name="Admin A",
        entity_type=entity_type,
        entity_id=uuid.uuid4(),
        entity_name="Hortifrúti",
        action="create",
    )


async def test_audit_log_accepts_the_group_entity_type(db_session, company_a, admin_a):
    """Inventory 46 · case 09."""
    db_session.add(_audit(company_a, admin_a[0], "group"))
    await db_session.flush()

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_audit(company_a, admin_a[0], "supplier"))
            await db_session.flush()

    assert _constraint(exc_info) == "ck_inventory_audit_logs_entity_type_valid"
