"""Recipe categories in the fixed groups (Tech-spec 20 §10.1, §10.2, §10.4 and §10.7)."""

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import (
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
    InventoryItem,
)
from src.modules.recipes.database.model import (
    RecipeCategory,
    RecipeCategoryGroup,
    RecipeType,
)
from src.modules.recipes.public import list_recipe_category_options
from tests.modules.recipes.conftest import RECIPES_URL, error, pizza_body, sauce_body

pytestmark = pytest.mark.anyio

BASE = "/api/v1/recipes/categories"
SUMMARY = "/api/v1/recipes/recipes/summary"


def _constraint(exc_info) -> str | None:
    return exc_info.value.orig.diag.constraint_name


async def _links(db_session, **where) -> int:
    return await db_session.scalar(select(func.count()).select_from(RecipeCategoryGroup).filter_by(**where))


# --- models (§10.1, cases 01 to 03) ------------------------------------------------------------


async def test_same_link_twice_and_an_unknown_group(db_session, make_recipe_category, company_a, admin_a):
    """Tech-spec 20 · cases 01 and 02."""
    category = await make_recipe_category(name="Massas", groups=("dish",))

    def link(group: str) -> RecipeCategoryGroup:
        return RecipeCategoryGroup(company_id=company_a.id, created_by=admin_a[0].id, category_id=category.id, recipe_group=group)

    with pytest.raises(IntegrityError) as twice:
        async with db_session.begin_nested():
            db_session.add(link("dish"))
            await db_session.flush()
    with pytest.raises(IntegrityError) as unknown:
        async with db_session.begin_nested():
            db_session.add(link("drinks"))
            await db_session.flush()

    assert _constraint(twice) == "uq_recipe_category_groups_category_group"
    assert _constraint(unknown) == "ck_recipe_category_groups_group_valid"


async def test_deleting_a_category_takes_its_links(db_session, make_recipe_category):
    """Tech-spec 20 · case 03."""
    category = await make_recipe_category(name="Massas")

    await db_session.delete(category)
    await db_session.flush()

    assert await _links(db_session, category_id=category.id) == 0


# --- reads (§10.1, cases 04 to 08) -------------------------------------------------------------


@pytest.fixture
async def spread(make_recipe_category):
    return {
        "dish": await make_recipe_category(name="Entradas", groups=("dish",)),
        "both": await make_recipe_category(name="Molhos", groups=("dish", "production")),
        "production": await make_recipe_category(name="Bases", groups=("production",)),
        "none": await make_recipe_category(name="Avulsa", groups=()),
        "inactive": await make_recipe_category(name="Antiga", is_active=False, groups=("production",)),
    }


async def test_list_by_group_and_without_group(client, as_admin, spread):
    """Tech-spec 20 · cases 04 and 05."""
    dish = (await client.get(BASE, params={"group": "dish"}, headers=as_admin)).json()["data"]
    every = (await client.get(BASE, headers=as_admin)).json()["data"]

    assert {row["name"]: row["groups"] for row in dish} == {"Entradas": ["dish"], "Molhos": ["dish", "production"]}
    assert {row["name"]: row["groups"] for row in every}["Avulsa"] == []
    assert len(every) == 5


async def test_list_and_options_refuse_an_unknown_group(client, as_admin):
    """Tech-spec 20 · case 06."""
    listed = await client.get(BASE, params={"group": "drinks"}, headers=as_admin)
    options = await client.get(f"{BASE}/options", params={"group": "drinks"}, headers=as_admin)

    assert (listed.status_code, options.status_code) == (422, 422)


async def test_options_by_group_and_without_group(client, as_admin, spread):
    """Tech-spec 20 · cases 07 and 08."""
    production = (await client.get(f"{BASE}/options", params={"group": "production"}, headers=as_admin)).json()["data"]
    every = (await client.get(f"{BASE}/options", headers=as_admin)).json()["data"]

    assert [row["name"] for row in production] == ["Bases", "Molhos"]
    assert [row["name"] for row in every] == ["Avulsa", "Bases", "Entradas", "Molhos"]


async def test_public_options_without_group_are_the_active_ones(db_session, ctx, spread):
    """Tech-spec 20 · case 43 (the kitchen device does not change; its route: test_operational_device_read)."""
    options = await list_recipe_category_options(db_session, ctx)

    assert [option.name for option in options] == ["Avulsa", "Bases", "Entradas", "Molhos"]


