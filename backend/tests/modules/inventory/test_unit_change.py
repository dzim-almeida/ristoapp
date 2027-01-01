"""The preview and the confirmation of the change of unit, with every module (Inventory 63 §10, 1 to 16)."""

import uuid
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.inventory.constants import REPLACED_NAME_TIMEZONE
from src.modules.inventory.services.replacement import replacement_handlers
from tests.item_replacement import confirm, preview
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, admin_password, error  # noqa: F401
from tests.modules.operational.conftest import device_cookie, make_device  # noqa: F401
from tests.unit_change_world import (  # noqa: F401
    COUNTS, INVENTORY, LISTS, ORDERS, PURCHASES, RECIPES, SALES, database_state, kitchen, kitchen_of, real_factory,
)  # fmt: skip

pytestmark = pytest.mark.anyio

UNITS = {"unit": "un", "new_quantity": "50"}
ONE_UNIT = {"unit": "un", "equivalent": {"quantity": "200", "unit": "g"}}


def _codes(checked: dict) -> list[str]:
    return [block["code"] for block in checked["blocks"]]


# --- the whole change ------------------------------------------------------------------------------


async def test_what_was_checked_is_what_is_written(kitchen):  # noqa: F811
    """Case 1, with an item open in every module."""
    world = await kitchen.in_use_everywhere()
    cheese = world["cheese"]
    assert len(await kitchen.still_pointing_to(cheese)) == 6
    checked = await kitchen.checked(cheese, **UNITS)
    # The day in the name is the one of the restaurant: near midnight the server is already in the next one
    today = datetime.now(ZoneInfo(REPLACED_NAME_TIMEZONE)).strftime("%d/%m/%Y")
    assert checked["item"] == {
        "id": cheese, "name": "Queijo", "unit": "kg", "stock": "10.000", "average_cost": "50.0000", "stock_value": "500.00",
    }  # fmt: skip
    assert checked["new_item"] == {
        "name": "Queijo", "unit": "un", "stock": "50.000", "average_cost": "10.0000", "stock_value": "500.00",
        "min_stock": "10.000", "max_stock": "100.000",
    }  # fmt: skip
    assert checked["conversion"] == {
        "new_unit": "un", "equivalent_quantity": "200", "equivalent_unit": "g", "is_exact": True,
    }  # fmt: skip
    assert checked["old_item_name"].startswith("Queijo (antigo, kg, ") and today in checked["old_item_name"]
    assert checked["lost_packages"] == ["Peça 5 kg"]
    assert checked["suppliers"] == [{"name": "Laticínios Sul", "old_price": "50.0000", "new_price": "10.0000"}]
    assert checked["moved"] == {
        "purchases": 1, "purchase_lists": 1, "count_groups": 1, "open_counts": 1, "production_orders": 1,
    }  # fmt: skip
    assert checked["blocks"] == []
    rows = {row["name"]: row for row in checked["recipes"]}
    assert set(rows) == {"Pizza", "Molho de queijo"}
    assert rows["Pizza"] == {
        "recipe_id": world["pizza"]["id"], "code": world["pizza"]["code"], "name": "Pizza", "is_active": True,
        "old_quantity": "0.200", "old_unit": "kg", "new_quantity": "1.000", "new_unit": "un",
        "old_line_cost": "10.00", "new_line_cost": "10.00", "deviation_percent": "0.0", "is_zero": False,
    }  # fmt: skip

    response = await kitchen.confirm(cheese, checked["review_token"], **UNITS)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    new = data["item"]
    assert (data["old_item_id"], new["replaces"]["id"]) == (cheese, cheese)
    assert {key: new[key] for key in checked["new_item"]} == checked["new_item"]
    assert new["previous_packages"] == checked["lost_packages"]
    assert await kitchen.still_pointing_to(cheese) == {}
    assert len(await kitchen.still_pointing_to(new["id"])) == 6
    old = await kitchen.done("GET", f"{INVENTORY}/items/{cheese}")
    assert (old["name"], old["is_active"], old["stock"], old["sku"]) == (checked["old_item_name"], False, "0.000", None)
    for row in checked["recipes"]:
        recipe = await kitchen.done("GET", f"{RECIPES}/recipes/{row['recipe_id']}")
        [line] = [each for each in recipe["items"] if each["inventory_item"]["id"] == new["id"]]
        assert (line["gross_quantity"], line["unit"]) == (row["new_quantity"], row["new_unit"])
    links = await kitchen.done("GET", f"{INVENTORY}/items/{new['id']}/suppliers")
    assert [Decimal(link["price"]) for link in links] == [Decimal(checked["suppliers"][0]["new_price"])]
    assert await kitchen.assert_the_books_close(cheese, new["id"]) == Decimal("500.00")


