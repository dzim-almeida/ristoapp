"""Labels read in a count and the weight of the pots (Stock-Count 15 §10, cases 08 to 18)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLotPortion, StockMovement
from src.modules.stock_count.database.model import StockCountLabel
from tests.modules.inventory.label_helpers import legacy_pot_read
from tests.modules.inventory.test_label_use_api import read as use
from tests.modules.inventory.test_label_use_api import set_status
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count
from tests.modules.stock_count.test_count_markers_api import item_url, live, result, save, submit

pytestmark = pytest.mark.anyio


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


@pytest.fixture
async def portioned(sauce, make_lot):
    """5 kg in 10 portions of 0.5 kg."""
    return await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")


@pytest.fixture
async def whole(sauce, make_lot):
    return await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")


def labels_url(execution, item) -> str:
    return f"{item_url(execution, item)}/labels"


async def read(client, headers, execution, item, lot=None, number: int = 1, **body):
    """One reading for the whole count (revision 1): `item` is only where the label is expected to go."""
    target = {"lot_id": str(lot.id), "portion_number": number} if lot is not None else {}
    return await client.post(f"{STOCK_COUNT_URL}/executions/{execution['id']}/labels", json=target | body, headers=headers)


async def listed(client, headers, execution, item) -> list[dict]:
    response = await client.get(labels_url(execution, item), headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_by_code_and_by_qr(client, as_admin, db_session, sauce, portioned):
    """Case 08: reading again keeps one row."""
    execution, [item] = await start_count(client, as_admin, [sauce])

    by_code = await read(client, as_admin, execution, item, code=" op-2026-084-3 ")
    by_qr = await read(client, as_admin, execution, item, portioned, 3)

    assert (by_code.status_code, by_qr.status_code) == (201, 201), by_code.text
    data = by_qr.json()["data"]["label"]
    assert by_qr.json()["data"]["item"] | {"version": 0} == {"id": item["id"], "name": "Molho", "status": "counted", "version": 0}
    assert (data["label"], data["label_code"], data["portioning"], data["read_by_name"]) == (
        "Porção 3 de 10", "OP-2026-084-3", "portions", "Admin A",
    )  # fmt: skip
    assert (data["weight"], data["already_used"]) == (None, False) and data["read_at"] is not None
    round_ = await live(db_session, item)
    read_rows = select(func.count()).where(StockCountLabel.round_id == round_.id, StockCountLabel.read_at.is_not(None))
    assert await db_session.scalar(read_rows) == 1
    assert round_.marked_at is not None
    row = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]
    assert (row["labels_read"], row["status"], row["version"]) == (1, "counted", 3)  # a reading counts its item (revision 1)


async def test_the_weight_of_a_pot(client, as_admin, sauce, portioned, whole):
    """Case 09."""
    execution, [item] = await start_count(client, as_admin, [sauce])

    missing = await read(client, as_admin, execution, item, whole)
    half = await read(client, as_admin, execution, item, whole, weight="3.5")
    liters = await read(client, as_admin, execution, item, whole, weight="3.5", weight_unit="l")
    fraction = await read(client, as_admin, execution, item, whole, weight="0.5", weight_unit="g")
    negative = await read(client, as_admin, execution, item, whole, weight="-1", weight_unit="kg")
    number = await read(client, as_admin, execution, item, whole, weight=1, weight_unit="kg")
    portion = await read(client, as_admin, execution, item, portioned, weight="0.5", weight_unit="kg")
    zero = await read(client, as_admin, execution, item, whole, weight="0", weight_unit="kg")
    weighed = await read(client, as_admin, execution, item, code="OP-2026-085", weight="3500", weight_unit="g")

    assert [(r.status_code, error(r)["code"]) for r in (missing, half, liters, fraction, negative, number, portion)] == [
        (422, "LABEL_WEIGHT_REQUIRED"), (422, "LABEL_WEIGHT_REQUIRED"), (422, "MEASUREMENT_INVALID"), (422, "MEASUREMENT_INVALID"),
        (422, "VALIDATION_ERROR"), (422, "VALIDATION_ERROR"), (422, "LABEL_WEIGHT_NOT_ALLOWED"),
    ]  # fmt: skip
    assert (error(liters)["field"], error(fraction)["field"]) == ("weight_unit", "weight")
    assert (zero.status_code, zero.json()["data"]["label"]["weight"]) == (201, "0.000")
    assert (weighed.status_code, weighed.json()["data"]["label"]["weight"]) == (201, "3.500")


async def test_refused_labels(client, as_admin, db_session, sauce, portioned, make_item, make_lot):
    """Case 10 (revision 1): a label of an item outside the count is refused, never put elsewhere."""
    broth = await make_item(name="Caldo", kind="semi_prepared")
    other = await make_lot(broth, code="OP-2026-090", quantity=1000, portions=(2, "500"))
    raw = await make_item(name="Tomate")
    await set_status(db_session, portioned, 2, "replaced")
    execution, items = await start_count(client, as_admin, [sauce, raw])
    rows = {row["item"]["name"]: row for row in items}

    responses = [
        await read(client, as_admin, execution, rows["Molho"], other),
        await read(client, as_admin, execution, rows["Molho"], portioned, 2),
        await read(client, as_admin, execution, rows["Molho"], code="OP-2026-999-1"),
        await read(client, as_admin, execution, rows["Molho"], portioned, 99),
        await read(client, as_admin, execution, rows["Molho"]),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [
        (422, "LABEL_ITEM_NOT_IN_COUNT"), (409, "PORTION_REPLACED"), (404, "LOT_NOT_FOUND"), (404, "PORTION_NOT_FOUND"),
        (422, "VALIDATION_ERROR"),
    ]  # fmt: skip
    assert error(responses[0])["message"] == "Esta etiqueta é de Caldo, que não está nesta contagem."
    statuses = {row["item"]["name"]: row["status"] for row in (await client.get(f"{STOCK_COUNT_URL}/executions/{execution['id']}/items", headers=as_admin)).json()["data"]}
    assert statuses == {"Molho": "pending", "Tomate": "pending"}


async def test_one_reading_for_the_whole_count(client, as_admin, sauce, portioned, make_item, make_lot):
    """Revision 1 (decision 110, revision 6): each label goes to its own item."""
    broth = await make_item(name="Caldo", kind="semi_prepared")
    pot = await make_lot(broth, code="OP-2026-091", quantity=1000)
    execution, items = await start_count(client, as_admin, [sauce, broth])
    rows = {row["item"]["name"]: row for row in items}

    first = await read(client, as_admin, execution, rows["Molho"], portioned, 1)
    second = await read(client, as_admin, execution, rows["Caldo"], pot, weight="1", weight_unit="kg")

    assert [r.json()["data"]["item"]["id"] for r in (first, second)] == [rows["Molho"]["id"], rows["Caldo"]["id"]]
    assert [label["label_code"] for label in await listed(client, as_admin, execution, rows["Caldo"])] == ["OP-2026-091-1"]


async def test_a_used_label(client, as_admin, as_cook, sauce, portioned, as_stockist):
    """Case 11 (decision 112): recorded, and it changes no difference."""
    assert (await use(client, as_stockist, portioned, 4)).status_code == 201
    execution, [item] = await start_count(client, as_admin, [sauce])

    response = await read(client, as_admin, execution, item, portioned, 4)
    for number in (1, 2, 3, 5, 6, 7, 8, 9, 10):
        await read(client, as_admin, execution, item, portioned, number)
    await save(client, as_admin, execution, item)
    await submit(client, as_admin, execution)

    assert (response.status_code, response.json()["data"]["label"]["already_used"]) == (201, True)
    [row] = await result(client, as_admin, execution)
    assert (row["expected"], row["difference"]) == ("4.500", "0.000")


async def test_undoing_a_reading(client, as_admin, db_session, sauce, portioned, make_lot):
    """Case 12."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read(client, as_admin, execution, item, portioned, 1)
    late = await make_lot(sauce, code="OP-2026-091", quantity=500, portions=(1, "500"))
    await read(client, as_admin, execution, item, late, 1)
    [first] = [label for label in await listed(client, as_admin, execution, item) if label["lot_code"] == "OP-2026-084"]
    [second] = [label for label in await listed(client, as_admin, execution, item) if label["lot_code"] == "OP-2026-091"]

    undone = [await client.delete(f"{labels_url(execution, item)}/{label['portion_id']}", headers=as_admin) for label in (first, second)]
    again = await client.delete(f"{labels_url(execution, item)}/{first['portion_id']}", headers=as_admin)
    unknown = await client.delete(f"{labels_url(execution, item)}/{uuid.uuid4()}", headers=as_admin)

    assert [r.status_code for r in undone] == [204, 204]
    assert [(r.status_code, error(r)["code"]) for r in (again, unknown)] == [(404, "LABEL_NOT_READ")] * 2
    assert await listed(client, as_admin, execution, item) == []
    round_ = await live(db_session, item)
    assert await db_session.scalar(select(func.count()).where(StockCountLabel.round_id == round_.id)) == 10  # the expected ones


