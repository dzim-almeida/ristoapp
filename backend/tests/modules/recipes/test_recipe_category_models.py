"""Constraints of the recipe_categories table (Tech-spec 01 §6.3)."""

import pytest
from sqlalchemy.exc import IntegrityError

from src.modules.recipes.database.model import RecipeCategory

pytestmark = pytest.mark.anyio


def _constraint(exc_info) -> str | None:
    return exc_info.value.orig.diag.constraint_name


def _category(company, user, *, name="Massas", normalized="massas") -> RecipeCategory:
    return RecipeCategory(company_id=company.id, created_by=user.id, name=name, normalized_name=normalized)


async def test_normalized_name_is_unique_per_company(db_session, company_a, company_b, admin_a, admin_b):
    """Tech-spec 01 · case 23."""
    db_session.add(_category(company_a, admin_a[0]))
    await db_session.flush()

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_category(company_a, admin_a[0], name="MASSAS"))
            await db_session.flush()

    assert _constraint(exc_info) == "uq_recipe_categories_company_normalized_name"
    db_session.add(_category(company_b, admin_b[0]))
    await db_session.flush()


async def test_blank_name_is_refused(db_session, company_a, admin_a):
    """Tech-spec 01 · case 24."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            db_session.add(_category(company_a, admin_a[0], name="", normalized=""))
            await db_session.flush()

    assert _constraint(exc_info) == "ck_recipe_categories_name_not_blank"