async def test_nothing_of_the_older_item_can_be_reversed(kitchen):  # noqa: F811
    """Revision 1: the ledger of a locked item says so, and the screen hides the button."""
    item = await kitchen.item()
    movement = await kitchen.done("POST", f"{INVENTORY}/movements", kitchen.movement_body(item, "purchase", "2"))
    assert movement["is_reversible"] is True
    token = (await kitchen.checked(item, unit="un", new_quantity="60"))["review_token"]
    assert (await kitchen.confirm(item, token, unit="un", new_quantity="60")).status_code == 201
    listed = await kitchen.done("GET", f"{INVENTORY}/movements?item_id={item}")
    assert [row["is_reversible"] for row in listed] == [False] * 3


async def test_the_preview_writes_nothing(kitchen):  # noqa: F811
    """Case 2: every table, row by row."""
    world = await kitchen.in_use_everywhere()
    before = await database_state(kitchen.factory)
    await kitchen.checked(world["cheese"], **UNITS)
    assert await database_state(kitchen.factory) == before


async def test_a_corrected_quantity_is_the_one_written(kitchen):  # noqa: F811
    """§4.2: only what the person changed goes in the body."""
    world = await kitchen.in_use_everywhere()
    checked = await kitchen.checked(world["cheese"], **UNITS)
    choice = [{"recipe_id": world["pizza"]["id"], "quantity": "2.000"}]
    response = await kitchen.confirm(world["cheese"], checked["review_token"], recipes=choice, **UNITS)
    assert response.status_code == 201, response.text
    recipe = await kitchen.done("GET", f"{RECIPES}/recipes/{world['pizza']['id']}")
    assert [line["gross_quantity"] for line in recipe["items"] if line["unit"] == "un"] == ["2.000"]


async def test_a_quantity_that_vanishes_waits_for_the_person(kitchen):  # noqa: F811
    """A pinch of 1 g of a 12 kg box: refused, and nothing is written until it is corrected."""
    await kitchen.base()
    salt = await kitchen.item("Sal", "12", "24.00")
    recipe = await kitchen.recipe((salt, "0.001"))
    checked = await kitchen.checked(salt, unit="un", new_quantity="1")
    assert [(row["is_zero"], row["new_quantity"]) for row in checked["recipes"]] == [(True, "0.000")]
    before = await database_state(kitchen.factory)
    refused = await kitchen.confirm(salt, checked["review_token"], unit="un", new_quantity="1")
    assert (refused.status_code, error(refused)["code"]) == (409, "UNIT_CHANGE_ZERO_QUANTITY")
    assert await database_state(kitchen.factory) == before
    choice = [{"recipe_id": recipe["id"], "quantity": "0.001"}]
    done = await kitchen.confirm(salt, checked["review_token"], recipes=choice, unit="un", new_quantity="1")
    assert done.status_code == 201, done.text


# --- the conversion --------------------------------------------------------------------------------


async def test_without_stock_the_person_says_what_one_is_worth(client, admin_password, make_item, with_cost, add_movement):  # noqa: F811
    """Case 3: the cost passes, so the recipes keep it."""
    headers = admin_password["headers"]
    item = await make_item(name="Queijo")
    await with_cost(item, 1000, "0.05")
    await add_movement(
        item, movement_type="production_use", quantity="-1000", total_value=Decimal(-50), unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.05"), reason="Uso",
    )  # fmt: skip
    checked = (await preview(client, headers, item.id, **ONE_UNIT)).json()["data"]
    assert (checked["item"]["stock"], checked["item"]["stock_value"]) == ("0.000", "0.00")
    assert (checked["new_item"]["stock"], checked["new_item"]["average_cost"]) == ("0.000", "10.0000")
    done = await confirm(client, headers, item.id, checked["review_token"], **ONE_UNIT)
    assert done.status_code == 201, done.text
    new = done.json()["data"]["item"]
    assert {key: new[key] for key in checked["new_item"]} == checked["new_item"]


