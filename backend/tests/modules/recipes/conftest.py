"""Fixtures of the recipes module tests (Tech-spec 01 §6.8).

Companies, roles, headers and items with balance and cost come from the inventory tests
(imported by name, which registers them in this folder too).
"""

import pytest

from src.modules.auth.database.model import Company
from src.modules.inventory.public import normalize_name
from src.modules.recipes.database.model import RecipeCategory

# Fixtures of the inventory tests reused here
from tests.modules.inventory.conftest import (  # noqa: F401
    add_balance,
    add_movement,
    admin_a,
    admin_b,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    category_a,
    company_a,
    company_b,
    cook_a,
    error,
    headers_of,
    make_category,
    make_item,
    stockist_a,
)


@pytest.fixture
def make_recipe_category(db_session, company_a, admin_a, admin_b):
    """Insert a recipe category straight into the database (company A by default)."""

    async def factory(company: Company | None = None, *, name: str, is_active: bool = True) -> RecipeCategory:
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        category = RecipeCategory(
            company_id=company.id,
            created_by=creator,
            name=name,
            normalized_name=normalize_name(name),
            is_active=is_active,
        )
        db_session.add(category)
        await db_session.flush()
        return category

    return factory