# --- create (§10.1, cases 09 to 14) ------------------------------------------------------------


async def test_create_in_a_group(client, as_admin, db_session):
    """Tech-spec 20 · case 09."""
    response = await client.post(BASE, json={"name": "Saladas", "group": "dish"}, headers=as_admin)

    assert response.status_code == 201
    assert response.json()["data"]["groups"] == ["dish"]


async def test_create_without_group(client, as_admin):
    """Tech-spec 20 · case 10 (D2)."""
    assert (await client.post(BASE, json={"name": "Saladas"}, headers=as_admin)).status_code == 422


async def _fill(make_recipe_category, group: str, count: int) -> None:
    for index in range(count):
        await make_recipe_category(name=f"{group} {index:02d}", groups=(group,))


async def test_create_in_a_full_group(client, as_admin, make_recipe_category, db_session, company_a):
    """Tech-spec 20 · case 11."""
    await _fill(make_recipe_category, "dish", 15)

    response = await client.post(BASE, json={"name": "Saladas", "group": "dish"}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "RECIPE_GROUP_CATEGORY_LIMIT_REACHED")
    names = await db_session.scalars(select(RecipeCategory.name).where(RecipeCategory.company_id == company_a.id))
    assert "Saladas" not in list(names)


async def test_suggested_are_created_in_their_groups(client, as_admin):
    """Tech-spec 20 · case 12 (D5)."""
    data = (await client.post(f"{BASE}/suggested", headers=as_admin)).json()["data"]

    groups = {row["name"]: row["groups"] for row in data["created"]}
    assert len(groups) == 6
    assert groups["Bases, Molhos & Caldos"] == ["production"]
    assert sum(value == ["dish"] for value in groups.values()) == 5


async def test_suggested_with_pratos_at_twelve(client, as_admin, make_recipe_category, db_session, company_a):
    """Tech-spec 20 · case 13: five more would pass 15."""
    await _fill(make_recipe_category, "dish", 12)

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "RECIPE_GROUP_CATEGORY_LIMIT_REACHED")
    count = await db_session.scalar(select(func.count()).select_from(RecipeCategory).where(RecipeCategory.company_id == company_a.id))
    assert count == 12


async def test_suggested_skip_an_existing_one_without_linking_it(client, as_admin, make_recipe_category, db_session):
    """Tech-spec 20 · case 14."""
    massas = await make_recipe_category(name="Massas", groups=())

    data = (await client.post(f"{BASE}/suggested", headers=as_admin)).json()["data"]

    assert data["skipped"] == ["Massas"]
    assert await _links(db_session, category_id=massas.id) == 0


# --- link and unlink (§10.1, cases 15 to 21) ---------------------------------------------------


async def test_link_a_dish_category_to_production(client, as_admin, make_recipe_category):
    """Tech-spec 20 · case 15."""
    category = await make_recipe_category(name="Molhos", groups=("dish",))

    response = await client.post(f"{BASE}/{category.id}/groups", json={"group": "production"}, headers=as_admin)

    assert response.status_code == 201
    assert response.json()["data"]["groups"] == ["dish", "production"]


