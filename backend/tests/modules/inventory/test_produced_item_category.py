"""Category of the produced item through the contract (Tech-spec 20 §6.6 and §10.5, cases 45 to 50)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryCategory, InventoryItem
from src.modules.inventory.public import (
    InventoryContractError,
    SemiPreparedRequest,
    create_semi_prepared,
    set_semi_prepared_category,
)
from src.modules.inventory.schemas.items import Unit
from tests.modules.inventory.conftest import insert_category

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


def _request(name: str = "Molho", category_name: str = "Bases") -> SemiPreparedRequest:
    return SemiPreparedRequest(
        name=name, unit=Unit.KG, min_stock=Decimal(1), max_stock=Decimal(10), initial_quantity=Decimal(0),
        unit_cost=None, category_name=category_name,
    )  # fmt: skip


async def _category_of(db_session, item_id) -> str:
    item = await db_session.get(InventoryItem, item_id)
    return (await db_session.get(InventoryCategory, item.category_id)).name


async def test_produced_item_in_the_category_of_its_sub_recipe(db_session, ctx, company_a):
    """Tech-spec 20 · cases 45 and 50."""
    info = await create_semi_prepared(db_session, ctx, _request())

    item = await db_session.get(InventoryItem, info.id)
    group = await repository.get_system_group(db_session, company_id=company_a.id)
    assert (await _category_of(db_session, info.id), item.group_id) == ("Bases", group.id)
    semi = await repository.find_category_by_normalized_name(
        db_session, company_id=company_a.id, normalized_name="semi-preparados"
    )
    assert semi is None


async def test_same_category_writes_nothing(db_session, ctx, company_a, audit_rows):
    """Tech-spec 20 · case 46."""
    info = await create_semi_prepared(db_session, ctx, _request())
    before = len(await audit_rows(company_a))

    await set_semi_prepared_category(db_session, ctx, info.id, "BASES")

    assert len(await audit_rows(company_a)) == before


async def test_purchased_item_or_of_another_company(db_session, ctx, make_item, company_b, make_category):
    """Tech-spec 20 · cases 47 and 48."""
    raw = await make_item(name="Farinha")
    other = await make_item(company_b, await make_category(company_b, name="Secos"), name="Outro", kind="semi_prepared")

    with pytest.raises(InventoryContractError):
        await set_semi_prepared_category(db_session, ctx, raw.id, "Bases")
    with pytest.raises(InventoryContractError, match="unknown item"):
        await set_semi_prepared_category(db_session, ctx, other.id, "Bases")


async def test_category_created_past_the_limit(db_session, ctx, company_a, admin_a):
    """Tech-spec 20 · case 49: the system creates it, as it did "Semi-preparados"."""
    for index in range(200):
        await insert_category(db_session, company_a, admin_a[0].id, name=f"Categoria {index}")

    info = await create_semi_prepared(db_session, ctx, _request(category_name="Bases"))

    count = await db_session.scalar(
        select(func.count()).select_from(InventoryCategory).where(InventoryCategory.company_id == company_a.id)
    )
    assert (count, await _category_of(db_session, info.id)) == (201, "Bases")
