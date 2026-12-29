"""The pending orders when the unit of an item changes (Production 26 §10)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from src.modules.production.database.model import ProductionOrder, ProductionOrderItem
from src.modules.production.services.item_replacement import production_replacement
from src.modules.recipes.database.model import RecipeType
from tests.item_replacement import assert_references_first, conversion_of, plan_of, recorded_statements, replace
from tests.modules.operational.conftest import API, PIN, counter_on_test_session, device_cookie, make_cook, make_device  # noqa: F401
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio

HANDLERS = [production_replacement]
LOSS = {"kind": "loss", "category": "prep_error", "justification": "Molho queimou no fundo da panela"}


async def _required(session, order: dict, item_id) -> Decimal | None:
    return await session.scalar(
        select(ProductionOrderItem.required_base).where(
            ProductionOrderItem.order_id == uuid.UUID(order["id"]), ProductionOrderItem.item_id == item_id
        )
    )


async def _complete(client, headers, order, quantity="15"):
    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": quantity}, headers=headers)
    assert response.status_code == 200, response.text
    return (await client.get(f"{ORDERS_URL}/{order['id']}", headers=headers)).json()["data"]


async def test_a_pending_order_is_completed_at_the_same_cost(client, db_session, count_ctx, as_admin, kitchen, open_order):
    """Cases 1 and 2: 45 kg of tomato in 50 kg = 250 un are 225 un."""
    tomato = kitchen["tomate"]
    twin, order = await open_order(kitchen["molho"], "15"), await open_order(kitchen["molho"], "15")
    cost = (await _complete(client, as_admin, twin))["real_cost"]
    plan = await plan_of(db_session, count_ctx, production_replacement, tomato, conversion_of(tomato, "un", 50000, 250))
    assert plan.moved == {"production_orders": 1}
    replaced = await replace(db_session, count_ctx, tomato, "un", 50000, 250, handlers=HANDLERS)
    assert await _required(db_session, order, replaced.new.id) == 225
    assert await _required(db_session, order, tomato.id) is None
    assert (await _complete(client, as_admin, order))["real_cost"] == cost
    # The one completed before stays in kg (case 4)
    assert await _required(db_session, twin, tomato.id) == 45000


async def test_a_loss_after_the_change_leaves_the_new_item(client, db_session, count_ctx, as_admin, kitchen, open_order):
    """Case 3."""
    tomato, order = kitchen["tomate"], await open_order(kitchen["molho"], "15")
    replaced = await replace(db_session, count_ctx, tomato, "un", 50000, 250, handlers=HANDLERS)
    lines = select(func.count()).select_from(StockMovement).where(StockMovement.item_id == tomato.id)
    before = await db_session.scalar(lines)
    response = await client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=LOSS, headers=as_admin)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["loss_short"] == []
    waste = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == replaced.new.id, StockMovement.movement_type == "waste")
    )
    assert (waste.quantity, waste.total_value, waste.balance_after) == (-225, -360, 25)
    assert await db_session.scalar(lines) == before


async def test_a_cancelled_order_stays_and_a_quantity_never_vanishes(
    client, db_session, count_ctx, as_admin, kitchen, open_order
):
    """Cases 4 and 5: 7 g of salt per 3 L, in boxes of 12 kg."""
    salt = kitchen["sal"]
    cancelled, order = await open_order(kitchen["molho"], "3"), await open_order(kitchen["molho"], "0.3")
    body = {"kind": "unused", "justification": "Aberta por engano na lista"}
    response = await client.post(f"{ORDERS_URL}/{cancelled['id']}/cancellation", json=body, headers=as_admin)
    assert response.status_code == 200, response.text
    replaced = await replace(db_session, count_ctx, salt, "un", 12000, 1, handlers=HANDLERS)
    assert await _required(db_session, cancelled, salt.id) == 7
    assert await _required(db_session, order, replaced.new.id) == Decimal("0.001")


async def test_another_company_is_left_alone(
    db_session, count_ctx, client, as_admin_b, company_b, kitchen, make_item, make_category, make_recipe, add_movement
):
    """Case 6."""
    foreign = await make_item(company_b, await make_category(company_b, name="Hortifruti"), name="Tomate Italiano")
    sauce = await make_recipe("Molho B", recipe_type=RecipeType.SUB_RECIPE, company=company_b, lines=[(foreign, 1000)])
    response = await client.post(ORDERS_URL, json=selection((sauce, "2.5")), headers=as_admin_b)
    assert response.status_code == 201, response.text
    await replace(db_session, count_ctx, kitchen["tomate"], "un", 50000, 250, handlers=HANDLERS)
    assert await _required(db_session, response.json()["data"][0], foreign.id) == 1000


async def test_the_fingerprint_follows_the_pending_orders(client, db_session, count_ctx, as_admin, kitchen, open_order):
    tomato = kitchen["tomate"]
    conversion = conversion_of(tomato, "un", 50000, 250)

    async def fingerprint() -> str:
        return (await plan_of(db_session, count_ctx, production_replacement, tomato, conversion)).fingerprint

    empty = await fingerprint()
    await open_order(kitchen["massa"], "1")  # no tomato in it
    assert await fingerprint() == empty
    order = await open_order(kitchen["molho"], "15")
    assert await fingerprint() != empty
    await _complete(client, as_admin, order)
    assert await fingerprint() == empty


@pytest.mark.parametrize("from_device", [False, True])
async def test_the_lock_of_the_references_comes_first(
    client, db_session, as_admin, kitchen, open_order, make_device, make_cook, from_device  # noqa: F811
):
    """Case 7: the app and the shared device of the kitchen call the same use cases."""
    if from_device:
        _, token = await make_device()
        cook = await make_cook("Bruno")
        headers, url, signature = device_cookie(token), f"{API}/production/orders", {"operator_id": str(cook.id), "pin": PIN}
    else:
        headers, url, signature = as_admin, ORDERS_URL, {}
    first, second = await open_order(kitchen["molho"], "3"), await open_order(kitchen["molho"], "3")
    declared = {"operator_id": signature["operator_id"]} if from_device else {}
    for path, body in (
        ("", selection((kitchen["molho"], "3")) | declared),
        (f"/{first['id']}/completion", {"actual_quantity": "3"} | signature),
        (f"/{second['id']}/cancellation", LOSS | signature),
    ):
        with recorded_statements() as statements:
            response = await client.post(url + path, json=body, headers=headers)
        assert response.status_code in (200, 201), response.text
        assert_references_first(statements)
    assert await db_session.scalar(select(func.count()).select_from(ProductionOrder)) == 3
