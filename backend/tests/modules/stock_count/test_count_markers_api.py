"""The marker of an item and the differences against it (Stock-Count 15 §10, cases 01 to 07, 16 and 20)."""

import asyncio
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.public import get_unlotted_balances
from src.modules.stock_count.database.model import StockCountMeasurement, StockCountRound
from tests.modules.inventory.test_label_use_api import read as use
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, committed_item, error, start_count, unit
from tests.modules.stock_count.conftest import submit_body

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def item_url(execution: dict, item: dict) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}"


async def save(client, headers, execution, item, *parts, version: int | None = None, **body):
    return await client.patch(
        item_url(execution, item),
        json={"version": version or item["version"], "measurements": list(parts)} | body,
        headers=headers,
    )


async def submit(client, headers, execution):
    response = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", json=submit_body(), headers=headers)
    assert response.status_code == 200, response.text


async def result(client, headers, execution) -> list[dict]:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def live(db_session, item: dict) -> StockCountRound:
    return await db_session.scalar(
        select(StockCountRound)
        .where(StockCountRound.count_item_id == uuid.UUID(item["id"]), StockCountRound.status.in_(("open", "submitted")))
        .execution_options(populate_existing=True)
    )


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    return item


@pytest.fixture
def buy(add_movement):
    async def factory(item, grams: int):
        return await add_movement(
            item, movement_type="purchase", quantity=str(grams), input_unit="g", total_value=Decimal("1.00"),
            unit_cost=Decimal("0.001"), average_cost_after=Decimal("0.008"),
        )  # fmt: skip

    return factory


@pytest.fixture
def adjust(add_movement):
    async def factory(item, grams: int):
        return await add_movement(item, movement_type="stock_adjustment", reason="Contagem", quantity=str(grams), input_unit="g")

    return factory


async def test_a_movement_before_and_after_the_measuring(client, as_admin, tomato, make_item, with_cost, adjust):
    """Case 01 (decision 108): what happened before the first save is not a difference."""
    onion = await make_item(name="Cebola")
    await with_cost(onion, 4000, "0.005")
    execution, items = await start_count(client, as_admin, [tomato, onion])
    rows = {row["item"]["name"]: row for row in items}
    await adjust(tomato, 5000)
    await save(client, as_admin, execution, rows["Tomate"], unit("15", "kg"))
    await save(client, as_admin, execution, rows["Cebola"], unit("4", "kg"))
    await adjust(onion, 1000)
    await submit(client, as_admin, execution)

    found = {row["item"]["name"]: row for row in await result(client, as_admin, execution)}

    assert (found["Tomate"]["expected"], found["Tomate"]["difference"], found["Tomate"]["moved_during_count"]) == ("15.000", "0.000", False)
    assert (found["Cebola"]["expected"], found["Cebola"]["difference"], found["Cebola"]["moved_during_count"]) == ("4.000", "0.000", True)


async def test_the_first_save_takes_the_marker(client, as_admin, tomato, db_session):
    """Case 02."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    before = await live(db_session, item)
    assert (before.marked_at, before.marker_balance) == (None, None)

    asked = datetime.now(UTC)
    first = await save(client, as_admin, execution, item, unit("9", "kg"))
    taken = await live(db_session, item)
    marker = (taken.marker_balance, taken.marker_average_cost, taken.marker_entry, taken.marker_unlotted, taken.marked_at)
    second = await save(client, as_admin, execution, first.json()["data"], unit("8", "kg"))
    again = await live(db_session, item)

    assert marker[:2] == (Decimal(10000), Decimal("0.008")) and marker[2] > 0 and marker[3] is None
    assert asked <= marker[4] <= datetime.now(UTC)
    assert second.status_code == 200 and second.json()["data"]["measured_at"] is not None
    assert (again.marker_balance, again.marker_average_cost, again.marker_entry, again.marker_unlotted, again.marked_at) == marker


async def test_a_movement_between_two_saves(client, as_admin, tomato, adjust, db_session):
    """Case 03: no balance in the refusal, nothing written."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    saved = (await save(client, as_admin, execution, item, unit("9", "kg"))).json()["data"]
    await adjust(tomato, 5000)
    await adjust(tomato, -5000)  # the same balance, another line

    response = await save(client, as_admin, execution, saved, unit("7", "kg"))

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_MOVED_WHILE_MEASURING")
    assert error(response)["message"] == "O estoque deste insumo mudou durante a medição. Meça o insumo de novo."
    assert error(response)["details"] == []
    parts = list(await db_session.scalars(select(StockCountMeasurement).where(StockCountMeasurement.round_id == (await live(db_session, item)).id)))
    assert [part.base_quantity for part in parts] == [Decimal(9000)]


async def test_measuring_again(client, as_admin, tomato, adjust, db_session):
    """Case 04."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    saved = (await save(client, as_admin, execution, item, unit("9", "kg"))).json()["data"]
    old = (await live(db_session, item)).marker_entry
    await adjust(tomato, 5000)

    response = await save(client, as_admin, execution, saved, unit("15", "kg"), restart=True)
    await submit(client, as_admin, execution)

    assert response.status_code == 200, response.text
    round_ = await live(db_session, item)
    assert round_.marker_balance == Decimal(15000) and round_.marker_entry > old
    assert await db_session.scalar(select(func.count()).where(StockCountMeasurement.round_id == round_.id)) == 1
    [row] = await result(client, as_admin, execution)
    assert (row["difference"], row["moved_during_count"]) == ("0.000", False)


async def test_a_recount_takes_another_marker(client, as_admin, tomato, adjust, db_session):
    """Case 05."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await save(client, as_admin, execution, item, unit("9", "kg"))
    await submit(client, as_admin, execution)
    asked = await client.post(
        f"{item_url(execution, item)}/recount", json={"version": 2, "reason": "Conferir de novo"}, headers=as_admin
    )
    assert asked.status_code == 200, asked.text
    assert (await live(db_session, item)).marked_at is None
    await adjust(tomato, 2000)

    await save(client, as_admin, execution, asked.json()["data"], unit("12", "kg"))
    await submit(client, as_admin, execution)

    assert (await live(db_session, item)).marker_balance == Decimal(12000)
    assert (await result(client, as_admin, execution))[0]["difference"] == "0.000"