@pytest.mark.parametrize(
    ("grams", "unit", "quantity", "shown", "exact"),
    [
        (10000, "un", "30", ("333", "g"), False),
        (10000, "l", "9.5", ("1053", "g"), False),
        (4, "un", "10", ("0.4", "g"), True),  # one weighs less than a gram: more places, never zero
        (10, "un", "3000", ("0.0033", "g"), False),
    ],
)
async def test_what_one_new_unit_is_worth(client, as_admin, make_item, with_cost, grams, unit, quantity, shown, exact):
    item = await make_item(name="Queijo")
    await with_cost(item, grams, "0.05")
    response = await preview(client, as_admin, item.id, unit=unit, new_quantity=quantity)
    found = response.json()["data"]["conversion"]
    assert (found["equivalent_quantity"], found["equivalent_unit"], found["is_exact"]) == (*shown, exact)


@pytest.mark.parametrize(
    ("grams", "body", "code", "field"),
    [
        (1000, ONE_UNIT, "UNIT_CHANGE_QUANTITY_MISMATCH", "equivalent"),
        (0, UNITS, "UNIT_CHANGE_QUANTITY_MISMATCH", "new_quantity"),
        (1000, UNITS | ONE_UNIT, "VALIDATION_ERROR", None),
        (1000, {"unit": "un"}, "VALIDATION_ERROR", None),
        (1000, {"unit": "un", "new_quantity": "0"}, "VALIDATION_ERROR", None),
        (1000, {"unit": "un", "new_quantity": "0.0001"}, "VALIDATION_ERROR", None),
        (1000, {"unit": "un", "new_quantity": "1000000"}, "VALIDATION_ERROR", None),
        (1000, {"unit": "ml", "new_quantity": "0.5"}, "VALIDATION_ERROR", "new_quantity"),
        (0, {"unit": "un", "equivalent": {"quantity": "0.5", "unit": "g"}}, "VALIDATION_ERROR", "equivalent"),
        (0, {"unit": "un", "equivalent": {"quantity": "5", "unit": "ml"}}, "UNIT_NOT_ALLOWED", "equivalent.unit"),
        (1000, {"unit": "g", "new_quantity": "1000"}, "UNIT_CHANGE_SAME_BASE", "unit"),
        (1000, {"unit": "kg", "new_quantity": "1"}, "UNIT_CHANGE_SAME_BASE", "unit"),
    ],
)
async def test_quantities_and_units_refused(client, as_admin, make_item, add_balance, grams, body, code, field):
    """Cases 4 and 5."""
    item = await make_item(name="Queijo")
    await add_balance(item, grams)
    response = await preview(client, as_admin, item.id, **body)
    assert (response.status_code, error(response)["code"]) == (422, code), response.text
    if field is not None:
        assert error(response)["field"] == field


async def test_a_number_larger_than_the_columns_is_refused(kitchen):  # noqa: F811
    """The numeric overflow of the database is a refusal, not a 500."""
    item = await kitchen.item("Açafrão", "0.001", "10.00", max_stock="999999.999")
    checked = await kitchen.checked(item, unit="un", new_quantity="999999.999")
    before = await database_state(kitchen.factory)
    response = await kitchen.confirm(item, checked["review_token"], unit="un", new_quantity="999999.999")
    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "VALIDATION_ERROR", "unit")
    assert await database_state(kitchen.factory) == before


# --- who and what is refused -----------------------------------------------------------------------


async def test_items_that_never_change(client, db_session, admin_password, make_item, with_cost, replace_item):  # noqa: F811
    """Case 6, in the preview and in the confirmation."""
    headers = admin_password["headers"]
    inactive = await make_item(name="Inativo", is_active=False)
    produced = await make_item(name="Molho", kind="semi_prepared")
    old = await make_item(name="Queijo")
    await with_cost(old, 10000, "0.05")
    await replace_item(old, "un", "10000", "50")
    expected = {inactive: "ITEM_INACTIVE", produced: "SEMI_PREPARED_MANAGED_BY_RECIPE", old: "ITEM_REPLACED"}
    for item, code in expected.items():
        for response in (
            await preview(client, headers, item.id, **ONE_UNIT),
            await confirm(client, headers, item.id, "x", **ONE_UNIT),
        ):
            assert (response.status_code, error(response)["code"]) == (409, code)


async def test_only_admins_change_the_unit(
    client, as_stockist, as_cook, make_device, make_item  # noqa: F811
):
    """Case 7. The shared device of the kitchen has no session of a person: 401."""
    item = await make_item(name="Queijo")
    _, token = await make_device()
    for headers, status in ((as_stockist, 403), (as_cook, 403), (device_cookie(token), 401)):
        assert (await preview(client, headers, item.id, **ONE_UNIT)).status_code == status
        assert (await confirm(client, headers, item.id, "x", **ONE_UNIT)).status_code == status


