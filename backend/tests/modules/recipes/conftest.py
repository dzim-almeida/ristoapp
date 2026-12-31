"""Fixtures of the recipes module tests (Tech-spec 01 §6.8).

Companies, roles, headers and items with balance and cost come from the inventory tests
(imported by name, which registers them in this folder too).
"""

from decimal import Decimal

import pytest

from src.modules.auth.database.model import Company
from src.modules.inventory.public import normalize_name
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeCategory, RecipeCategoryGroup, RecipeItem, RecipeShelfLife, RecipeType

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
    audit_rows,
    category_a,
    committed_company,
    company_a,
    company_b,
    cook_a,
    error,
    headers_of,
    make_category,
    make_conservation_mode,
    group_a,
    group_b,
    link_group_category,
    make_item_group,
    make_item,
    stockist_a,
)


@pytest.fixture
def make_recipe_category(db_session, company_a, admin_a, admin_b):
    """Insert a recipe category straight into the database (company A by default), linked to
    the groups given: both by default, so any recipe type takes it (Tech-spec 20 §10.0)."""

    async def factory(
        company: Company | None = None,
        *,
        name: str,
        is_active: bool = True,
        groups: tuple[str, ...] = ("dish", "production"),
    ) -> RecipeCategory:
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
        for group in groups:
            db_session.add(
                RecipeCategoryGroup(company_id=company.id, created_by=creator, category_id=category.id, recipe_group=group)
            )
        await db_session.flush()
        return category

    return factory