async def test_link_refusals(client, as_admin, make_recipe_category):
    """Tech-spec 20 · case 16."""
    inactive = await make_recipe_category(name="Antiga", is_active=False, groups=())
    linked = await make_recipe_category(name="Molhos", groups=("production",))
    await _fill(make_recipe_category, "dish", 15)

    responses = [
        await client.post(f"{BASE}/{inactive.id}/groups", json={"group": "dish"}, headers=as_admin),
        await client.post(f"{BASE}/{linked.id}/groups", json={"group": "production"}, headers=as_admin),
        await client.post(f"{BASE}/{linked.id}/groups", json={"group": "dish"}, headers=as_admin),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [
        (422, "CATEGORY_INACTIVE"),
        (409, "CATEGORY_ALREADY_IN_RECIPE_GROUP"),
        (409, "RECIPE_GROUP_CATEGORY_LIMIT_REACHED"),
    ]


async def test_link_a_category_of_another_company_or_missing(client, as_admin, make_recipe_category, company_b):
    """Tech-spec 20 · case 17."""
    other = await make_recipe_category(company_b, name="Massas", groups=())

    for category_id in (other.id, uuid.uuid4()):
        response = await client.post(f"{BASE}/{category_id}/groups", json={"group": "dish"}, headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "CATEGORY_NOT_FOUND")


async def test_link_refuses_bad_bodies(client, as_admin, make_recipe_category):
    """Tech-spec 20 §4.5: body without group, unknown group, extra field."""
    category = await make_recipe_category(name="Massas", groups=())

    for body in ({}, {"group": "drinks"}, {"group": "dish", "extra": 1}):
        response = await client.post(f"{BASE}/{category.id}/groups", json=body, headers=as_admin)
        assert response.status_code == 422


async def test_unlink_without_recipes_of_the_type(client, as_admin, make_recipe_category, make_recipe, db_session):
    """Tech-spec 20 · cases 18 and 19."""
    category = await make_recipe_category(name="Molhos")
    await make_recipe("Prato inativo", category=category, is_active=False)

    from_dish = await client.delete(f"{BASE}/{category.id}/groups/dish", headers=as_admin)
    from_production = await client.delete(f"{BASE}/{category.id}/groups/production", headers=as_admin)

    assert (from_dish.status_code, error(from_dish)["code"]) == (409, "CATEGORY_IN_USE_IN_RECIPE_GROUP")
    assert from_production.status_code == 204  # only dishes in it
    assert await _links(db_session, category_id=category.id, recipe_group="dish") == 1


async def test_unlink_not_linked_or_of_another_company(client, as_admin, make_recipe_category, company_b):
    """Tech-spec 20 · case 20."""
    free = await make_recipe_category(name="Avulsa", groups=())
    other = await make_recipe_category(company_b, name="Massas")

    for category_id in (free.id, other.id):
        response = await client.delete(f"{BASE}/{category_id}/groups/dish", headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "CATEGORY_NOT_FOUND")
    assert (await client.delete(f"{BASE}/{free.id}/groups/drinks", headers=as_admin)).status_code == 422


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_link_and_unlink_are_for_the_admin(client, headers_of, make_recipe_category, role):
    """Tech-spec 20 · case 21."""
    category = await make_recipe_category(name="Molhos", groups=("dish",))

    linked = await client.post(f"{BASE}/{category.id}/groups", json={"group": "production"}, headers=headers_of[role])
    unlinked = await client.delete(f"{BASE}/{category.id}/groups/dish", headers=headers_of[role])

    assert [(r.status_code, error(r)["code"]) for r in (linked, unlinked)] == [(403, "FORBIDDEN_ROLE")] * 2


# --- recipes (§10.2, cases 25 to 29 and 31 to 36) ----------------------------------------------


async def test_dish_with_a_production_category_and_sub_recipe_with_a_dish_one(
    client, as_admin, make_recipe_category, ingredients
):
    """Tech-spec 20 · cases 25 and 26."""
    production = await make_recipe_category(name="Bases", groups=("production",))
    dish = await make_recipe_category(name="Entradas", groups=("dish",))

    pizza = await client.post(
        RECIPES_URL, json=pizza_body(production.id, ingredients["tomato"].id, ingredients["mozzarella"].id), headers=as_admin
    )
    sauce = await client.post(RECIPES_URL, json=sauce_body(dish.id, ingredients), headers=as_admin)

    assert (pizza.status_code, error(pizza)["code"], error(pizza)["field"]) == (422, "CATEGORY_NOT_IN_RECIPE_GROUP", "category_id")
    assert "grupo Pratos" in error(pizza)["message"]
    assert (sauce.status_code, error(sauce)["code"]) == (422, "CATEGORY_NOT_IN_RECIPE_GROUP")
    assert "grupo Preparos" in error(sauce)["message"]  # Inventory 70 · case 10


async def test_category_of_both_groups(client, as_admin, created_sauce, created_pizza):
    """Tech-spec 20 · case 27 (the conftest category is in both groups)."""
    assert created_sauce["recipe_type"] == "sub_recipe"
    assert created_pizza["recipe_type"] == "final_dish"


async def test_patch_to_a_category_out_of_the_group(client, as_admin, created_pizza, make_recipe_category):
    """Tech-spec 20 · case 28."""
    production = await make_recipe_category(name="Bases", groups=("production",))

    response = await client.patch(f"{RECIPES_URL}/{created_pizza['id']}", json={"category_id": str(production.id)}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "CATEGORY_NOT_IN_RECIPE_GROUP")


async def test_patch_keeping_an_unlinked_category(client, as_admin, created_pizza, recipe_category, db_session):
    """Tech-spec 20 · case 29: the current category may stay."""
    await db_session.execute(
        RecipeCategoryGroup.__table__.delete().where(RecipeCategoryGroup.category_id == recipe_category.id)
    )

    response = await client.patch(
        f"{RECIPES_URL}/{created_pizza['id']}",
        json={"category_id": str(recipe_category.id), "name": "Pizza da casa"},
        headers=as_admin,
    )

    assert response.status_code == 200


async def _item_category(db_session, item_id) -> InventoryCategory:
    item = await db_session.scalar(select(InventoryItem).where(InventoryItem.id == uuid.UUID(str(item_id))))
    await db_session.refresh(item)
    return await db_session.scalar(select(InventoryCategory).where(InventoryCategory.id == item.category_id))


async def _system_links(db_session, company) -> list[str]:
    stmt = (
        select(InventoryCategory.name)
        .join(InventoryGroupCategory, InventoryGroupCategory.category_id == InventoryCategory.id)
        .join(InventoryGroup, InventoryGroup.id == InventoryGroupCategory.group_id)
        .where(InventoryGroup.company_id == company.id, InventoryGroup.is_system.is_(True))
        .order_by(InventoryCategory.name)
    )
    return list(await db_session.scalars(stmt))


async def test_new_sub_recipe_creates_the_stock_category(client, as_admin, ingredients, make_recipe_category, db_session, company_a):
    """Tech-spec 20 · case 31."""
    molhos = await make_recipe_category(name="Molhos", groups=("production",))

    sauce = (await client.post(RECIPES_URL, json=sauce_body(molhos.id, ingredients), headers=as_admin)).json()["data"]

    category = await _item_category(db_session, sauce["inventory_item"]["id"])
    assert category.name == "Molhos"
    assert await _system_links(db_session, company_a) == ["Molhos"]


async def test_new_sub_recipe_reactivates_the_stock_category(
    client, as_admin, ingredients, make_recipe_category, make_category, db_session, company_a, audit_rows
):
    """Tech-spec 20 · case 32."""
    stock = await make_category(name="Molhos", is_active=False)
    molhos = await make_recipe_category(name="Molhos", groups=("production",))

    sauce = (await client.post(RECIPES_URL, json=sauce_body(molhos.id, ingredients), headers=as_admin)).json()["data"]

    category = await _item_category(db_session, sauce["inventory_item"]["id"])
    await db_session.refresh(stock)
    assert (category.id, stock.is_active) == (stock.id, True)
    assert ("category", "reactivate") in [(row.entity_type, row.action) for row in await audit_rows(company_a)]


async def test_patch_of_the_sub_recipe_category_moves_the_item(
    client, as_admin, ingredients, make_recipe_category, db_session, company_a, audit_rows
):
    """Tech-spec 20 · case 33 (D3: "Molhos" leaves the system group)."""
    molhos = await make_recipe_category(name="Molhos", groups=("production",))
    caldos = await make_recipe_category(name="Caldos", groups=("production",))
    sauce = (await client.post(RECIPES_URL, json=sauce_body(molhos.id, ingredients), headers=as_admin)).json()["data"]

    response = await client.patch(f"{RECIPES_URL}/{sauce['id']}", json={"category_id": str(caldos.id)}, headers=as_admin)

    assert response.status_code == 200
    assert (await _item_category(db_session, sauce["inventory_item"]["id"])).name == "Caldos"
    assert await _system_links(db_session, company_a) == ["Caldos"]
    item_updates = [row.changes for row in await audit_rows(company_a) if row.entity_type == "item" and row.action == "update"]
    assert [list(changes) for changes in item_updates] == [["category_id"]]


async def test_patch_keeps_the_old_category_used_by_another_produced_item(
    client, as_admin, ingredients, make_recipe_category, db_session, company_a
):
    """Tech-spec 20 · case 34."""
    molhos = await make_recipe_category(name="Molhos", groups=("production",))
    caldos = await make_recipe_category(name="Caldos", groups=("production",))
    sauce = (await client.post(RECIPES_URL, json=sauce_body(molhos.id, ingredients), headers=as_admin)).json()["data"]
    other = sauce_body(molhos.id, ingredients, name="Molho Branco", initial_stock="0.000")
    assert (await client.post(RECIPES_URL, json=other, headers=as_admin)).status_code == 201

    await client.patch(f"{RECIPES_URL}/{sauce['id']}", json={"category_id": str(caldos.id)}, headers=as_admin)

    assert await _system_links(db_session, company_a) == ["Caldos", "Molhos"]


async def test_renaming_the_recipe_category_keeps_the_stock_one(client, as_admin, ingredients, make_recipe_category, db_session):
    """Tech-spec 20 · case 35 (D4)."""
    molhos = await make_recipe_category(name="Molhos", groups=("production",))
    sauce = (await client.post(RECIPES_URL, json=sauce_body(molhos.id, ingredients), headers=as_admin)).json()["data"]

    await client.patch(f"{BASE}/{molhos.id}", json={"name": "Molhos da casa"}, headers=as_admin)

    assert (await _item_category(db_session, sauce["inventory_item"]["id"])).name == "Molhos"


async def test_a_final_dish_never_touches_the_stock(client, as_admin, created_sauce, recipe_category, ingredients, db_session, company_a):
    """Tech-spec 20 · case 36."""
    count = select(func.count()).select_from(InventoryItem).where(InventoryItem.company_id == company_a.id)
    before = await db_session.scalar(count)

    body = pizza_body(recipe_category.id, created_sauce["inventory_item"]["id"], ingredients["mozzarella"].id)
    created = (await client.post(RECIPES_URL, json=body, headers=as_admin)).json()["data"]
    other = await client.post(BASE, json={"name": "Pizzas", "group": "dish"}, headers=as_admin)
    await client.patch(f"{RECIPES_URL}/{created['id']}", json={"category_id": other.json()["data"]["id"]}, headers=as_admin)

    assert await db_session.scalar(count) == before


# --- summary by type (§10.7, cases 54 to 60) ---------------------------------------------------


@pytest.fixture
async def mixed(make_recipe, ingredients):
    """Two active dishes, one inactive; sub-recipes: active with a shelf life, active without one
    and inactive without one."""
    tomato = ingredients["tomato"]
    await make_recipe("Prato A", lines=[(tomato, 100)])
    await make_recipe("Prato B", lines=[(tomato, 200)])
    await make_recipe("Prato C", lines=[(tomato, 100)], is_active=False)
    await make_recipe("Base A", recipe_type=RecipeType.SUB_RECIPE, lines=[(tomato, 100)])
    await make_recipe("Base B", recipe_type=RecipeType.SUB_RECIPE, lines=[(tomato, 100)], with_shelf_life=False)
    await make_recipe("Base C", recipe_type=RecipeType.SUB_RECIPE, lines=[(tomato, 100)], with_shelf_life=False, is_active=False)


async def _summary(client, headers, **params):
    return (await client.get(SUMMARY, params=params, headers=headers)).json()["data"]


async def test_summary_without_type(client, as_admin, mixed):
    """Tech-spec 20 · cases 54 and 57."""
    data = await _summary(client, as_admin)

    assert data["total_recipes"] == 4
    assert data["average_cmv_percent"] is not None
    assert (data["without_shelf_life"], data["counts"]) == (1, {"final_dish": 3, "sub_recipe": 3})


async def test_summary_of_dishes(client, as_admin, mixed):
    """Tech-spec 20 · cases 55 and 58."""
    data = await _summary(client, as_admin, recipe_type="final_dish")

    assert (data["total_recipes"], data["without_shelf_life"]) == (2, None)
    assert data["average_profit"] is not None
    assert data["counts"] == {"final_dish": 3, "sub_recipe": 3}


async def test_summary_of_sub_recipes(client, as_admin, mixed):
    """Tech-spec 20 · case 56."""
    data = await _summary(client, as_admin, recipe_type="sub_recipe")

    assert (data["total_recipes"], data["average_cmv_percent"], data["average_profit"]) == (2, None, None)
    assert data["without_shelf_life"] == 1


async def test_summary_of_the_cook(client, as_cook, mixed):
    """Tech-spec 20 · case 59."""
    data = await _summary(client, as_cook, recipe_type="sub_recipe")

    assert (data["average_cmv_percent"], data["average_profit"], data["without_shelf_life"]) == (None, None, 1)
    assert data["counts"] == {"final_dish": 3, "sub_recipe": 3}


async def test_summary_refuses_an_unknown_type_and_isolates_companies(client, as_admin, as_admin_b, mixed):
    """Tech-spec 20 · case 60."""
    response = await client.get(SUMMARY, params={"recipe_type": "drink"}, headers=as_admin)
    other = await _summary(client, as_admin_b)

    assert response.status_code == 422
    assert (other["total_recipes"], other["counts"]) == (0, {"final_dish": 0, "sub_recipe": 0})
