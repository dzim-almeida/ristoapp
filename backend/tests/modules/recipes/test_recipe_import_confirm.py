"""POST /api/v1/recipes/recipes/import/confirm: all or nothing (Tech-spec 27)."""

import asyncio
import json
import logging
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.core.errors import ConflictError
from src.main import app
from src.modules.inventory.database.model import ConservationMode, InventoryCategory, InventoryItem, StockMovement
from src.modules.recipes.database.model import (
    Recipe,
    RecipeAuditLog,
    RecipeCategory,
    RecipeCategoryGroup,
    RecipeItem,
    RecipeShelfLife,
    RecipeStep,
)
from src.modules.recipes.services import recipes as recipes_service
from tests.modules.recipes.conftest import RECIPES_URL, sauce_body
from tests.modules.recipes.import_workbook import dish, kept, line, production, workbook

# Fixtures of the preview tests
from tests.modules.recipes.test_recipe_import_preview import kitchen, preview  # noqa: F401

pytestmark = pytest.mark.anyio

URL = f"{RECIPES_URL}/import/confirm"
D = Decimal

CHANGED = "Os cadastros mudaram desde a conferência. Nada foi cadastrado. Confira de novo para ver o que mudou."


async def _confirm(client, headers, data: bytes, file_hash: str, ids: list[int]):
    form = {"file_hash": file_hash, "ids": json.dumps(ids)}
    return await client.post(URL, files={"file": ("fichas.xlsx", data)}, data=form, headers=headers)


@pytest.fixture
def confirm(client, as_admin, preview):  # noqa: F811
    """Preview and confirm; every recipe that can enter, unless `ids` says which."""

    async def run(data: bytes, ids: list[int] | None = None):
        shown = await preview(data)
        enter = [row["id"] for row in (*shown["productions"], *shown["dishes"]) if row["status"] in ("ready", "warning")]
        return await _confirm(client, as_admin, data, shown["file_hash"], enter if ids is None else ids)

    return run


async def _recipe(db_session, name: str) -> Recipe:
    return (await db_session.scalars(select(Recipe).where(Recipe.name == name))).one()


async def _lines(db_session, recipe: Recipe) -> list[RecipeItem]:
    rows = await db_session.scalars(select(RecipeItem).where(RecipeItem.recipe_id == recipe.id).order_by(RecipeItem.position))
    return list(rows)


async def _count(db_session, model) -> int:
    return await db_session.scalar(select(func.count()).select_from(model)) or 0


SIMPLE = {"dishes": [dish()], "lines": [line("Lasanha", "Queijo")]}


def _chain() -> bytes:
    """B uses A and comes first in the sheet; the dish uses B."""
    return workbook(
        productions=[production("Molho B"), production("Molho A")],
        dishes=[dish()],
        lines=[line("Lasanha", "Molho B", 0.2), line("Molho B", "Molho A", 2), line("Molho A", "Tomate", 9)],
        shelf_lives=[kept("Molho A"), kept("Molho B")],
    )


async def test_productions_enter_before_who_uses_them(kitchen, confirm, db_session):  # noqa: F811
    """Tech-spec 27 · case 01."""
    response = await confirm(_chain())

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (data["productions_created"], data["dishes_created"]) == (2, 1)
    first, second, lasagna = [await _recipe(db_session, name) for name in ("Molho A", "Molho B", "Lasanha")]
    assert [recipe.code_number for recipe in (first, second, lasagna)] == [1, 2, 3]
    assert [row.inventory_item_id for row in await _lines(db_session, second)] == [first.inventory_item_id]
    assert [row.inventory_item_id for row in await _lines(db_session, lasagna)] == [second.inventory_item_id]


async def test_a_divided_dish_is_saved_as_shown(kitchen, confirm, preview, db_session, client, as_admin):  # noqa: F811
    """Case 02."""
    data = workbook(
        dishes=[dish(batch_dishes=8, labor_cost=40, additional_costs=16.05)],
        lines=[line("Lasanha", "Tomate", 1.2), line("Lasanha", "Queijo", 0.05)],
    )
    [shown] = (await preview(data))["dishes"]

    assert (await confirm(data)).status_code == 201

    lasagna = await _recipe(db_session, "Lasanha")
    assert (lasagna.portions, lasagna.yield_quantity, lasagna.yield_unit, lasagna.yield_base) == (1, 1, "un", 1)
    saved = (await client.get(f"{RECIPES_URL}/{lasagna.id}", headers=as_admin)).json()["data"]
    assert [(row["unit"], row["gross_quantity"], row["net_quantity"]) for row in saved["items"]] == [
        (row["unit"], row["gross_quantity"], row["net_quantity"]) for row in shown["items"]
    ] == [("kg", "0.150", "0.120"), ("g", "6.250", "6.250")]
    assert (lasagna.labor_cost, lasagna.additional_costs, lasagna.menu_price) == (D("5.00"), D("2.01"), D("49.90"))
    assert (shown["labor_cost"]["value"], shown["additional_costs"]["value"]) == ("5.00", "2.01")
    assert (await _lines(db_session, lasagna))[1].gross_base == D("6.25")


