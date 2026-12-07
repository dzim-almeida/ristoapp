"""Production 17: the production contract of the operational mode."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import TypeAdapter
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from src.modules.production import public
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio

DEVICE_ID = uuid.UUID("7c2d1e0f-3a4b-4c5d-8e9f-0a1b2c3d4e5f")


@dataclass(frozen=True)
class ReadOnlyContext:
    company_id: uuid.UUID
    role: str


def _person(user, company, name: str, role=CompanyRole.COOK) -> SecurityContext:
    return SecurityContext(user_id=user.id, company_id=company.id, role=role, name=name)


def _selection(recipe, quantity="15") -> public.OrderSelectionRequest:
    return public.OrderSelectionRequest.model_validate(selection((recipe, quantity)))


async def _order(session, order_id) -> ProductionOrder:
    return await session.scalar(
        select(ProductionOrder).where(ProductionOrder.id == order_id).execution_options(populate_existing=True)
    )


async def _lines(session, order_id) -> list[StockMovement]:
    rows = await session.scalars(select(StockMovement).where(StockMovement.reference_id == order_id))
    return list(rows)


@pytest.fixture
def cook(cook_a, company_a) -> SecurityContext:
    return _person(cook_a[0], company_a, "Cozinheiro A")


async def test_reads_without_user_match_a_cook(db_session, kitchen, open_order, company_a, cook):
    """Production 17 · case 1."""
    opened = await open_order(kitchen["molho"], "15")
    device = ReadOnlyContext(company_a.id, "cook")

    assert await public.list_orders(db_session, device, public.OrdersQuery()) == await public.list_orders(
        db_session, cook, public.OrdersQuery()
    )
    order_id = uuid.UUID(opened["id"])
    assert await public.get_order_out(db_session, device, order_id) == await public.get_order_out(db_session, cook, order_id)
    today = datetime.now(UTC)
    query = public.OrdersSummaryQuery(day_from=today - timedelta(days=1), day_to=today + timedelta(days=1))
    assert await public.get_orders_summary(db_session, device, query) == await public.get_orders_summary(db_session, cook, query)
    preview = await public.preview_orders(db_session, device, _selection(kitchen["molho"]))
    assert preview == await public.preview_orders(db_session, cook, _selection(kitchen["molho"]))


async def test_open_with_device_writes_the_opened_device(db_session, kitchen, cook):
    """Production 17 · case 2 (revision 1: reservations hold no device; the order does)."""
    [created] = await public.open_orders(db_session, cook, _selection(kitchen["molho"]), device_id=DEVICE_ID)

    order = await _order(db_session, created.id)
    assert (order.opened_device_id, order.closed_device_id) == (DEVICE_ID, None)
    assert (order.created_by_name, order.created_by) == ("Cozinheiro A", cook.user_id)


async def test_complete_with_device_writes_the_closed_device_and_the_ledger(db_session, kitchen, cook):
    """Production 17 · case 3."""
    [created] = await public.open_orders(db_session, cook, _selection(kitchen["molho"]))

    await public.complete_order(
        db_session, cook, created.id, public.CompletionRequest(actual_quantity="15"), device_id=DEVICE_ID
    )

    order = await _order(db_session, created.id)
    lines = await _lines(db_session, created.id)
    assert order.closed_device_id == DEVICE_ID
    assert order.opened_device_id is None
    assert lines and {line.device_id for line in lines} == {str(DEVICE_ID)}


@pytest.mark.parametrize("kind", ["unused", "loss"])
async def test_cancel_with_device_writes_the_closed_device(db_session, kitchen, cook, kind):
    """Production 17 · case 4."""
    [created] = await public.open_orders(db_session, cook, _selection(kitchen["molho"]))
    body = {"kind": kind, "justification": "Molho queimou no fundo da panela"}
    if kind == "loss":
        body["category"] = "prep_error"
    await public.cancel_order(
        db_session, cook, created.id, TypeAdapter(public.CancellationRequest).validate_python(body), device_id=DEVICE_ID
    )

    order = await _order(db_session, created.id)
    losses = await db_session.scalars(select(StockDeclaredLoss.device_id).where(StockDeclaredLoss.reference_id == created.id))
    assert order.closed_device_id == DEVICE_ID
    lines = await _lines(db_session, created.id)
    # With a loss the raw items leave the ledger as waste (Production 22; count decision 158)
    assert {(line.movement_type, line.device_id) for line in lines} == ({("waste", str(DEVICE_ID))} if kind == "loss" else set())
    assert set(losses) == ({str(DEVICE_ID)} if kind == "loss" else set())


async def test_responsible_is_who_opened_while_pending_and_who_closed_after(client, db_session, kitchen, company_a, cook_a, as_admin, as_stockist):
    """Production 17 · case 5 (operational decision 48)."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_admin)
    order_id = response.json()["data"][0]["id"]

    pending = (await client.get(f"{ORDERS_URL}/{order_id}", headers=as_stockist)).json()["data"]
    await client.post(f"{ORDERS_URL}/{order_id}/completion", json={"actual_quantity": "15"}, headers=as_stockist)
    closed = (await client.get(f"{ORDERS_URL}/{order_id}", headers=as_admin)).json()["data"]
    listed = (await client.get(ORDERS_URL, headers=as_admin)).json()["data"]

    assert (pending["author_name"], pending["responsible_name"]) == ("Admin A", "Admin A")
    assert (closed["author_name"], closed["responsible_name"]) == ("Admin A", "Estoquista A")
    assert [row["responsible_name"] for row in listed if row["id"] == order_id] == ["Estoquista A"]


async def test_without_device_the_columns_stay_empty(client, db_session, kitchen, as_admin):
    """Production 17 · case 6: the routes of the app, as today."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_admin)
    order_id = uuid.UUID(response.json()["data"][0]["id"])
    await client.post(f"{ORDERS_URL}/{order_id}/completion", json={"actual_quantity": "15"}, headers=as_admin)

    order = await _order(db_session, order_id)
    assert (order.opened_device_id, order.closed_device_id) == (None, None)
    assert {line.device_id for line in await _lines(db_session, order_id)} == {None}
