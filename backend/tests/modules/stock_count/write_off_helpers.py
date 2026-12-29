"""Helpers and fixtures of the validate and write off tests (Stock-Count 16), also used by the
pendings, reversal, report, closings and label tests."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLotPortion, StockMovement
from src.modules.stock_count.database.model import StockCountItem, StockCountLabel
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.inventory.label_helpers import used
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, start_count
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import item_url, live, save, submit


EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"
REASON = "Sobra conferida na prateleira"


async def validate(client, headers, execution, **body):
    body = {"purchases_attested": True} | body
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/validate", json=body, headers=headers)


async def pendings(client, headers, execution) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/pendings", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def measured(client, headers, execution, item, *parts) -> dict:
    response = await save(client, headers, execution, item, *parts)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def count_lines(db_session, item) -> list[StockMovement]:
    stmt = (
        select(StockMovement)
        .where(StockMovement.item_id == item.id, StockMovement.origin == "stock_count")
        .order_by(StockMovement.entry_number)
    )
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


async def stored_item(db_session, item: dict) -> StockCountItem:
    return await db_session.get(StockCountItem, uuid.UUID(item["id"]), populate_existing=True)


async def label_row(db_session, item: dict, lot, number: int) -> StockCountLabel:
    round_ = await live(db_session, item)
    return await db_session.scalar(
        select(StockCountLabel)
        .join(StockLotPortion, StockLotPortion.id == StockCountLabel.portion_id)
        .where(StockCountLabel.round_id == round_.id, StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
        .execution_options(populate_existing=True)
    )


async def portion_status(db_session, lot, number: int) -> str:
    return await db_session.scalar(
        select(StockLotPortion.status)
        .where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
        .execution_options(populate_existing=True)
    )


@pytest.fixture
async def tomato(make_item, with_cost):
    """10 kg at R$ 20.00/kg."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.02")
    return item


@pytest.fixture
def buy(add_movement):
    async def factory(item, grams: int, received_at):
        return await add_movement(
            item, movement_type="purchase", quantity=str(grams), input_unit="g", total_value=Decimal(grams) * Decimal("0.02"),
            unit_cost=Decimal("0.02"), average_cost_after=Decimal("0.02"), effective_at=received_at,
        )  # fmt: skip

    return factory


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


@pytest.fixture
async def portioned(sauce, make_lot):
    """5 kg in 10 portions of 0.5 kg, R$ 12.80/kg."""
    return await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")


@pytest.fixture
async def whole(sauce, make_lot):
    return await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")


async def read_all(client, headers, execution, item, lot, numbers) -> None:
    for number in numbers:
        response = await read(client, headers, execution, item, lot, number)
        assert response.status_code == 201, response.text

async def portion_id(db_session, lot, number: int) -> str:
    return str(
        await db_session.scalar(select(StockLotPortion.id).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number))
    )


def unread(*portions: str) -> list[dict]:
    """"Saída sem leitura" for the labels not found (Stock-Count 31, Q4C)."""
    return [{"portion_id": portion} for portion in portions]


def discard(portion: str, **fields) -> dict:
    return {"portion_id": portion, "cause": "Estragou", "reason": "Pote com cheiro azedo"} | fields

@pytest.fixture
async def found(client, as_admin, as_cook, sauce, portioned, as_stockist):
    """Portion 10 read by the kitchen, then found in the fridge during the count (C16)."""
    use = await used(client, as_stockist, portioned, 10)
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)
    portion_id = (await client.get(f"{item_url(execution, item)}/labels", headers=as_admin)).json()["data"][-1]["portion_id"]
    return {"execution": execution, "item": item, "use": use, "portion_id": portion_id}


@pytest.fixture
async def found_after_a_count(client, as_admin, db_session, sauce, portioned):
    """Portion 10 written off by an earlier count (not found there), then found in this one: "return" is for
    the labels that left by a count or a discard (Stock-Count 31; decisions 155 and 174)."""
    earlier, [row] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, earlier, row, portioned, range(1, 10))
    await submit(client, as_admin, earlier)
    response = await validate(client, as_admin, earlier, unread_labels=unread(await portion_id(db_session, portioned, 10)))
    assert response.status_code == 200, response.text
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)
    return {"execution": execution, "item": item, "portion_id": await portion_id(db_session, portioned, 10)}

@pytest.fixture
def manager(admin_password):  # noqa: F811
    """An admin with a real password hash: the reversal of a reading asks for it."""
    return admin_password["headers"]


async def reversal_lines(db_session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "reversal")
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


async def status_of_count(db_session, execution: dict) -> str:
    from src.modules.stock_count.database.model import StockCountExecution

    row = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)
    return row.status
