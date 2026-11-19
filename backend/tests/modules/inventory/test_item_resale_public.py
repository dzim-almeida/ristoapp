"""Resale items through the public contract (Inventory 24 §10, cases 15 to 17 and 19)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryAuditLog
from src.modules.inventory.public import InventoryContractError, get_stock_items, mark_resale

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def no_commit(db_session, monkeypatch):
    async def refuse() -> None:
        raise AssertionError("the inventory contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


async def _audits(db_session, item_id) -> list[InventoryAuditLog]:
    return list(await db_session.scalars(select(InventoryAuditLog).where(InventoryAuditLog.entity_id == item_id)))


async def test_mark_resale_marks_and_audits(db_session, ctx, make_item, no_commit):
    """Case 15."""
    item = await make_item(name="Refrigerante lata", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(60))

    mark = await mark_resale(db_session, ctx, item.id)

    assert (mark.item_id, mark.name, mark.changed) == (item.id, "Refrigerante lata", True)
    await db_session.refresh(item)
    assert item.is_resale is True
    [row] = await _audits(db_session, item.id)
    assert (row.action, row.actor_name, row.changes) == ("update", "Admin A", {"is_resale": {"from": False, "to": True}})


async def test_mark_resale_is_idempotent(db_session, ctx, make_item):
    """Case 16."""
    item = await make_item(name="Refrigerante lata")
    await mark_resale(db_session, ctx, item.id)

    again = await mark_resale(db_session, ctx, item.id)

    assert again.changed is False
    assert len(await _audits(db_session, item.id)) == 1


@pytest.mark.parametrize("case", ["semi_prepared", "inactive", "unknown", "company_b"])
async def test_mark_resale_refuses(case, db_session, ctx, make_item, company_b):
    """Case 17."""
    if case == "semi_prepared":
        item_id = (await make_item(name="Molho", kind="semi_prepared")).id
    elif case == "inactive":
        item_id = (await make_item(name="Suco", is_active=False)).id
    elif case == "unknown":
        item_id = uuid.uuid4()
    else:
        item_id = (await make_item(company_b, name="Cerveja B")).id
    before = await db_session.scalar(select(func.count()).select_from(InventoryAuditLog))

    with pytest.raises(InventoryContractError):
        await mark_resale(db_session, ctx, item_id)

    assert await db_session.scalar(select(func.count()).select_from(InventoryAuditLog)) == before


async def test_stock_items_carry_the_flag_and_the_minimum(db_session, ctx, make_item):
    """Case 19 (revisions 1 and 3)."""
    marked = await make_item(name="Refrigerante lata", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(60), is_resale=True)
    plain = await make_item(name="Farinha")

    infos = await get_stock_items(db_session, ctx, [marked.id, plain.id])

    assert (infos[marked.id].is_resale, infos[marked.id].min_stock) == (True, Decimal(10))
    assert (infos[plain.id].is_resale, infos[plain.id].min_stock) == (False, Decimal(5000))


async def test_stock_items_carry_the_category_name(db_session, ctx, make_item, make_category):
    """Inventory 24 revision 5 (Sales 05 revision 2): the review shows the item's category."""
    drinks = await make_category(name="Bebidas")
    coca = await make_item(category=drinks, name="Coca Lata")

    info = (await get_stock_items(db_session, ctx, [coca.id]))[coca.id]

    assert info.category == "Bebidas"