async def test_an_empty_list_of_parts(client, as_admin, tomato, make_item, make_lot):
    """Case 06 (D1)."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"))
    execution, items = await start_count(client, as_admin, [tomato, sauce])
    rows = {row["item"]["name"]: row for row in items}

    semi = await save(client, as_admin, execution, rows["Molho"])
    raw = await save(client, as_admin, execution, rows["Tomate"])

    assert (semi.status_code, semi.json()["data"]["status"]) == (200, "counted")
    assert (raw.status_code, error(raw)["code"], error(raw)["field"]) == (422, "MEASUREMENT_INVALID", "measurements")


async def test_a_reading_in_the_kitchen_while_counting(client, as_admin, as_cook, make_item, make_lot, adjust):
    """Case 07 (D2): labels never refuse; the "Sem lote" does."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"))
    execution, [item] = await start_count(client, as_admin, [sauce])
    saved = (await save(client, as_admin, execution, item)).json()["data"]
    assert (await use(client, as_cook, lot, 1)).status_code == 201

    after_reading = await save(client, as_admin, execution, saved)
    await adjust(sauce, 300)
    after_unlotted = await save(client, as_admin, execution, after_reading.json()["data"], unit("300", "g"))
    label = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/labels", json={"lot_id": str(lot.id), "portion_number": 2}, headers=as_admin)

    assert label.status_code == 201, label.text  # a label is settled by itself
    assert after_reading.status_code == 200, after_reading.text
    assert (after_unlotted.status_code, error(after_unlotted)["code"]) == (409, "ITEM_MOVED_WHILE_MEASURING")


async def test_the_unlotted_of_a_semi_prepared_item(client, as_admin, make_item, make_lot, adjust, db_session, count_ctx):
    """Case 16 (decision 100)."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    await adjust(sauce, 2000)
    lot = await make_lot(sauce, code="OP-2026-084", quantity=1000, portions=(2, "500"))
    assert await get_unlotted_balances(db_session, count_ctx, [sauce.id]) == {sauce.id: Decimal(2000)}
    execution, [item] = await start_count(client, as_admin, [sauce])
    for number in (1, 2):
        await client.post(f"{EXECUTIONS_URL}/{execution['id']}/labels", json={"lot_id": str(lot.id), "portion_number": number}, headers=as_admin)
    item = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]  # the readings moved its version
    assert (await save(client, as_admin, execution, item, unit("1.6", "kg"))).status_code == 200
    await submit(client, as_admin, execution)

    [row] = await result(client, as_admin, execution)

    assert (row["expected"], row["physical"], row["difference"]) == ("3.000", "2.600", "-0.400")


async def test_the_open_count_shows_the_marker(client, as_admin, tomato, adjust):
    """The expected of an open count is the stock measured against."""
    execution, [item] = await start_count(client, as_admin, [tomato], modality="open")
    assert item["expected"] == "10.000"
    await adjust(tomato, 1000)

    saved = await save(client, as_admin, execution, item, unit("9", "kg"))

    assert saved.json()["data"]["expected"] == "11.000"


async def test_the_accuracy_of_the_list(client, as_admin, tomato, make_item, make_lot):
    """Case 20: the list and the summary agree, with raw and semi-prepared items."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"))
    broth = await make_item(name="Caldo", kind="semi_prepared")
    execution, items = await start_count(client, as_admin, [tomato, sauce, broth])
    rows = {row["item"]["name"]: row for row in items}
    await save(client, as_admin, execution, rows["Tomate"], unit("10", "kg"))
    await save(client, as_admin, execution, rows["Molho"])  # no label read: 5 kg missing
    await save(client, as_admin, execution, rows["Caldo"])
    await submit(client, as_admin, execution)

    summary = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]
    [listed] = (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"]

    assert (summary["items_with_difference"], summary["accuracy"]) == (1, "66.67")
    assert listed["accuracy"] == "66.67"


async def test_two_first_saves(committed_stock_count_company):
    """Case 19: one marker per item; the second save of the same item waits and conflicts."""
    company = committed_stock_count_company
    items = [await committed_item(company, name) for name in ("Arroz", "Feijão")]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        execution, rows = await start_count(client, company["admin"], items)
        answers = await asyncio.wait_for(
            asyncio.gather(
                save(client, company["admin"], execution, rows[0], unit("1", "kg")),
                save(client, company["admin"], execution, rows[0], unit("2", "kg")),
                save(client, company["admin"], execution, rows[1], unit("3", "kg")),
            ),
            timeout=30,
        )

    assert sorted(a.status_code for a in answers[:2]) == [200, 409] and answers[2].status_code == 200
    refused = next(a for a in answers[:2] if a.status_code == 409)
    assert error(refused)["code"] == "ITEM_VERSION_CONFLICT"
    async with company["factory"]() as session:
        marked = select(func.count()).where(
            StockCountRound.company_id == company["company"].id, StockCountRound.marked_at.is_not(None)
        )
        assert await session.scalar(marked) == 2
