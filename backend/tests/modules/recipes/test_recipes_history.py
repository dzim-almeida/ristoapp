"""The history of the changes of a recipe card (Tech-spec 32 §10)."""

import io
import json
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from src.modules.recipes.database.model import RecipeAuditLog
from src.modules.recipes.public import recipe_replacement
from src.modules.recipes.services import imports
from tests.item_replacement import replace
from tests.modules.recipes.conftest import RECIPES_URL, error, shelf_life_line

pytestmark = pytest.mark.anyio

IMPORT_URL = f"{RECIPES_URL}/import"


def history_url(recipe_id) -> str:
    return f"{RECIPES_URL}/{recipe_id}/history"


async def _history(client, headers, recipe_id, **params) -> list[dict]:
    response = await client.get(history_url(recipe_id), params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def _patch(client, headers, recipe_id, body: dict) -> None:
    response = await client.patch(f"{RECIPES_URL}/{recipe_id}", json=body, headers=headers)
    assert response.status_code == 200, response.text


def _line(item, gross: str, unit: str = "g") -> dict:
    return {"inventory_item_id": str(item.id), "unit": unit, "gross_quantity": gross, "correction_factor": "1.00"}


async def test_creating_records_who_did_it(client, as_admin, admin_a, created_pizza):
    """Tech-spec 32 · case 01."""
    [entry] = await _history(client, as_admin, created_pizza["id"])

    assert (entry["action"], entry["actor_name"], entry["changes"]) == ("create", admin_a[0].name, None)


async def test_price_and_markup_before_and_after(client, as_admin, created_pizza):
    """Tech-spec 32 · case 02."""
    await _patch(client, as_admin, created_pizza["id"], {"menu_price": "45", "markup": "3"})

    entry = (await _history(client, as_admin, created_pizza["id"]))[0]

    assert entry["action"] == "update"
    assert entry["changes"] == {
        "menu_price": {"from": "42.00", "to": "45.00"},
        "markup": {"from": "2.80", "to": "3.00"},
    }


async def test_the_composition_in_three_lists(client, as_admin, created_pizza, created_sauce, ingredients):
    """Tech-spec 32 · case 03."""
    sauce_item = created_sauce["inventory_item"]["id"]
    items = [
        {"inventory_item_id": sauce_item, "unit": "kg", "gross_quantity": "0.250", "correction_factor": "1.00"},
        _line(ingredients["garlic"], "5"),
    ]
    await _patch(client, as_admin, created_pizza["id"], {"items": items})

    changes = (await _history(client, as_admin, created_pizza["id"]))[0]["changes"]

    assert changes == {
        "items": {
            "added": [
                {"item_id": str(ingredients["garlic"].id), "name": "Alho", "unit": "g", "gross": "5.000", "net": "5.000"}
            ],
            "removed": [
                {
                    "item_id": str(ingredients["mozzarella"].id),
                    "name": "Mussarela",
                    "unit": "g",
                    "gross": "160.000",
                    "net": "150.000",
                }
            ],
            "changed": [
                {
                    "name": "Molho Pomodoro",
                    "from": {
                        "item_id": sauce_item, "name": "Molho Pomodoro", "unit": "kg",
                        "gross": "0.200", "net": "0.200",
                    },
                    "to": {
                        "item_id": sauce_item, "name": "Molho Pomodoro", "unit": "kg",
                        "gross": "0.250", "net": "0.250",
                    },
                }
            ],
        }
    }  # fmt: skip


async def test_only_the_order_of_the_lines_is_not_a_change(client, as_admin, created_pizza):
    """Tech-spec 32 · case 04."""
    items = [
        {
            "inventory_item_id": line["inventory_item"]["id"],
            "unit": line["unit"],
            "gross_quantity": line["gross_quantity"],
            "net_quantity": line["net_quantity"],
        }
        for line in reversed(created_pizza["items"])
    ]
    await _patch(client, as_admin, created_pizza["id"], {"items": items})

    assert [entry["action"] for entry in await _history(client, as_admin, created_pizza["id"])] == ["create"]


async def test_saving_without_a_change_records_nothing(client, as_admin, created_pizza):
    """Tech-spec 32 · case 05."""
    body = {
        "name": created_pizza["name"],
        "menu_price": "42",
        "labor_cost": "3.5",
        "portions": 1,
        "description": None,
        "steps": [step["text"] for step in created_pizza["steps"]],
    }
    await _patch(client, as_admin, created_pizza["id"], body)

    assert [entry["action"] for entry in await _history(client, as_admin, created_pizza["id"])] == ["create"]


async def test_the_text_of_a_step_with_the_same_count(client, as_admin, created_pizza):
    """Tech-spec 32 · case 06."""
    steps = ["Abrir a massa fina.", "Espalhar o molho e a mussarela."]
    await _patch(client, as_admin, created_pizza["id"], {"steps": steps})

    changes = (await _history(client, as_admin, created_pizza["id"]))[0]["changes"]

    assert changes == {"steps": {"from": 2, "to": 2}}


async def test_the_shelf_lives_before_and_after(
    client, as_admin, created_sauce, ingredients, make_conservation_mode
):
    """Tech-spec 32 · case 07."""
    frozen = await make_conservation_mode(name="Congelado", default_hours=720, max_hours=None)
    lives = [shelf_life_line(ingredients["mode"], 4), shelf_life_line(frozen, 30)]
    await _patch(client, as_admin, created_sauce["id"], {"shelf_lives": lives})

    changes = (await _history(client, as_admin, created_sauce["id"]))[0]["changes"]

    assert changes == {
        "shelf_lives": {
            "from": [{"name": "Refrigerado Teste", "hours": 72}],
            "to": [{"name": "Refrigerado Teste", "hours": 96}, {"name": "Congelado", "hours": 720}],
        }
    }


async def test_name_category_and_texts(client, as_admin, created_pizza, make_recipe_category):
    """Tech-spec 32 · §6.1: the category by its name, texts and integers as they are."""
    category = await make_recipe_category(name="Especiais")
    body = {
        "name": "Pizza da Casa",
        "category_id": str(category.id),
        "description": "Massa fina",
        "prep_time_minutes": 25,
        "serving_container": "Tábua",
    }
    await _patch(client, as_admin, created_pizza["id"], body)

    entry = (await _history(client, as_admin, created_pizza["id"]))[0]

    assert entry["changes"] == {
        "name": {"from": "Pizza Margherita", "to": "Pizza da Casa"},
        "category": {"from": "Massas", "to": "Especiais"},
        "description": {"from": None, "to": "Massa fina"},
        "prep_time_minutes": {"from": None, "to": 25},
        "serving_container": {"from": "Prato raso 30 cm", "to": "Tábua"},
    }


async def test_status_changes(client, as_admin, created_pizza):
    """Tech-spec 32 · case 08."""
    url = f"{RECIPES_URL}/{created_pizza['id']}/status"
    for is_active in (False, False, True, True):
        response = await client.patch(url, json={"is_active": is_active}, headers=as_admin)
        assert response.status_code == 200, response.text

    entries = await _history(client, as_admin, created_pizza["id"])

    assert [(entry["action"], entry["changes"]) for entry in entries] == [
        ("reactivate", None),
        ("deactivate", None),
        ("create", None),
    ]


async def test_an_import_records_one_creation_per_recipe(
    client, as_admin, db_session, make_item, make_recipe_category, company_a
):
    """Tech-spec 32 · case 09. The workbook of the current import: rewrite with the new one
    when feat/recipes-import-remodel is integrated."""
    await make_recipe_category(name="Entrada")
    await make_item(name="Farinha de trigo")
    book = load_workbook(io.BytesIO(imports.template()))
    sheet = book.active
    block = [list(row) for row in sheet.values]
    for name in ("Prato dois", "Prato três"):
        sheet.append([])
        for row in block:
            sheet.append([row[0], name, *row[2:]] if row[0] == "Ficha técnica:" else row)
    output = io.BytesIO()
    book.save(output)
    upload = {"file": ("fichas.xlsx", output.getvalue())}

    preview = await client.post(f"{IMPORT_URL}/preview", headers=as_admin, files=upload)
    assert preview.status_code == 200, preview.text
    form = {
        "mapping": json.dumps(preview.json()["data"]["mapping"]),
        "file_hash": preview.json()["data"]["file_hash"],
        "ids": "[1, 2, 3]",
    }
    response = await client.post(f"{IMPORT_URL}/confirm", headers=as_admin, files=upload, data=form)
    assert response.status_code == 200, response.text

    rows = await db_session.scalars(select(RecipeAuditLog).where(RecipeAuditLog.company_id == company_a.id))

    assert sorted((row.action, row.recipe_name, row.changes) for row in rows) == [
        ("create", "Exemplo de prato", None),
        ("create", "Prato dois", None),
        ("create", "Prato três", None),
    ]


async def test_a_unit_change_records_one_entry_per_recipe(
    db_session, ctx, admin_a, company_a, make_item, add_balance, make_recipe
):
    """Tech-spec 32 · case 11: inactive recipes too, from the old item to the new one."""
    cheese = await make_item(name="Queijo")
    await add_balance(cheese, 10000, Decimal("0.05"))
    await make_recipe("Pizza", lines=[(cheese, 1000)])
    await make_recipe("Antiga", lines=[(cheese, 200)], is_active=False)

    replaced = await replace(db_session, ctx, cheese, "un", 10000, 50, handlers=[recipe_replacement])

    rows = (
        await db_session.scalars(select(RecipeAuditLog).where(RecipeAuditLog.company_id == company_a.id))
    ).all()
    assert sorted((row.action, row.recipe_name, row.actor_name) for row in rows) == [
        ("unit_change", "Antiga", admin_a[0].name),
        ("unit_change", "Pizza", admin_a[0].name),
    ]
    [changed] = next(row for row in rows if row.recipe_name == "Pizza").changes["items"]["changed"]
    assert changed["from"] == {
        "item_id": str(cheese.id), "name": "Queijo", "unit": "g", "gross": "1000.000", "net": "1000.000",
    }  # fmt: skip
    assert changed["to"] == {
        "item_id": str(replaced.new.id), "name": replaced.new.name, "unit": "un", "gross": "5.000", "net": "5.000",
    }  # fmt: skip


async def test_a_refused_edit_records_nothing(client, as_admin, created_pizza, make_recipe):
    """Tech-spec 32 · case 12."""
    await make_recipe("Calzone")

    response = await client.patch(
        f"{RECIPES_URL}/{created_pizza['id']}", json={"name": "Calzone", "menu_price": "50"}, headers=as_admin
    )

    assert response.status_code == 409
    assert [entry["action"] for entry in await _history(client, as_admin, created_pizza["id"])] == ["create"]


async def test_newest_first_and_paged(client, as_admin, created_pizza):
    """Tech-spec 32 · case 13."""
    for price in ("43", "44", "45"):
        await _patch(client, as_admin, created_pizza["id"], {"menu_price": price})

    response = await client.get(history_url(created_pizza["id"]), params={"page_size": 2}, headers=as_admin)
    second = await _history(client, as_admin, created_pizza["id"], page=2, page_size=2)

    body = response.json()
    assert [entry["changes"]["menu_price"]["to"] for entry in body["data"]] == ["45.00", "44.00"]
    assert (body["meta"]["total_items"], body["meta"]["total_pages"]) == (4, 2)
    assert [entry["action"] for entry in second] == ["update", "create"]


async def test_who_reads_the_history(client, as_stockist, as_cook, as_admin_b, make_recipe):
    """Tech-spec 32 · case 14: the entries have values in R$."""
    recipe = await make_recipe("Risoto")

    assert (await client.get(history_url(recipe.id), headers=as_stockist)).status_code == 200
    cook = await client.get(history_url(recipe.id), headers=as_cook)
    other = await client.get(history_url(recipe.id), headers=as_admin_b)

    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (other.status_code, error(other)["code"]) == (404, "RECIPE_NOT_FOUND")


@pytest.mark.parametrize(
    ("statement", "refused"),
    [
        ("UPDATE recipe_audit_logs SET action = 'update'", "UPDATE on recipe_audit_logs is not allowed"),
        ("DELETE FROM recipe_audit_logs", "DELETE on recipe_audit_logs is not allowed"),
    ],
)
async def test_the_table_is_append_only(client, as_admin, created_pizza, db_session, statement, refused):
    """Tech-spec 32 · case 15."""
    with pytest.raises(DBAPIError, match=refused):
        async with db_session.begin_nested():
            await db_session.execute(text(statement))


async def test_the_guards_of_the_table_are_installed(db_session):
    """Tech-spec 32 · §6.4: one guard per row and one for emptying the table, read from the
    catalog (tgtype bits: 8 delete, 16 update, 32 truncate; 'O' is enabled)."""
    rows = await db_session.execute(
        text(
            "SELECT t.tgtype, t.tgenabled, p.proname FROM pg_trigger t JOIN pg_proc p ON p.oid = t.tgfoid "
            "WHERE t.tgrelid = 'recipe_audit_logs'::regclass AND NOT t.tgisinternal"
        )
    )
    guards = rows.all()

    assert {(enabled, function) for _, enabled, function in guards} == {("O", "recipes_block_mutation")}
    covered = 0
    for tgtype, _, _ in guards:
        covered |= tgtype
    assert covered & (8 | 16 | 32) == 8 | 16 | 32
