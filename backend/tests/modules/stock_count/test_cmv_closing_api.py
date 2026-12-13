"""Closing by the item groups that count in the CMV (Stock-Count 34 §4 and §6.1 to §6.3; §10, cases 01 to 14).

"Group" here is the inventory item group (Inventory 50). Arroz is in "Secos" and Feijão in "Grãos"
(both marked), Óleo in "Óleos" (unmarked), each with 10 kg at R$ 20.00/kg.
"""

import uuid

import pytest
from sqlalchemy import select, update

from src.modules.inventory.database.model import InventoryGroup
from src.modules.stock_count.database.model import StockCountClosingItem
from tests.modules.stock_count.conftest import start_count
from tests.modules.stock_count.test_closings_api import (
    closed,
    closing_rows,
    get,
    late_validated,
    measure_all,
    start_closing,
)
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, count_lines, pendings, validate

pytestmark = pytest.mark.anyio


async def set_cmv(db_session, company, flag: bool, *groups) -> None:
    stmt = update(InventoryGroup).where(InventoryGroup.company_id == company.id)
    if groups:
        stmt = stmt.where(InventoryGroup.id.in_([group.id for group in groups]))
    await db_session.execute(stmt.values(counts_in_cmv=flag).execution_options(synchronize_session=False))
    await db_session.flush()


@pytest.fixture
async def world(make_item_group, make_item, make_category, with_cost, db_session, company_a):
    secos = await make_item_group(name="Secos")
    graos = await make_item_group(name="Grãos")
    oleos = await make_item_group(name="Óleos")
    category = await make_category(name="Mercearia seca")
    items = {}
    for name, group in (("Arroz", secos), ("Feijão", graos), ("Óleo", oleos)):
        items[name] = await make_item(name=name, group=group, category=category)
        await with_cost(items[name], 10000, "0.02")
    await set_cmv(db_session, company_a, False, oleos)
    return {"items": items, "secos": secos, "graos": graos, "oleos": oleos}


def ids_of(items: dict, *names: str) -> list:
    return [items[name] for name in names]


async def cancel(client, headers, execution: dict) -> None:
    response = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/cancel", json={"reason": "Contagem de teste"}, headers=headers
    )
    assert response.status_code == 200, response.text


async def kind_of(client, headers, items: list) -> str:
    """Start a count of the items, read its kind and cancel it (one closing is open at a time)."""
    execution, _ = await start_count(client, headers, items)
    await cancel(client, headers, execution)
    return execution["kind"]


async def preview_closing(client, headers, items: list) -> bool:
    body = {"scope": "items", "item_ids": [str(item.id) for item in items]}
    response = await client.post(f"{EXECUTIONS_URL}/preview", json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]["closing"]


async def closing_of(client, headers, items: list, *, short: dict | None = None, exclude=()) -> tuple[dict, list[dict]]:
    """A count of the items (a closing when it covers the CMV items) measured at 10 kg, submitted, not validated."""
    execution, rows = await start_count(client, headers, items)
    await measure_all(client, headers, execution, rows, exclude=exclude, short=short)
    await submit(client, headers, execution)
    return execution, rows


# --- kind --------------------------------------------------------------------------------------


async def test_a_complete_count_of_the_cmv_items_is_a_closing(client, as_admin, world):
    """Case 01: Óleo is active but outside the CMV."""
    preview = await client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "all"}, headers=as_admin)

    execution, _ = await start_closing(client, as_admin)

    assert preview.json()["data"]["closing"] is True
    assert execution["kind"] == "closing"


async def test_a_selection_that_covers_the_cmv_items_closes_too(client, as_admin, world):
    """Case 02 (Q1A kept)."""
    items = world["items"]

    assert await preview_closing(client, as_admin, ids_of(items, "Arroz", "Feijão")) is True
    assert await kind_of(client, as_admin, ids_of(items, "Arroz", "Feijão")) == "closing"


async def test_a_selection_short_of_a_cmv_item_is_regular(client, as_admin, world):
    """Case 03."""
    items = world["items"]

    assert await preview_closing(client, as_admin, ids_of(items, "Arroz")) is False
    assert await kind_of(client, as_admin, ids_of(items, "Arroz")) == "regular"


async def test_a_selection_with_the_item_outside_the_cmv_closes(client, as_admin, world):
    """Case 04."""
    assert await kind_of(client, as_admin, ids_of(world["items"], "Arroz", "Feijão", "Óleo")) == "closing"


async def test_without_a_cmv_group_nothing_is_a_closing(client, as_admin, world, db_session, company_a):
    """Case 05 (D5)."""
    await set_cmv(db_session, company_a, False)
    everything = ids_of(world["items"], "Arroz", "Feijão", "Óleo")

    assert await preview_closing(client, as_admin, everything) is False
    assert await kind_of(client, as_admin, everything) == "regular"


# --- what the closing records and the completeness --------------------------------------------


async def test_a_cmv_item_left_unmeasured_leaves_a_row_without_measurement(
    client, as_admin, world, make_item, add_balance, category_a, db_session
):
    """Case 06 (145, 150): an inactive item with a balance, in a marked group."""
    stopped = await make_item(name="Fubá", group=world["secos"], category=category_a, is_active=False)
    await add_balance(stopped, 1000)

    closing, _ = await closed(client, as_admin, exclude=("Fubá",))

    rows = await closing_rows(db_session, closing)
    assert rows[str(stopped.id)] is None
    assert closing["completeness"] == "partial"
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 1