async def test_items_and_recipes_of_another_company(client, admin_password, company_b, make_category, make_item, make_recipe_elsewhere):  # noqa: F811
    """Case 14."""
    headers = admin_password["headers"]
    foreign = await make_item(company_b, await make_category(company_b, name="Secos"), name="Queijo")
    for response in (
        await preview(client, headers, foreign.id, **ONE_UNIT),
        await confirm(client, headers, foreign.id, "x", **ONE_UNIT),
    ):
        assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")
    item = await make_item(name="Queijo")
    checked = (await preview(client, headers, item.id, **ONE_UNIT)).json()["data"]
    choice = [{"recipe_id": str(make_recipe_elsewhere), "quantity": "1"}]
    response = await confirm(client, headers, item.id, checked["review_token"], recipes=choice, **ONE_UNIT)
    assert (response.status_code, error(response)["code"]) == (422, "UNIT_CHANGE_RECIPE_INVALID")


@pytest.fixture
def make_recipe_elsewhere() -> uuid.UUID:
    """A recipe that does not use the item reads the same as one of another company."""
    return uuid.uuid4()


async def test_the_password_comes_first(kitchen, caplog):  # noqa: F811
    """Case 8: before the lock, and before any other refusal of the item."""
    item = await kitchen.item()
    before = await database_state(kitchen.factory)
    with caplog.at_level("WARNING"):
        response = await kitchen.confirm(item, "x", password="Errada@2026", **UNITS)
    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "INVALID_PASSWORD", "password")
    assert "inventory_unit_change_password_rejected" in caplog.messages
    assert "Errada@2026" not in caplog.text
    assert await database_state(kitchen.factory) == before


# --- what changed since the preview ----------------------------------------------------------------


async def _edit_recipe(kitchen, world):  # noqa: F811
    items = [kitchen.recipe_line(world["cheese"], "0.250"), kitchen.recipe_line(world["tomato"], "0.300")]
    await kitchen.done("PATCH", f"{RECIPES}/recipes/{world['pizza']['id']}", {"items": items})


CHANGES = {
    "movement": lambda k, w: k.done("POST", f"{INVENTORY}/movements", k.movement_body(w["cheese"])),
    "recipe": _edit_recipe,
    "new recipe": lambda k, w: k.recipe((w["cheese"], "0.100")),
    "purchase": lambda k, w: k.done("POST", PURCHASES, k.purchase_body(w["cheese"])),
    "list": lambda k, w: k.done("POST", LISTS, k.list_body(w["cheese"])),
    "group": lambda k, w: k.count_group(w["cheese"]),
    "order": lambda k, w: k.order(w["base"]),
    "count": lambda k, w: k.count(w["cheese"], start=False),
    "price": lambda k, w: k.done("PATCH", f"{INVENTORY}/suppliers/{w['supplier']}/items/{w['cheese']}", {"price": "51.00"}),
    "package": lambda k, w: k.done(
        "POST", f"{INVENTORY}/items/{w['cheese']}/packages", {"name": "Caixa", "factor": {"quantity": "12", "unit": "kg"}}
    ),
    "item": lambda k, w: k.done("PATCH", f"{INVENTORY}/items/{w['cheese']}", {"description": "Meia cura"}),
}


@pytest.mark.parametrize("change", list(CHANGES))
async def test_a_change_after_the_preview_asks_for_a_new_one(kitchen, change):  # noqa: F811
    """Case 9."""
    world = await kitchen.in_use_everywhere()
    checked = await kitchen.checked(world["cheese"], **UNITS)
    await CHANGES[change](kitchen, world)
    before = await database_state(kitchen.factory)
    response = await kitchen.confirm(world["cheese"], checked["review_token"], **UNITS)
    assert (response.status_code, error(response)["code"]) == (409, "UNIT_CHANGE_REVIEW_STALE")
    assert await database_state(kitchen.factory) == before


async def test_what_happens_elsewhere_does_not_matter(kitchen):  # noqa: F811
    """Case 10: another item, and another company."""
    world = await kitchen.in_use_everywhere()
    checked = await kitchen.checked(world["cheese"], **UNITS)
    await kitchen.done("POST", f"{INVENTORY}/movements", kitchen.movement_body(world["tomato"]))
    async with kitchen_of(kitchen.factory, "Vizinha") as neighbour:
        other = await neighbour.item()
        await neighbour.done("POST", f"{INVENTORY}/movements", neighbour.movement_body(other))
        assert (await kitchen.confirm(world["cheese"], checked["review_token"], **UNITS)).status_code == 201


