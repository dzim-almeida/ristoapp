"""Production 22 · cases 18 to 21: in the app the cook only reads (count decision 159); open, complete and
cancel stay with the admin and the stockist, and with the cook on the device."""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import StockMovement
from src.modules.production.database.model import ProductionOrder
from src.modules.production.database import repository
from tests.modules.production.conftest import ORDERS_URL, error, seed_committed_molho, selection

pytestmark = pytest.mark.anyio

UNUSED = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}
LOSS = {"kind": "loss", "category": "prep_error", "justification": "Molho queimou no fundo da panela"}


async def test_the_cook_does_not_open_complete_nor_cancel_in_the_app(db_session, client, as_cook, kitchen, open_order):
    """Case 18."""
    pending = await open_order(kitchen["molho"], "3")

    opened = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "3")), headers=as_cook)
    completed = await client.post(f"{ORDERS_URL}/{pending['id']}/completion", json={"actual_quantity": "3"}, headers=as_cook)
    unused = await client.post(f"{ORDERS_URL}/{pending['id']}/cancellation", json=UNUSED, headers=as_cook)
    lost = await client.post(f"{ORDERS_URL}/{pending['id']}/cancellation", json=LOSS, headers=as_cook)

    for response in (opened, completed, unused, lost):
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    stored = await db_session.get(ProductionOrder, uuid.UUID(pending["id"]), populate_existing=True)
    assert stored.status == "pending"
    assert await db_session.scalar(select(func.count()).select_from(ProductionOrder)) == 1


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_the_admin_and_the_stockist_still_write(client, headers_of, kitchen, role):
    """Case 18, the other side."""
    opened = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "3")), headers=headers_of[role])
    order_id = opened.json()["data"][0]["id"]
    completed = await client.post(f"{ORDERS_URL}/{order_id}/completion", json={"actual_quantity": "3"}, headers=headers_of[role])

    assert (opened.status_code, completed.status_code) == (201, 200)


async def test_the_cook_reads_lists_details_and_previews(client, as_cook, kitchen, open_order):
    """Case 19."""
    order = await open_order(kitchen["molho"], "3")

    listed = await client.get(ORDERS_URL, headers=as_cook)
    detail = await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_cook)
    preview = await client.post(f"{ORDERS_URL}/preview", json=selection((kitchen["molho"], "3")), headers=as_cook)

    assert (listed.status_code, detail.status_code, preview.status_code) == (200, 200, 200)


async def test_an_order_of_another_company_is_not_found_and_nothing_is_written(db_session, client, as_admin_b, kitchen, open_order):
    """Case 20."""
    order = await open_order(kitchen["molho"], "3")

    completed = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "3"}, headers=as_admin_b)
    unused = await client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=UNUSED, headers=as_admin_b)
    lost = await client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=LOSS, headers=as_admin_b)

    for response in (completed, unused, lost):
        assert (response.status_code, error(response)["code"]) == (404, "ORDER_NOT_FOUND")
    stored = await db_session.get(ProductionOrder, uuid.UUID(order["id"]), populate_existing=True)
    assert (stored.status, stored.labels_read_confirmed, stored.loss_short_item_ids) == ("pending", None, None)
    lines = await db_session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.reference_id == stored.id))
    assert lines == 0


@pytest.fixture
def slow_order_read(monkeypatch):
    original = repository.get_order

    async def slow(*args, **kwargs):
        order = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return order

    monkeypatch.setattr(repository, "get_order", slow)


async def _with_semi_line(setup, molho) -> None:
    """A semi-prepared line in the recipe, so the check is asked (count decision 157)."""
    from src.modules.recipes.database.model import RecipeItem
    from tests.modules.production.conftest import _item

    async with setup["factory"]() as session:
        caldo = _item(
            setup["company"], setup["admin_id"], setup["category"].id, "Caldo de Frango", group_id=setup["group"].id,
            kind="semi_prepared", base_unit="ml", unit="l",
        )  # fmt: skip
        session.add(caldo)
        await session.flush()
        session.add(
            RecipeItem(
                company_id=setup["company"].id, recipe_id=molho.id, inventory_item_id=caldo.id, position=1, input_unit="ml",
                gross_quantity=Decimal(1000), net_quantity=Decimal(1000), correction_factor=Decimal(1), gross_base=Decimal(1000),
            )
        )  # fmt: skip
        await session.commit()


async def test_two_completions_with_the_check_close_the_order_once(committed_production_company, slow_order_read):
    """Case 21: a recipe with a semi-prepared item, both with the check."""
    setup = committed_production_company
    molho = await seed_committed_molho(setup)
    await _with_semi_line(setup, molho)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        opened = await client.post(ORDERS_URL, json=selection((molho, "3")), headers=setup["admin"])
        order_id = opened.json()["data"][0]["id"]
        url = f"{ORDERS_URL}/{order_id}/completion"
        body = {"actual_quantity": "3", "labels_read": True}
        responses = await asyncio.gather(client.post(url, json=body, headers=setup["admin"]), client.post(url, json=body, headers=setup["admin"]))

    assert sorted(response.status_code for response in responses) == [200, 409]
    refused = next(response for response in responses if response.status_code == 409)
    assert refused.json()["error"]["code"] == "ORDER_NOT_PENDING"
    async with setup["factory"]() as session:
        outputs = await session.scalar(
            select(func.count()).select_from(StockMovement).where(
                StockMovement.reference_id == uuid.UUID(order_id), StockMovement.movement_type == "production_output"
            )
        )
        order = await session.get(ProductionOrder, uuid.UUID(order_id))
    assert (outputs, order.status, order.labels_read_confirmed) == (1, "completed", True)
