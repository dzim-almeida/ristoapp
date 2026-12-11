"""Helpers and fixtures of the recount, validation and result tests (Stock-Count 06 §10)."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent, StockCountRound
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, counted, save_parts, start_count, unit


EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def keys_of(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


def item_url(execution: dict, item: dict) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}"


async def recount(client, headers, execution, item, *, version: int = 2, reason: str = "Conferir de novo", **extra):
    return await client.post(
        f"{item_url(execution, item)}/recount", json={"version": version, "reason": reason, **extra}, headers=headers
    )


async def validate(client, headers, execution, **body):
    """Stock-Count 16: the purchases are attested unless the test says otherwise."""
    body = {"purchases_attested": True} | body
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/validate", json=body, headers=headers)


def accept_cheese(submitted) -> dict:
    """The 1 kg surplus of Queijo is above its tolerance (Stock-Count 16 §6.5)."""
    return {"accepted_surpluses": [{"item_id": submitted["items"][1]["id"], "reason": "Sobra conferida na prateleira"}]}


async def events(db_session, execution, event_type: str) -> list[StockCountEvent]:
    stmt = select(StockCountEvent).where(
        StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == event_type
    )
    return list(await db_session.scalars(stmt))


async def rounds_of(db_session, item) -> list[StockCountRound]:
    stmt = select(StockCountRound).where(StockCountRound.count_item_id == uuid.UUID(item["id"])).order_by(StockCountRound.number)
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


@pytest.fixture
async def pantry(make_item, with_cost):
    meat, cheese, rice = (await make_item(name="Carne"), await make_item(name="Queijo"), await make_item(name="Arroz"))
    await with_cost(meat, 10000, "0.08")
    await with_cost(cheese, 12000, "0.04")
    await with_cost(rice, 5000, "0.005")
    return {"meat": meat, "cheese": cheese, "rice": rice}


@pytest.fixture
async def submitted(client, as_admin, pantry):
    plan = [(pantry["meat"], [unit("8", "kg")]), (pantry["cheese"], [unit("13", "kg")]), (pantry["rice"], [unit("5", "kg")])]
    execution, items = await counted(client, as_admin, plan)
    return {"execution": execution, "items": items}

@pytest.fixture
async def moved(client, as_admin, pantry, add_movement):
    """A count whose Carne moved after it was measured (Stock-Count 15: before it would be the marker)."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    for row, quantity in zip(items, ("9.5", "5"), strict=True):
        await save_parts(client, as_admin, execution, row, unit(quantity, "kg"))
    await add_movement(pantry["meat"], movement_type="stock_adjustment", reason="Perda", quantity="-500", input_unit="g")
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)
    return {"execution": execution, "items": items}