async def test_sc28_pots_weighed(client, as_admin, sauce, portioned, make_lot):
    """Stock-Count 28, cases 01 and 02: only the pots read with a weight count, and undoing takes one out."""
    other = await make_lot(sauce, code="OP-2026-086", quantity=2000, cost="0.0128")
    whole = await make_lot(sauce, code="OP-2026-087", quantity=3000, cost="0.0128")
    execution, [item] = await start_count(client, as_admin, [sauce])
    for lot in (other, whole):
        assert (await read(client, as_admin, execution, item, lot, weight="1", weight_unit="kg")).status_code == 201
    assert (await read(client, as_admin, execution, item, portioned, 2)).status_code == 201

    row = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]
    [pot] = [label for label in await listed(client, as_admin, execution, item) if label["lot_code"] == "OP-2026-087"]
    undone = await client.delete(f"{labels_url(execution, item)}/{pot['portion_id']}", headers=as_admin)
    after = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]

    assert (row["labels_read"], row["pots_weighed"]) == (3, 2)
    assert undone.status_code == 204
    assert (after["labels_read"], after["pots_weighed"]) == (2, 1)


async def test_blind_and_open(client, as_admin, make_item, sauce, portioned):
    """Case 13 (decision 8)."""
    await make_item(name="Outro insumo")  # a count of the only item would be a closing, and one is open at a time
    blind, [blind_item] = await start_count(client, as_admin, [sauce])
    open_count, [open_item] = await start_count(client, as_admin, [sauce], modality="open")
    assert await listed(client, as_admin, blind, blind_item) == []
    for execution, item in ((blind, blind_item), (open_count, open_item)):
        await read(client, as_admin, execution, item, portioned, 3)

    seen = await listed(client, as_admin, blind, blind_item)
    everything = await listed(client, as_admin, open_count, open_item)

    assert [label["label_code"] for label in seen] == ["OP-2026-084-3"]
    assert set(seen[0]) == {
        "portion_id", "lot_id", "lot_code", "label", "label_code", "portioning", "read_at", "read_by_name", "weight", "already_used",
    }  # fmt: skip
    assert [label["label_code"] for label in everything][:3] == ["OP-2026-084-1", "OP-2026-084-2", "OP-2026-084-3"]
    assert [label["read_at"] is not None for label in everything].count(True) == 1 and len(everything) == 10
    blind_row = (await client.get(item_url(blind, blind_item), headers=as_admin)).json()["data"]
    assert "expected" not in blind_row