async def test_a_production_without_limits(kitchen, confirm, db_session):  # noqa: F811
    """Case 03."""
    names = ["Molho 1", "Molho 2", "Molho 3"]
    before = await _count(db_session, StockMovement)

    response = await confirm(
        workbook(
            productions=[production(names[0]), production(names[1], min_stock=2), production(names[2], min_stock=2, max_stock=9)],
            lines=[line(name, "Tomate") for name in names],
            shelf_lives=[kept(name) for name in names],
        )
    )

    first, second, third = [
        await db_session.get(InventoryItem, (await _recipe(db_session, name)).inventory_item_id) for name in names
    ]
    assert [(item.min_stock, item.max_stock) for item in (first, second, third)] == [
        (None, None), (D(2000), None), (D(2000), D(9000)),
    ]
    assert response.json()["data"]["pending_limits"] == [
        {"item_id": str(first.id), "name": names[0], "missing_min": True, "missing_max": True},
        {"item_id": str(second.id), "name": names[1], "missing_min": False, "missing_max": True},
    ]
    assert await _count(db_session, StockMovement) == before


async def test_everything_of_the_sheet_is_saved(kitchen, confirm, db_session, make_conservation_mode):  # noqa: F811
    """Case 04."""
    hot = await make_conservation_mode(name="Quente", default_hours=4, max_hours=None)

    await confirm(
        workbook(
            productions=[production(portions=40, prep_time_minutes=90, labor_cost=25, losses_cost=3.5, description="Base")],
            dishes=[dish(serving_container="Marmita", description="Da casa", prep_time_minutes=30)],
            lines=[line("Molho", "Tomate"), line("Lasanha", "Molho")],
            shelf_lives=[{"recipe": "Molho", "mode": "Quente"}, kept()],
            steps=[{"recipe": "Molho", "text": "Refogue."}, {"recipe": "Molho", "text": "Apure."}],
        )
    )

    sauce, lasagna = await _recipe(db_session, "Molho"), await _recipe(db_session, "Lasanha")
    assert (sauce.portions, sauce.prep_time_minutes, sauce.labor_cost, sauce.losses_cost, sauce.description) == (
        40, 90, D("25.00"), D("3.50"), "Base",
    )
    assert (lasagna.serving_container, lasagna.description, lasagna.prep_time_minutes, lasagna.markup) == ("Marmita", "Da casa", 30, D(3))
    lives = await db_session.scalars(
        select(RecipeShelfLife).where(RecipeShelfLife.recipe_id == sauce.id).order_by(RecipeShelfLife.position)
    )
    assert [(row.conservation_mode_id, row.shelf_life_hours) for row in lives] == [(hot.id, 4), (kitchen["mode"].id, 72)]
    steps = await db_session.scalars(select(RecipeStep).where(RecipeStep.recipe_id == sauce.id).order_by(RecipeStep.position))
    assert [row.text for row in steps] == ["Refogue.", "Apure."]


async def test_an_item_without_cost_is_pending_once(kitchen, confirm, make_item):  # noqa: F811
    """Case 05: raw items only, not the productions."""
    bread = await make_item(name="Pão italiano")

    response = await confirm(
        workbook(
            productions=[production()],
            dishes=[dish()],
            lines=[line("Molho", "Pão italiano"), line("Lasanha", "Pão italiano"), line("Lasanha", "Molho"), line("Lasanha", "Queijo")],
            shelf_lives=[kept()],
        )
    )

    assert response.json()["data"]["pending_costs"] == [
        {"item_id": str(bread.id), "name": "Pão italiano", "recipes": ["Molho", "Lasanha"]}
    ]


async def test_only_the_marked_recipes_enter(kitchen, confirm, db_session):  # noqa: F811
    """Case 06."""
    response = await confirm(_chain(), ids=[2, 1])

    assert response.status_code == 201
    assert (response.json()["data"]["productions_created"], response.json()["data"]["dishes_created"]) == (2, 0)
    assert await _count(db_session, Recipe) == 2


