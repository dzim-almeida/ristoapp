"""Constraints of the recipes tables and the code counter (Tech-spec 02 §6.2, §6.3)."""

from decimal import Decimal

import pytest
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeItem, RecipeType
from tests.modules.recipes.conftest import item_ref

pytestmark = pytest.mark.anyio


def _constraint(exc_info) -> str | None:
    return exc_info.value.orig.diag.constraint_name


async def _refused(db_session, make, *args, **kwargs):
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await make(*args, **kwargs)
    return _constraint(exc_info)


@pytest.mark.parametrize(
    "fields",
    [
        {"recipe_type": RecipeType.FINAL_DISH, "losses_cost": Decimal(0)},
        {"recipe_type": RecipeType.SUB_RECIPE, "inventory_item_id": None},
        {"recipe_type": RecipeType.SUB_RECIPE, "menu_price": Decimal("10.00")},
    ],
)
async def test_type_fields_must_be_consistent(db_session, make_recipe, fields):
    """Tech-spec 02 · case 01."""
    recipe_type = fields.pop("recipe_type")

    constraint = await _refused(db_session, make_recipe, "Ficha", recipe_type=recipe_type, **fields)

    assert constraint == "ck_recipes_type_fields_consistent"


async def test_normalized_name_is_unique_per_company(db_session, make_recipe, company_b):
    """Tech-spec 02 · case 02."""
    await make_recipe("Risoto")

    constraint = await _refused(db_session, make_recipe, "RISOTO")
    await make_recipe("Risoto", company=company_b)

    assert constraint == "uq_recipes_company_normalized_name"


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"net_quantity": Decimal("101")}, "ck_recipe_items_net_not_above_gross"),
        ({"correction_factor": Decimal("0.99")}, "ck_recipe_items_correction_factor_min"),
    ],
)
async def test_line_constraints(db_session, make_recipe, make_item, fields, expected):
    """Tech-spec 02 · case 03 (quantities and factor)."""
    recipe = await make_recipe("Risoto")
    item = await make_item(name="Arroz")
    values = {
        "company_id": recipe.company_id,
        "recipe_id": recipe.id,
        "inventory_item_id": item.id,
        "position": 0,
        "input_unit": "g",
        "gross_quantity": Decimal(100),
        "net_quantity": Decimal(100),
        "correction_factor": Decimal(1),
        "gross_base": Decimal(100),
    }

    async def insert():
        db_session.add(RecipeItem(**(values | fields)))
        await db_session.flush()

    assert await _refused(db_session, insert) == expected


async def test_the_same_item_twice_in_a_recipe_is_refused(db_session, make_recipe, make_item):
    """Tech-spec 02 · case 03 (repeated item)."""
    item = await make_item(name="Arroz")

    constraint = await _refused(db_session, make_recipe, "Risoto", lines=[(item, 100), (item, 50)])

    assert constraint == "uq_recipe_items_recipe_item"


async def test_two_sub_recipes_cannot_share_an_item(db_session, make_recipe):
    """Tech-spec 02 · case 04."""
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE)

    constraint = await _refused(
        db_session, make_recipe, "Outro Molho", recipe_type=RecipeType.SUB_RECIPE, item=item_ref(sauce)
    )

    assert constraint == "uq_recipes_inventory_item_id"


async def test_items_used_by_recipes_cannot_be_deleted(db_session, make_recipe, make_item):
    """Tech-spec 02 · case 05."""
    rice = await make_item(name="Arroz")
    await make_recipe("Risoto", lines=[(rice, 100)])
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE)

    for item_id in (rice.id, sauce.inventory_item_id):

        async def delete_item(item_id=item_id):
            await db_session.execute(delete(InventoryItem).where(InventoryItem.id == item_id))

        assert await _refused(db_session, delete_item) in {
            "fk_recipe_items_inventory_item_id_inventory_items",
            "fk_recipes_inventory_item_id_inventory_items",
        }


async def test_next_code_number_is_per_company(db_session, company_a, company_b):
    """Tech-spec 02 · case 06."""
    numbers = [await repository.next_code_number(db_session, company_id=company_a.id) for _ in range(3)]
    other = await repository.next_code_number(db_session, company_id=company_b.id)

    assert (numbers, other) == ([1, 2, 3], 1)


async def test_prep_time_range(db_session, make_recipe):
    """Tech-spec 02 · case 36 (Revision 1)."""
    await make_recipe("Sem tempo", prep_time_minutes=None)
    await make_recipe("Rápido", prep_time_minutes=35)
    constraint = await _refused(db_session, make_recipe, "Lento", prep_time_minutes=6000)

    assert constraint == "ck_recipes_prep_time_valid"