async def test_the_difference_of_labels_and_pots(client, as_admin, as_cook, sauce, portioned, whole, db_session):
    """Case 14 (decisions 110, 111 and 120): a reading of the pot before the weighing is not missing."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    for number in range(1, 10):
        await read(client, as_admin, execution, item, portioned, number)
    await legacy_pot_read(db_session, whole, "1")
    await read(client, as_admin, execution, item, whole, weight="3.5", weight_unit="kg")
    await legacy_pot_read(db_session, whole, "0.5")
    await save(client, as_admin, execution, item)
    await submit(client, as_admin, execution)

    [row] = await result(client, as_admin, execution)

    assert (row["expected"], row["physical"], row["difference"]) == ("10.000", "9.000", "-1.000")
    assert row["estimated_value"] == "-12.80"


async def test_a_pot_not_read(client, as_admin, sauce, whole):
    """Case 14: all of it is missing."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await save(client, as_admin, execution, item)
    await submit(client, as_admin, execution)

    [row] = await result(client, as_admin, execution)

    assert (row["expected"], row["difference"]) == ("5.000", "-5.000")


async def test_labels_made_after_the_marker(client, as_admin, sauce, portioned, make_lot):
    """Case 15 (decision 111)."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    for number in range(1, 11):
        await read(client, as_admin, execution, item, portioned, number)
    late = await make_lot(sauce, code="OP-2026-091", quantity=1000, portions=(2, "500"))
    await read(client, as_admin, execution, item, late, 1)
    await save(client, as_admin, execution, item)
    await submit(client, as_admin, execution)

    [row] = await result(client, as_admin, execution)

    assert (row["expected"], row["difference"], row["moved_during_count"]) == ("5.000", "0.000", True)


async def test_restarting_drops_the_labels(client, as_admin, db_session, sauce, portioned):
    """Case 04, semi-prepared."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    reading = await read(client, as_admin, execution, item, portioned, 1)
    first = (await live(db_session, item)).marked_at

    response = await save(client, as_admin, execution, item, restart=True, version=reading.json()["data"]["item"]["version"])

    assert (response.status_code, response.json()["data"]["labels_read"]) == (200, 0)
    round_ = await live(db_session, item)
    assert round_.marked_at > first
    assert await db_session.scalar(select(func.count()).where(StockCountLabel.round_id == round_.id, StockCountLabel.expected)) == 10