@pytest.mark.parametrize("ids", [[3], [1, 3], [], [2, 2], [99], [4], [5], [2, 4]])
async def test_selections_that_cannot_enter(kitchen, client, as_admin, preview, make_recipe, db_session, ids):  # noqa: F811
    """Cases 07 and 08: without the production below, empty, repeated, unknown, in error and registered."""
    await make_recipe("Pizza", lines=[(kitchen["Queijo"], 10)])
    data = workbook(
        productions=[production("Molho B"), production("Molho A")],
        dishes=[dish(), dish("Com erro"), dish("Pizza")],
        lines=[line("Lasanha", "Molho B"), line("Molho B", "Molho A"), line("Molho A", "Tomate"), line("Pizza", "Queijo")],
        shelf_lives=[kept("Molho A"), kept("Molho B")],
    )
    shown = await preview(data)

    response = await _confirm(client, as_admin, data, shown["file_hash"], ids)

    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "IMPORT_SELECTION_INVALID",
        "message": "Marque ao menos uma ficha pronta, junto com os preparos que ela usa.",
        "field": "ids",
        "details": [],
    }
    assert await _count(db_session, Recipe) == 1


@pytest.mark.parametrize("change", ["factor", "inactive", "category"])
async def test_a_registration_changed_meanwhile(kitchen, client, as_admin, preview, db_session, change):  # noqa: F811
    """Cases 09 and 10, and the category."""
    data = workbook(dishes=[dish()], lines=[line("Lasanha", "Tomate")])
    shown = await preview(data)
    if change == "factor":
        kitchen["Tomate"].correction_factor = D("1.40")
    elif change == "inactive":
        kitchen["Tomate"].is_active = False
    else:
        kitchen["massas"].is_active = False
    await db_session.flush()

    response = await _confirm(client, as_admin, data, shown["file_hash"], [1])

    assert response.status_code == 409
    assert (response.json()["error"]["code"], response.json()["error"]["message"]) == ("IMPORT_CHANGED", CHANGED)
    assert await _count(db_session, Recipe) == 0


async def test_another_file_with_the_old_hash(kitchen, client, as_admin, preview):  # noqa: F811
    """Case 11: it comes before the check of the selection."""
    shown = await preview(workbook(**SIMPLE))
    other = workbook(dishes=[dish("Outra")], lines=[line("Outra", "Queijo")])

    response = await _confirm(client, as_admin, other, shown["file_hash"], [7])

    assert (response.status_code, response.json()["error"]["code"]) == (409, "IMPORT_CHANGED")


@pytest.mark.parametrize("failure", [RuntimeError("boom"), ConflictError(code="ITEM_ALREADY_EXISTS", message="x")])
async def test_a_failure_in_the_last_recipe_undoes_all(kitchen, confirm, db_session, monkeypatch, failure):  # noqa: F811
    """Case 12."""
    models = (Recipe, RecipeAuditLog, RecipeItem, RecipeShelfLife, InventoryItem, InventoryCategory)
    before = [await _count(db_session, model) for model in models]
    write = recipes_service.write_recipe

    async def fail_on_the_dish(session, ctx, payload, **kwargs):
        if payload.name == "Lasanha":
            raise failure
        return await write(session, ctx, payload, **kwargs)

    monkeypatch.setattr(recipes_service, "write_recipe", fail_on_the_dish)

    if isinstance(failure, RuntimeError):
        with pytest.raises(RuntimeError):
            await confirm(_chain())
    else:
        response = await confirm(_chain())
        assert (response.status_code, response.json()["error"]["code"]) == (409, "IMPORT_CHANGED")
    assert [await _count(db_session, model) for model in models] == before


async def test_the_same_import_twice(kitchen, client, as_admin, preview, db_session):  # noqa: F811
    """Case 13."""
    data = workbook(**SIMPLE)
    shown = await preview(data)

    responses = [await _confirm(client, as_admin, data, shown["file_hash"], [1]) for _ in range(2)]

    assert [response.status_code for response in responses] == [201, 409]
    assert responses[1].json()["error"]["code"] == "IMPORT_CHANGED"
    assert await _count(db_session, Recipe) == 1


async def test_two_confirmations_at_once(committed_recipes_company):
    """Case 14, with real commits."""
    data = committed_recipes_company
    company, admin_id, admin = data["company"], data["admin_id"], data["admin"]
    async with data["factory"]() as session:
        massas = RecipeCategory(company_id=company.id, created_by=admin_id, name="Massas", normalized_name="massas")
        bases = RecipeCategory(company_id=company.id, created_by=admin_id, name="Bases", normalized_name="bases")
        session.add_all([
            massas, bases,
            InventoryItem(
                company_id=company.id, created_by=admin_id, category_id=data["category"].id, group_id=data["group"].id,
                name="Tomate", normalized_name="tomate", base_unit="g", unit="kg",
            ),
            ConservationMode(
                company_id=company.id, created_by=admin_id, name="Refrigerado", normalized_name="refrigerado",
                temperature_range="até 4 °C", default_shelf_life_hours=72,
            ),
        ])  # fmt: skip
        await session.flush()
        for category, group in ((massas, "dish"), (bases, "production")):
            session.add(RecipeCategoryGroup(company_id=company.id, created_by=admin_id, category_id=category.id, recipe_group=group))
        await session.commit()
    file = _chain()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        shown = (await client.post(f"{RECIPES_URL}/import/preview", files={"file": ("a.xlsx", file)}, headers=admin)).json()["data"]
        responses = await asyncio.gather(*(_confirm(client, admin, file, shown["file_hash"], [1, 2, 3]) for _ in range(3)))

    assert sorted(response.status_code for response in responses) == [201, 409, 409], [r.text for r in responses]
    async with data["factory"]() as session:
        assert await session.scalar(select(func.count()).where(Recipe.company_id == company.id)) == 3


