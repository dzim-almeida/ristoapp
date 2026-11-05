"""Shelf lives of the production orders (Production 07 · cases 01 to 08; decisions 55 to 57)."""

from decimal import Decimal

import pytest
from sqlalchemy import select, update

from src.modules.production.database.model import ProductionOrderShelfLife
from src.modules.recipes.database.model import RecipeShelfLife
from tests.modules.production.conftest import ORDERS_URL, error, selection

pytestmark = pytest.mark.anyio


async def test_preview_of_a_recipe_without_shelf_life_is_refused(client, as_admin, kitchen_semi):
    """Production 07 · case 01."""
    response = await client.post(f"{ORDERS_URL}/preview", json=selection((kitchen_semi["risoto"], "2")), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("RECIPE_WITHOUT_SHELF_LIFE", "lines.0.recipe_id")
    assert error(response)["message"] == "Cadastre a validade na ficha técnica para abrir esta produção (admin ou estoquista)."


async def test_opening_a_recipe_without_shelf_life_creates_nothing(client, as_admin, kitchen_semi):
    """Production 07 · case 02."""
    response = await client.post(ORDERS_URL, json=selection((kitchen_semi["molho"], "3"), (kitchen_semi["risoto"], "2")), headers=as_admin)
    listing = await client.get(ORDERS_URL, headers=as_admin)

    assert (response.status_code, error(response)["field"]) == (422, "lines.1.recipe_id")
    assert listing.json()["meta"]["total_items"] == 0


async def test_opening_copies_the_shelf_lives_in_order(db_session, open_order, risoto):
    """Production 07 · case 03."""
    order = await open_order(risoto["risoto"], "2")

    rows = list(await db_session.scalars(select(ProductionOrderShelfLife).order_by(ProductionOrderShelfLife.position)))
    assert [(r.conservation_mode_name, r.shelf_life_hours, r.copied_at_completion) for r in rows] == [
        ("Refrigerado Risoto", 72, False),
        ("Congelado", 720, False),
    ]
    assert {r.order_id for r in rows} == {__import__("uuid").UUID(order["id"])}


async def test_editing_the_recipe_later_does_not_change_the_order(db_session, client, as_admin, open_order, risoto):
    """Production 07 · case 04 (decision 55)."""
    order = await open_order(risoto["risoto"], "2")
    await db_session.execute(update(RecipeShelfLife).where(RecipeShelfLife.recipe_id == risoto["risoto"].id).values(shelf_life_hours=24))

    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]

    assert [line["shelf_life"]["hours"] for line in detail["shelf_lives"]] == [72, 720]


async def test_an_order_from_before_the_lots_copies_at_completion(db_session, client, as_admin, open_order, kitchen):
    """Production 07 · case 05 (decision 57): the copies are removed to stand for the old order."""
    order = await open_order(kitchen["molho"], "3")
    await db_session.execute(ProductionOrderShelfLife.__table__.delete())

    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "3"}, headers=as_admin)

    assert response.status_code == 200, response.text
    rows = list(await db_session.scalars(select(ProductionOrderShelfLife)))
    assert [(r.shelf_life_hours, r.copied_at_completion) for r in rows] == [(72, True)]
    assert response.json()["data"]["lot"]["conservation_mode"]["shelf_life"]["hours"] == 72


async def test_an_old_order_whose_recipe_has_no_shelf_life(db_session, client, as_admin, open_order, kitchen):
    """Production 07 · case 06."""
    order = await open_order(kitchen["molho"], "3")
    await db_session.execute(ProductionOrderShelfLife.__table__.delete())
    await db_session.execute(RecipeShelfLife.__table__.delete().where(RecipeShelfLife.recipe_id == kitchen["molho"].id))

    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "3"}, headers=as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["message"]) == (
        "RECIPE_WITHOUT_SHELF_LIFE",
        "Cadastre a validade na ficha técnica para concluir esta produção.",
    )


async def test_preview_shows_the_separated_of_semi_prepared_items_only(client, as_admin, risoto, separate_for):
    """Production 07 · case 07 (V4)."""
    await separate_for(item=risoto["caldo"], quantity="0.3")

    data = (await client.post(f"{ORDERS_URL}/preview", json=selection((risoto["risoto"], "2")), headers=as_admin)).json()["data"]

    by_name = {row["item"]["name"]: row for row in data["items"]}
    assert by_name["Caldo de Frango"]["separated_quantity"] == "0.300"
    assert by_name["Tomate Italiano"]["separated_quantity"] is None


async def test_preview_status_stays_by_the_free_stock(client, as_admin, risoto):
    """Production 07 · case 08: nothing separated, the order still opens."""
    data = (await client.post(f"{ORDERS_URL}/preview", json=selection((risoto["risoto"], "2")), headers=as_admin)).json()["data"]

    caldo = next(row for row in data["items"] if row["item"]["name"] == "Caldo de Frango")
    assert (caldo["separated_quantity"], caldo["status"], data["can_open"]) == ("0.000", "available", True)


async def test_a_mode_copied_by_an_order_cannot_be_deleted(db_session, client, as_admin, open_order, risoto):
    """Production decision 93 A: the production reports its use of the mode to the inventory."""
    await open_order(risoto["risoto"], "2")
    await db_session.execute(RecipeShelfLife.__table__.delete().where(RecipeShelfLife.recipe_id == risoto["risoto"].id))

    response = await client.delete(f"/api/v1/inventory/conservation-modes/{risoto['frozen'].id}", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "CONSERVATION_MODE_IN_USE")
