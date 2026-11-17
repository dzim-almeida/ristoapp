"""Tech-spec 15: the recipe reads of the operational device, by TenantContext."""

import uuid
from decimal import Decimal
from dataclasses import dataclass

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.recipes import public

pytestmark = pytest.mark.anyio


@dataclass(frozen=True)
class ReadOnlyContext:
    """What the device reads with: no user (CORE-02)."""

    company_id: uuid.UUID
    role: str


def _cook(cook_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=cook_a[0].id, company_id=company_a.id, role=CompanyRole.COOK, name="Cozinheiro A")


@pytest.fixture
async def sauce(make_recipe, make_item, add_balance):
    tomato = await make_item(name="Tomate")
    await add_balance(tomato, 10000, Decimal("0.008"))
    return await make_recipe("Molho Rústico", recipe_type="sub_recipe", lines=[(tomato, 2000)])


async def test_recipe_list_reads_the_same_without_user(db_session, sauce, company_a, cook_a):
    """Tech-spec 15 · case 1."""
    query = public.ListRecipesQuery()

    by_device = await public.list_recipes(db_session, ReadOnlyContext(company_a.id, "cook"), query)
    by_cook = await public.list_recipes(db_session, _cook(cook_a, company_a), query)

    assert by_device == by_cook
    assert [row.name for row in by_device[0]] == ["Molho Rústico"]


async def test_recipe_detail_reads_the_same_without_user_and_hides_the_values(db_session, sauce, company_a, cook_a, admin_a):
    """Tech-spec 15 · case 2: the values hidden from the cook stay hidden."""
    by_device = await public.get_recipe_out(db_session, ReadOnlyContext(company_a.id, "cook"), sauce.id)
    by_cook = await public.get_recipe_out(db_session, _cook(cook_a, company_a), sauce.id)
    as_admin = await public.get_recipe_out(
        db_session, SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A"), sauce.id
    )

    assert by_device == by_cook
    assert by_device.model_dump() != as_admin.model_dump()  # the admin sees the values
    listed = (await public.list_recipes(db_session, ReadOnlyContext(company_a.id, "cook"), public.ListRecipesQuery()))[0][0]
    admin_listed = (
        await public.list_recipes(
            db_session,
            SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A"),
            public.ListRecipesQuery(),
        )
    )[0][0]
    assert listed.model_dump() != admin_listed.model_dump()


async def test_category_options_read_without_user(db_session, make_recipe_category, company_a, cook_a):
    """Tech-spec 15 · case 3."""
    await make_recipe_category(name="Molhos")

    by_device = await public.list_recipe_category_options(db_session, ReadOnlyContext(company_a.id, "cook"))

    assert by_device == await public.list_recipe_category_options(db_session, _cook(cook_a, company_a))
    assert "Molhos" in [option.name for option in by_device]


async def test_recipe_of_another_company_does_not_show(db_session, sauce, company_b):
    """Tech-spec 15 · case 4."""
    other = ReadOnlyContext(company_b.id, "cook")

    assert (await public.list_recipes(db_session, other, public.ListRecipesQuery()))[1] == 0
    with pytest.raises(Exception) as caught:
        await public.get_recipe_out(db_session, other, sauce.id)
    assert getattr(caught.value, "status_code", None) == 404
