"""Fixtures of the recipes module tests (Tech-spec 01 §6.8).

Companies, roles, headers and items with balance and cost come from the inventory tests
(imported by name, which registers them in this folder too).
"""

from decimal import Decimal

import pytest

from src.modules.auth.database.model import Company
from src.modules.inventory.public import normalize_name
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeCategory, RecipeItem, RecipeType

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


@pytest.fixture
def make_recipe(db_session, company_a, admin_a, admin_b, make_recipe_category, make_category, make_item):
    """Insert a recipe with its lines straight into the database (Tech-spec 02 §6.9).

    A sub-recipe gets a semi_prepared item (make_item, kind="semi_prepared") unless one is
    passed. lines: [(item, gross_base)] with unit g and FC 1. Final dish defaults: yield
    1 un, 1 portion, extras 0, markup 2.80, price 42.00. Sub-recipe defaults: yield 2.5 kg
    (2500 g), 10 doses, labor and losses 0.
    """
    recipe_categories: dict = {}
    item_categories: dict = {}

    async def factory(
        name: str,
        *,
        recipe_type: str = RecipeType.FINAL_DISH,
        lines=(),
        company: Company | None = None,
        category: RecipeCategory | None = None,
        item=None,
        **overrides,
    ) -> Recipe:
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        if category is None:
            if company.id not in recipe_categories:
                recipe_categories[company.id] = await make_recipe_category(company, name="Pratos da Casa")
            category = recipe_categories[company.id]
        values = {
            "company_id": company.id,
            "created_by": creator,
            "code_number": await repository.next_code_number(db_session, company_id=company.id),
            "recipe_type": recipe_type,
            "name": name,
            "normalized_name": normalize_name(name),
            "category_id": category.id,
        }
        if recipe_type == RecipeType.SUB_RECIPE:
            if item is None:
                if company.id == company_a.id:
                    item_category = None  # make_item's default category of company A
                else:
                    if company.id not in item_categories:
                        item_categories[company.id] = await make_category(company, name="Semi-preparados")
                    item_category = item_categories[company.id]
                item = await make_item(company, item_category, name=name, kind="semi_prepared")
            values |= {
                "inventory_item_id": item.id,
                "yield_quantity": Decimal("2.5"),
                "yield_unit": "kg",
                "yield_base": Decimal(2500),
                "portions": 10,
                "labor_cost": Decimal(0),
                "losses_cost": Decimal(0),
            }
        else:
            values |= {
                "yield_quantity": Decimal(1),
                "yield_unit": "un",
                "yield_base": Decimal(1),
                "portions": 1,
                "labor_cost": Decimal(0),
                "additional_costs": Decimal(0),
                "other_fees": Decimal(0),
                "markup": Decimal("2.80"),
                "menu_price": Decimal("42.00"),
            }
        recipe = Recipe(**(values | overrides))
        db_session.add(recipe)
        await db_session.flush()
        for position, (line_item, gross_base) in enumerate(lines):
            quantity = Decimal(str(gross_base))
            db_session.add(
                RecipeItem(
                    company_id=company.id,
                    recipe_id=recipe.id,
                    inventory_item_id=line_item.id,
                    position=position,
                    input_unit="g",
                    gross_quantity=quantity,
                    net_quantity=quantity,
                    correction_factor=Decimal(1),
                    gross_base=quantity,
                )
            )
        await db_session.flush()
        return recipe

    return factory


@pytest.fixture
def security_ctx():
    """SecurityContext of a member, for calling the services directly."""
    from src.modules.auth.public import CompanyRole, SecurityContext

    def build(user, company, role: str = "admin") -> SecurityContext:
        return SecurityContext(user_id=user.id, company_id=company.id, role=CompanyRole(role), name=user.name)

    return build


@pytest.fixture
def ctx(security_ctx, admin_a, company_a):
    return security_ctx(admin_a[0], company_a)


@pytest.fixture
async def reference(make_item, add_balance, make_recipe) -> dict:
    """Reference examples of Tech-spec 02 §10: average costs per gram or milliliter, the
    sub-recipe Molho Pomodoro (2.5 kg, 10 doses, labor 5.00) and the Pizza that uses it."""
    tomato = await make_item(name="Tomate Pelati")
    await add_balance(tomato, 10000, Decimal("0.0084"))
    onion = await make_item(name="Cebola Roxa")
    await add_balance(onion, 10000, Decimal("0.006"))
    olive_oil = await make_item(name="Azeite", base_unit="ml", unit="l")
    await add_balance(olive_oil, 5000, Decimal("0.058"))
    garlic = await make_item(name="Alho")
    await add_balance(garlic, 1000, Decimal("0.03"))
    mozzarella = await make_item(name="Mussarela")
    await add_balance(mozzarella, 5000, Decimal("0.04"))

    sauce = await make_recipe(
        "Molho Pomodoro",
        recipe_type=RecipeType.SUB_RECIPE,
        lines=[(tomato, 2000), (onion, 350), (olive_oil, 100), (garlic, 40)],
        labor_cost=Decimal("5.00"),
    )
    pizza = await make_recipe(
        "Pizza",
        lines=[(item_ref(sauce), 200), (mozzarella, 150)],
        labor_cost=Decimal("3.50"),
        additional_costs=Decimal("1.80"),
        other_fees=Decimal("1.20"),
    )
    return {
        "tomato": tomato,
        "onion": onion,
        "olive_oil": olive_oil,
        "garlic": garlic,
        "mozzarella": mozzarella,
        "sauce": sauce,
        "pizza": pizza,
    }


def item_ref(recipe: Recipe):
    """A stand-in with the id of a sub-recipe's item, for the lines of make_recipe."""

    class _Ref:
        id = recipe.inventory_item_id

    return _Ref()