async def test_the_closing_records_only_the_cmv_items(client, as_admin, world, db_session):
    """Case 07."""
    items = world["items"]
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão", "Óleo"))

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["completeness"] == "complete"
    assert set(await closing_rows(db_session, execution)) == {str(items["Arroz"].id), str(items["Feijão"].id)}


async def test_an_excluded_cmv_item_makes_the_closing_partial_and_the_late_count_completes_it(
    client, as_admin, world, db_session
):
    """Cases 08 and 09."""
    items = world["items"]
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão"), exclude=("Feijão",))

    pending = await pendings(client, as_admin, execution)
    closing = (await validate(client, as_admin, execution)).json()["data"]
    missing_after = (await get(client, as_admin, closing))["closing_missing_items"]
    rows = await closing_rows(db_session, closing)
    late = await late_validated(client, as_admin, closing, "10", name="Feijão")

    assert (pending["completeness"], pending["missing_items"]) == ("partial", 1)
    assert [row["name"] for row in pending["missing_at_closing"]] == ["Feijão"]
    assert missing_after == 1
    assert rows[str(items["Feijão"].id)] is None
    assert (await closing_rows(db_session, closing))[str(items["Feijão"].id)] == uuid.UUID(late["id"])
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 0


async def test_a_group_unmarked_during_the_count_drops_its_excluded_item_from_the_closing(
    client, as_admin, world, db_session, company_a
):
    """Case 10 (D2)."""
    items = world["items"]
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão"), exclude=("Feijão",))
    await set_cmv(db_session, company_a, False, world["graos"])

    pending = await pendings(client, as_admin, execution)
    closing = (await validate(client, as_admin, execution)).json()["data"]

    assert pending["missing_at_closing"] == []
    assert closing["completeness"] == "complete"
    assert set(await closing_rows(db_session, closing)) == {str(items["Arroz"].id)}


async def test_a_counted_item_whose_group_is_unmarked_before_validating_is_still_written_off(
    client, as_admin, world, db_session, company_a
):
    """Case 10b (D2, 183)."""
    items = world["items"]
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão"), short={"Feijão": "9"})
    await set_cmv(db_session, company_a, False, world["graos"])

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["completeness"] == "complete"
    [line] = await count_lines(db_session, items["Feijão"])
    assert line.movement_type == "count_consumption"
    assert set(await closing_rows(db_session, execution)) == {str(items["Arroz"].id)}


# --- what stays outside the CMV ---------------------------------------------------------------


async def test_an_item_outside_the_cmv_is_written_off_when_counted_in_a_closing(client, as_admin, world, db_session):
    """Case 11 (183)."""
    items = world["items"]
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão", "Óleo"), short={"Óleo": "8"})

    assert (await validate(client, as_admin, execution)).status_code == 200

    [line] = await count_lines(db_session, items["Óleo"])
    assert (line.movement_type, line.quantity) == ("count_consumption", -2000)
    assert str(items["Óleo"].id) not in await closing_rows(db_session, execution)


async def test_the_count_report_lists_every_counted_item_but_the_cycle_card_follows_the_cmv(
    client, as_admin, world, db_session
):
    """Case 12 (D6): two closings, the second with a difference in Óleo and Feijão."""
    from tests.modules.stock_count.test_report_api import report_of, row_of

    items = world["items"]
    everything = ids_of(items, "Arroz", "Feijão", "Óleo")
    first, _ = await closing_of(client, as_admin, everything)
    assert (await validate(client, as_admin, first)).status_code == 200
    second, _ = await closing_of(client, as_admin, everything, short={"Óleo": "8", "Feijão": "9"})
    closing = (await validate(client, as_admin, second)).json()["data"]

    report = await report_of(client, as_admin, closing)

    assert row_of(report, "Óleo")["item"]["name"] == "Óleo"
    assert {row["item"]["name"] for row in report["items"]} == {"Arroz", "Feijão", "Óleo"}
    assert report["cycle_status"] == "closed"
    detail = await client.get(f"/api/v1/stock-count/cmv/cycles/{closing['id']}", headers=as_admin)
    assert detail.status_code == 200, detail.text
    assert {row["name"] for row in detail.json()["data"]["items"]} == {"Arroz", "Feijão"}  # no Óleo


async def test_an_excluded_item_outside_the_cmv_does_not_hold_the_closing_partial(client, as_admin, world, db_session):
    """Case 13."""
    items = world["items"]
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão", "Óleo"), exclude=("Óleo",))

    pending = await pendings(client, as_admin, execution)
    closing = (await validate(client, as_admin, execution)).json()["data"]

    assert pending["missing_at_closing"] == []
    assert closing["completeness"] == "complete"
    assert set(await closing_rows(db_session, closing)) == {str(items["Arroz"].id), str(items["Feijão"].id)}


async def test_another_company_does_not_change_the_closing(
    client, as_admin, world, make_item_group, make_item, make_category, company_b, db_session
):
    """Case 14 (tenant isolation)."""
    group_b = await make_item_group(company_b, name="Secos B")
    category_b = await make_category(company_b, name="Seca B")
    await make_item(company_b, group=group_b, category=category_b, name="Arroz B")
    items = world["items"]

    assert await preview_closing(client, as_admin, ids_of(items, "Arroz")) is False
    execution, _ = await closing_of(client, as_admin, ids_of(items, "Arroz", "Feijão"))
    closing = (await validate(client, as_admin, execution)).json()["data"]

    assert closing["kind"] == "closing"
    assert closing["completeness"] == "complete"
    rows = await db_session.scalars(select(StockCountClosingItem.item_id).where(StockCountClosingItem.closing_execution_id == uuid.UUID(closing["id"])))
    assert set(rows) == {items["Arroz"].id, items["Feijão"].id}