async def test_the_same_confirmation_twice(kitchen):  # noqa: F811
    """Case 11: a lost answer is not a second change, and another confirmation is refused."""
    item = await kitchen.item()
    token = (await kitchen.checked(item, **UNITS))["review_token"]
    first, again = await kitchen.confirm(item, token, **UNITS), await kitchen.confirm(item, token, **UNITS)
    assert (first.status_code, again.status_code) == (201, 201)
    assert first.json() == again.json()
    other = await kitchen.confirm(item, "0" * 64, unit="l", new_quantity="9")
    assert (other.status_code, error(other)["code"]) == (409, "ITEM_REPLACED")
    assert len(await kitchen.links()) == 1


# --- what blocks it --------------------------------------------------------------------------------


async def _measured(kitchen, item):  # noqa: F811
    execution = await kitchen.count(item)
    [row] = (await kitchen.done("GET", f"{COUNTS}/executions/{execution['id']}/items"))
    body = {"version": row["version"], "measurements": [{"quantity": "9", "unit": "kg" if row["item"]["unit"] == "kg" else "un"}]}
    await kitchen.done("PATCH", f"{COUNTS}/executions/{execution['id']}/items/{row['id']}", body)


async def _sold_at_the_register(kitchen, item):  # noqa: F811
    body = {"code": "10", "name": "COCA LATA", "target_kind": "resale_item", "item_id": item, "mark_as_resale": True}
    await kitchen.done("POST", f"{SALES}/links", body)


@pytest.mark.parametrize(
    ("block", "code", "unit"),
    [(_measured, "ITEM_IN_OPEN_COUNT", "kg"), (_sold_at_the_register, "ITEM_LINKED_TO_REGISTER", "un")],
)
async def test_a_block_holds_the_change(kitchen, block, code, unit):  # noqa: F811
    """Case 12. ITEM_MISSING_IN_CLOSING is checked in Stock-Count 44, which owns the closings."""
    item = await kitchen.item(**({"unit": "un"} if unit == "un" else {}))
    body = {"unit": "l", "new_quantity": "9"}
    token = (await kitchen.checked(item, **body))["review_token"]
    await block(kitchen, item)
    checked = await kitchen.checked(item, **body)
    assert (checked["review_token"], _codes(checked)) == (None, [code])
    before = await database_state(kitchen.factory)
    response = await kitchen.confirm(item, token, **body)
    assert (response.status_code, error(response)["code"]) == (409, "UNIT_CHANGE_BLOCKED")
    [block_out] = checked["blocks"]
    assert error(response)["details"] == [{"field": code, "message": block_out["message"]}]
    assert await database_state(kitchen.factory) == before


# --- all or nothing --------------------------------------------------------------------------------


def test_the_modules_take_their_part_in_order():
    """Case 15."""
    assert [handler.name for handler in replacement_handlers()] == [
        "recipes", "purchasing", "production", "stock_count", "sales",
    ]  # fmt: skip


@pytest.mark.parametrize("broken", ["recipes", "purchasing", "production", "stock_count", "sales", "commit"])
async def test_a_failure_anywhere_undoes_everything(kitchen, monkeypatch, broken):  # noqa: F811
    """Case 13: table by table."""
    world = await kitchen.in_use_everywhere()
    checked = await kitchen.checked(world["cheese"], **UNITS)
    before = await database_state(kitchen.factory)

    async def fail(*args, **kwargs):
        raise RuntimeError("the power went out")

    with monkeypatch.context() as patch:
        if broken == "commit":
            patch.setattr(AsyncSession, "commit", fail)
        else:
            [handler] = [each for each in replacement_handlers() if each.name == broken]
            patch.setattr(type(handler), "apply", fail)
        response = await kitchen.confirm(world["cheese"], checked["review_token"], **UNITS)
    assert response.status_code == 500
    assert await database_state(kitchen.factory) == before
    assert (await kitchen.confirm(world["cheese"], checked["review_token"], **UNITS)).status_code == 201


async def test_the_name_belongs_to_the_new_item(kitchen):  # noqa: F811
    """Case 16."""
    item = await kitchen.item()
    token = (await kitchen.checked(item, **UNITS))["review_token"]
    assert (await kitchen.confirm(item, token, **UNITS)).status_code == 201
    response = await kitchen.send("POST", f"{INVENTORY}/items", kitchen.item_body("Queijo", "1", "5.00"))
    assert (response.status_code, error(response)["code"]) == (409, "ITEM_ALREADY_EXISTS")