async def test_reading_writes_no_stock(client, as_admin, db_session, sauce, portioned, whole):
    lines = select(func.count()).select_from(StockMovement)
    before = await db_session.scalar(lines)
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read(client, as_admin, execution, item, portioned, 1)
    await read(client, as_admin, execution, item, whole, weight="1", weight_unit="kg")

    assert await db_session.scalar(lines) == before
    statuses = await db_session.scalars(select(StockLotPortion.status).where(StockLotPortion.lot_id == portioned.id))
    assert set(statuses) == {"stored"}


async def test_who_reads_and_when(make_item, client, as_admin, as_stockist, as_cook, db_session, sauce, portioned):
    """Case 17."""
    await make_item(name="Outro insumo")  # a count of the only item would be a closing (one open at a time)
    execution, [item] = await start_count(client, as_admin, [sauce])
    other = await read(client, as_stockist, execution, item, portioned)
    undo = await client.delete(f"{labels_url(execution, item)}/{uuid.uuid4()}", headers=as_stockist)
    cook = [
        await read(client, as_cook, execution, item, portioned),
        await client.get(labels_url(execution, item), headers=as_cook),
        await client.delete(f"{labels_url(execution, item)}/{uuid.uuid4()}", headers=as_cook),
    ]
    await save(client, as_admin, execution, item)
    await submit(client, as_admin, execution)
    late = await read(client, as_admin, execution, item, portioned)
    excluded_execution, [excluded_item] = await start_count(client, as_admin, [sauce])
    await client.post(
        f"{item_url(excluded_execution, excluded_item)}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin
    )
    excluded = await read(client, as_admin, excluded_execution, excluded_item, portioned)

    assert [(r.status_code, error(r)["code"]) for r in (other, undo)] == [(403, "NOT_RESPONSIBLE")] * 2
    assert [(r.status_code, error(r)["code"]) for r in cook] == [(404, "EXECUTION_NOT_FOUND")] * 3  # no card of his (Stock-Count 50)
    assert (late.status_code, error(late)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert (excluded.status_code, error(excluded)["code"]) == (409, "ITEM_EXCLUDED")


async def test_isolation(client, as_admin, as_admin_b, sauce, portioned, make_item, make_lot, company_b, admin_b):
    """Case 18."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    by_b = [
        await read(client, as_admin_b, execution, item, portioned),
        await client.get(labels_url(execution, item), headers=as_admin_b),
        await client.delete(f"{labels_url(execution, item)}/{uuid.uuid4()}", headers=as_admin_b),
    ]
    sauce_b = await make_item(name="Molho B", kind="semi_prepared", company=company_b, created_by=admin_b[0].id)
    execution_b, [item_b] = await start_count(client, as_admin_b, [sauce_b])
    label_of_a = await read(client, as_admin_b, execution_b, item_b, portioned)

    assert [r.status_code for r in by_b] == [404, 404, 404]
    assert (label_of_a.status_code, error(label_of_a)["code"]) == (404, "LOT_NOT_FOUND")


async def test_the_items_page_has_a_fixed_number_of_queries(client, as_admin, db_engine, make_item, make_lot):
    """labels_read comes in one query for the page."""
    from sqlalchemy import event

    items = []
    for index in range(4):
        item = await make_item(name=f"Molho {index}", kind="semi_prepared")
        await make_lot(item, code=f"OP-2026-10{index}", quantity=1000, portions=(2, "500"))
        items.append(item)
    one, _ = await start_count(client, as_admin, items[:1])
    many, _ = await start_count(client, as_admin, items)
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await client.get(f"{STOCK_COUNT_URL}/executions/{one['id']}/items", headers=as_admin)
        few = len(statements)
        statements.clear()
        await client.get(f"{STOCK_COUNT_URL}/executions/{many['id']}/items", headers=as_admin)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)
    assert len(statements) == few


async def test_typed_code_is_not_for_stockist(client, as_admin, as_stockist, sauce, portioned):
    """Decision 168 (option A): the stockist's typed code is refused before the responsibility check, and nothing is written."""
    execution, [item] = await start_count(client, as_admin, [sauce])

    refused = await read(client, as_stockist, execution, item, code="OP-2026-084-3")
    admin = await read(client, as_admin, execution, item, code="OP-2026-084-3")

    assert (refused.status_code, error(refused)["code"]) == (403, "FORBIDDEN_ROLE")
    assert admin.status_code == 201, admin.text
    assert [label["label_code"] for label in await listed(client, as_admin, execution, item)] == ["OP-2026-084-3"]