@pytest.fixture
def make_recipe(
    db_session, company_a, admin_a, admin_b, make_recipe_category, make_category, make_item, make_conservation_mode
):
    """Insert a recipe with its lines straight into the database (Tech-spec 02 §6.9).

    A sub-recipe gets a semi_prepared item (make_item, kind="semi_prepared") unless one is
    passed. lines: [(item, gross_base)] with unit g and FC 1. Final dish defaults: yield
    1 un, 1 portion, extras 0, markup 2.80, price 42.00. Sub-recipe defaults: yield 2.5 kg
    (2500 g), 10 doses, labor and losses 0, and one shelf life of 3 days in a "Refrigerado"
    mode of the company (Tech-spec 10); with_shelf_life=False leaves it "Sem validade".
    """
    recipe_categories: dict = {}
    item_categories: dict = {}
    modes: dict = {}

    async def factory(
        name: str,
        *,
        recipe_type: str = RecipeType.FINAL_DISH,
        lines=(),
        company: Company | None = None,
        category: RecipeCategory | None = None,
        item=None,
        with_shelf_life: bool = True,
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
                        item_categories[company.id] = await make_category(company, name=category.name)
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
        if recipe_type == RecipeType.SUB_RECIPE and with_shelf_life:
            if company.id not in modes:
                modes[company.id] = await make_conservation_mode(company)
            db_session.add(
                RecipeShelfLife(
                    company_id=company.id,
                    recipe_id=recipe.id,
                    conservation_mode_id=modes[company.id].id,
                    position=0,
                    shelf_life_hours=72,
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
async def ingredients(make_item, add_balance, make_conservation_mode) -> dict:
    """Items of the reference examples of Tech-spec 02 §10, average costs per g or ml, and
    the conservation mode the sub-recipe bodies use (Tech-spec 10)."""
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
    mode = await make_conservation_mode(name="Refrigerado Teste", default_hours=72, max_hours=120)
    return {
        "tomato": tomato,
        "onion": onion,
        "olive_oil": olive_oil,
        "garlic": garlic,
        "mozzarella": mozzarella,
        "mode": mode,
    }


@pytest.fixture
async def reference(ingredients, make_recipe) -> dict:
    """The sub-recipe Molho Pomodoro (2.5 kg, 10 doses, labor 5.00) and the Pizza that uses
    it (Tech-spec 02 §10), inserted straight into the database."""
    tomato, onion, olive_oil, garlic, mozzarella = (
        ingredients[name] for name in ("tomato", "onion", "olive_oil", "garlic", "mozzarella")
    )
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
    return ingredients | {"sauce": sauce, "pizza": pizza}


def item_ref(recipe: Recipe):
    """A stand-in with the id of a sub-recipe's item, for the lines of make_recipe."""

    class _Ref:
        id = recipe.inventory_item_id

    return _Ref()


# --- request bodies (Tech-spec 03 §4) ---------------------------------------------------------

RECIPES_URL = "/api/v1/recipes/recipes"


def sauce_body(category_id, ingredients: dict, **overrides) -> dict:
    """Molho Pomodoro as a sub-recipe: kg, 2.5 kg, 10 doses, labor 5.00, min 2, max 10,
    initial stock 5 kg (Tech-spec 03 · case 01)."""
    body = {
        "recipe_type": "sub_recipe",
        "name": "Molho Pomodoro",
        "category_id": str(category_id),
        "control_unit": "kg",
        "yield_quantity": "2.500",
        "portions": 10,
        "items": [
            {"inventory_item_id": str(ingredients["tomato"].id), "unit": "kg", "gross_quantity": "2.000", "correction_factor": "1.00"},
            {"inventory_item_id": str(ingredients["onion"].id), "unit": "g", "gross_quantity": "350", "net_quantity": "350"},
            {"inventory_item_id": str(ingredients["olive_oil"].id), "unit": "l", "gross_quantity": "0.100", "correction_factor": "1.00"},
            {"inventory_item_id": str(ingredients["garlic"].id), "unit": "kg", "gross_quantity": "0.040", "correction_factor": "1.00"},
        ],
        "steps": ["Refogar o alho e a cebola no azeite.", "Juntar o tomate e cozinhar por 40 minutos."],
        "labor_cost": "5.00",
        "losses_cost": "0.00",
        "min_stock": "2.000",
        "max_stock": "10.000",
        "initial_stock": "5.000",
        "shelf_lives": [shelf_life_line(ingredients["mode"])],
    }
    return body | overrides


def shelf_life_line(mode, value: int = 3, unit: str = "days") -> dict:
    return {"conservation_mode_id": str(mode.id), "value": value, "unit": unit}


def pizza_body(category_id, sauce_item_id, mozzarella_id, **overrides) -> dict:
    """Pizza Margherita: the sauce (0.200 kg, FC 1.00) and mozzarella (160 g gross, 150 g net)."""
    body = {
        "recipe_type": "final_dish",
        "name": "Pizza Margherita",
        "category_id": str(category_id),
        "serving_container": "Prato raso 30 cm",
        "portions": 1,
        "items": [
            {"inventory_item_id": str(sauce_item_id), "unit": "kg", "gross_quantity": "0.200", "correction_factor": "1.00"},
            {"inventory_item_id": str(mozzarella_id), "unit": "g", "gross_quantity": "160", "net_quantity": "150"},
        ],
        "steps": ["Abrir a massa.", "Espalhar o molho e a mussarela."],
        "labor_cost": "3.50",
        "additional_costs": "1.80",
        "other_fees": "1.20",
        "markup": "2.80",
        "menu_price": "42.00",
    }
    return body | overrides


@pytest.fixture
async def recipe_category(make_recipe_category) -> RecipeCategory:
    return await make_recipe_category(name="Massas")


@pytest.fixture
async def created_sauce(client, as_admin, recipe_category, ingredients) -> dict:
    """Molho Pomodoro registered through the route. Returns the RecipeOut."""
    response = await client.post(RECIPES_URL, json=sauce_body(recipe_category.id, ingredients), headers=as_admin)
    assert response.status_code == 201, response.text
    return response.json()["data"]


@pytest.fixture
async def created_pizza(client, as_admin, recipe_category, ingredients, created_sauce) -> dict:
    body = pizza_body(recipe_category.id, created_sauce["inventory_item"]["id"], ingredients["mozzarella"].id)
    response = await client.post(RECIPES_URL, json=body, headers=as_admin)
    assert response.status_code == 201, response.text
    return response.json()["data"]


# --- real commits (Tech-spec 03 §6.8) ---------------------------------------------------------


async def purge_recipes(session, company_id) -> None:
    """Remove the recipes data of a company committed by a test. Lines and steps go with the
    recipes (CASCADE); the items they point to are removed afterwards by purge_company."""
    from sqlalchemy import delete, text

    from src.modules.recipes.database.model import RecipeAuditLog, RecipeCodeCounter

    # The history is append-only: only a test removes it (as purge_company does with the inventory's)
    await session.execute(text("ALTER TABLE recipe_audit_logs DISABLE TRIGGER USER"))
    await session.execute(delete(RecipeAuditLog).where(RecipeAuditLog.company_id == company_id))
    await session.execute(text("ALTER TABLE recipe_audit_logs ENABLE TRIGGER USER"))
    await session.execute(delete(Recipe).where(Recipe.company_id == company_id))
    await session.execute(delete(RecipeCodeCounter).where(RecipeCodeCounter.company_id == company_id))
    await session.execute(delete(RecipeCategory).where(RecipeCategory.company_id == company_id))


@pytest.fixture
async def committed_recipes_company(committed_company):
    """The inventory's committed_company, with the recipes removed before its own cleanup
    (the recipes hold RESTRICT foreign keys to the items)."""
    yield committed_company
    async with committed_company["factory"]() as session:
        await purge_recipes(session, committed_company["company"].id)
        await session.commit()


@pytest.fixture
async def panel(ingredients, make_item, add_balance, make_recipe, make_recipe_category) -> dict:
    """Base scenario of Tech-spec 04 §10: Molho Pomodoro (sub-recipe in "Bases, Molhos &
    Caldos"), Pizza (Massas, CMV 20.2, profitable), Carpaccio (Entradas, CMV 35.6, alert)
    and Lasanha (inactive, Massas, CMV 31.3, balanced)."""
    pasta = await make_recipe_category(name="Massas")
    starters = await make_recipe_category(name="Entradas")
    bases = await make_recipe_category(name="Bases, Molhos & Caldos")
    sauce = await make_recipe(
        "Molho Pomodoro",
        recipe_type=RecipeType.SUB_RECIPE,
        category=bases,
        lines=[(ingredients["tomato"], 2000), (ingredients["onion"], 350), (ingredients["olive_oil"], 100), (ingredients["garlic"], 40)],
        labor_cost=Decimal("5.00"),
    )
    pizza = await make_recipe(
        "Pizza",
        category=pasta,
        lines=[(item_ref(sauce), 200), (ingredients["mozzarella"], 150)],
        labor_cost=Decimal("3.50"),
        additional_costs=Decimal("1.80"),
        other_fees=Decimal("1.20"),
    )
    beef = await make_item(name="Filé Mignon")
    await add_balance(beef, 5000, Decimal("0.1"))
    carpaccio = await make_recipe(
        "Carpaccio", category=starters, lines=[(beef, 185)], menu_price=Decimal("52.00")
    )  # 18.50 / 52.00 = 35.6%
    lasagna = await make_recipe(
        "Lasanha",
        category=pasta,
        lines=[(ingredients["mozzarella"], 250)],
        menu_price=Decimal("32.00"),
        is_active=False,
    )  # 10.00 / 32.00 = 31.3%
    return {
        "pasta": pasta,
        "starters": starters,
        "bases": bases,
        "sauce": sauce,
        "pizza": pizza,
        "carpaccio": carpaccio,
        "lasagna": lasagna,
    } | ingredients