async def test_the_corrected_file_sent_again(kitchen, confirm, preview, db_session):  # noqa: F811
    """Case 15."""
    def file(price: object) -> bytes:
        return workbook(
            productions=[production()], dishes=[dish(menu_price=price)],
            lines=[line("Molho", "Tomate"), line("Lasanha", "Molho")], shelf_lives=[kept()],
        )

    assert (await confirm(file("caro"))).json()["data"]["productions_created"] == 1
    shown = await preview(file(49.9))
    assert [shown["productions"][0]["status"], shown["dishes"][0]["status"]] == ["existing", "ready"]
    assert (await confirm(file(49.9))).json()["data"]["dishes_created"] == 1

    sauce, lasagna = await _recipe(db_session, "Molho"), await _recipe(db_session, "Lasanha")
    assert [row.inventory_item_id for row in await _lines(db_session, lasagna)] == [sauce.inventory_item_id]


async def test_each_company_uses_its_own_registrations(
    kitchen, client, as_admin_b, as_cook, company_a, company_b, db_session,  # noqa: F811
    make_item, make_category, make_recipe_category,
):
    """Case 16."""
    cheese = await make_item(company_b, await make_category(company_b, name="Frios B"), name="Queijo")
    await make_recipe_category(company_b, name="Massas")
    data = workbook(**SIMPLE)
    files = {"file": ("a.xlsx", data)}
    shown = (await client.post(f"{RECIPES_URL}/import/preview", files=files, headers=as_admin_b)).json()["data"]

    assert (await _confirm(client, as_cook, data, shown["file_hash"], [1])).status_code == 403
    assert (await _confirm(client, as_admin_b, data, shown["file_hash"], [1])).status_code == 201

    lasagna = await _recipe(db_session, "Lasanha")
    assert lasagna.company_id == company_b.id
    assert [row.inventory_item_id for row in await _lines(db_session, lasagna)] == [cheese.id]


async def test_the_log_has_counts_only(kitchen, confirm, client, as_admin, preview, company_a, admin_a, caplog):  # noqa: F811
    """Case 17."""
    with caplog.at_level(logging.INFO, logger="src.modules.recipes"):
        response = await confirm(workbook(dishes=[dish(markup=None)], lines=[line("Lasanha", "Queijo"), line("Lasanha", "Queijo")]))
        await _confirm(client, as_admin, workbook(**SIMPLE), "0" * 64, [1])

    assert response.status_code == 201
    [done] = [record for record in caplog.records if record.message == "recipes_import_confirmed"]
    assert (done.company_id, done.actor_id) == (str(company_a.id), str(admin_a[0].id))
    assert (done.productions_created, done.dishes_created, done.warning_count) == (0, 1, 1)
    assert len(done.file_hash) == 64 and done.duration_ms >= 0
    [changed] = [record for record in caplog.records if record.message == "recipes_import_changed"]
    assert (changed.company_id, changed.actor_id) == (str(company_a.id), str(admin_a[0].id))
    for record in (done, changed):
        assert not {"Lasanha", "49.9"} & {str(value) for value in vars(record).values()}


async def test_the_form_still_asks_for_the_limits(client, as_admin, recipe_category, ingredients):
    """Case 17."""
    body = sauce_body(recipe_category.id, ingredients)
    del body["min_stock"], body["max_stock"]

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert [detail["field"] for detail in response.json()["error"]["details"]] == ["min_stock", "max_stock"]


@pytest.mark.parametrize(
    "form",
    [
        {"ids": "[1]"}, {"file_hash": "a" * 64}, {"file_hash": "a" * 63, "ids": "[1]"}, {"file_hash": "a" * 64, "ids": "1"},
        {"file_hash": "a" * 64, "ids": "[true]"}, {"file_hash": "a" * 64, "ids": "[0]"}, {"file_hash": "a" * 64, "ids": "x"},
        {"file_hash": "a" * 64, "ids": "[1]", "mapping": "{}"}, {"file_hash": "a" * 64, "ids": '["1"]'},
    ],
)
async def test_malformed_requests(client, as_admin, form):
    """§4."""
    response = await client.post(URL, files={"file": ("a.xlsx", workbook(**SIMPLE))}, data=form, headers=as_admin)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "IMPORT_REQUEST_INVALID")
