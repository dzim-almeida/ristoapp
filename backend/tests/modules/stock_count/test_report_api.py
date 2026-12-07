"""The report of a validated count and its week CMV (Stock-Count 18 §10, cases 04 to 17)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import update

from src.modules.inventory.database.model import StockDeclaredLoss
from src.modules.sales.database.model import SalePostingLine
from src.modules.stock_count.constants import DEFAULT_TIMEZONE
from src.modules.stock_count.database.model import StockCountExecution
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.inventory.label_helpers import expire, legacy_return, used
from tests.modules.production.conftest import ORDERS_URL, kitchen, open_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, unit
from tests.modules.stock_count.test_count_markers_api import live, submit
from tests.modules.stock_count.test_reversal_api import counted, reverse
from tests.modules.stock_count.test_write_off_api import EXECUTIONS_URL, measured, read_all, validate

pytestmark = pytest.mark.anyio


async def report(client, headers, execution):
    return await client.get(f"{EXECUTIONS_URL}/{execution['id']}/report", headers=headers)


async def report_of(client, headers, execution) -> dict:
    response = await report(client, headers, execution)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def row_of(data: dict, name: str) -> dict:
    [row] = [row for row in data["items"] if row["item"]["name"] == name]
    return row


@pytest.fixture
async def tomato(make_item, with_cost):
    """10 kg at R$ 20.00/kg."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.02")
    return item


async def test_c1_the_real_consumption(client, as_admin, db_session, tomato, add_movement):
    """Case 04: 10 kg, 5 kg bought between two counts, 6 kg counted: 9 kg left."""
    first, first_row = await counted(client, as_admin, tomato, "10")
    second, [row] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, second, row, unit("6", "kg"))
    before, after = (await live(db_session, first_row)).marked_at, (await live(db_session, row)).marked_at
    await add_movement(
        tomato, movement_type="purchase", quantity="5000", total_value=Decimal("100.00"), unit_cost=Decimal("0.02"),
        average_cost_after=Decimal("0.02"), effective_at=before + (after - before) / 2,
    )  # fmt: skip
    await submit(client, as_admin, second)
    assert (await validate(client, as_admin, second)).status_code == 200

    item = row_of(await report_of(client, as_admin, second), "Tomate")

    assert (item["real"], item["real_value"], item["window_start"] is not None) == ("9.000", "180.00", True)
    assert (item["estimated"], item["losses"], item["kind"], item["cost_missing"]) == ("0.000", "0.000", "raw", False)


async def test_the_first_count(client, as_admin, tomato):
    """Case 05: since ever, without sales to compare."""
    execution, _ = await counted(client, as_admin, tomato, "7")

    data = await report_of(client, as_admin, execution)

    item = row_of(data, "Tomate")
    assert (item["window_start"], item["sales_gaps"], item["real"], item["use"]) == (None, ["no_previous_count"], "3.000", None)
    assert (item["judged"], item["unexplained"], item["unexplained_percent"], item["band"]) == (True, "3.000", "100.00", "red")
    assert data["week"] is None


async def complete_order(client, headers, kitchen, quantity: str = "15") -> None:  # noqa: F811
    order = await open_order_of(client, headers, kitchen["molho"], quantity)
    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": quantity}, headers=headers)
    assert response.status_code == 200, response.text


async def open_order_of(client, headers, recipe, quantity: str) -> dict:
    response = await client.post(
        ORDERS_URL, json={"lines": [{"recipe_id": str(recipe.id), "quantity": quantity}]}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["data"][0]


async def test_explained_by_the_orders(client, as_admin, kitchen):  # noqa: F811
    """Case 06: onion only in a sub-recipe; 15 L of sauce estimate 3 kg; 3.1 kg left."""
    onion = kitchen["cebola"]
    await counted(client, as_admin, onion, "8")
    await complete_order(client, as_admin, kitchen)
    second, _ = await counted(client, as_admin, onion, "4.9")

    item = row_of(await report_of(client, as_admin, second), "Cebola Branca")

    assert (item["use"], item["judged"], item["real"], item["estimated"]) == ("sub_recipe_only", True, "3.100", "3.000")
    assert (item["unexplained"], item["unexplained_percent"], item["band"]) == ("0.100", "3.23", "green")
    assert (item["real_value"], item["estimated_value"], item["unexplained_value"]) == ("15.50", "15.00", "0.50")


async def test_direct_use_without_sales(client, as_admin, kitchen):  # noqa: F811
    """Case 07: the lasagna uses tomato itself."""
    tomato = kitchen["tomate"]
    await counted(client, as_admin, tomato, "50")
    second, _ = await counted(client, as_admin, tomato, "40")

    item = row_of(await report_of(client, as_admin, second), "Tomate Italiano")

    assert (item["use"], item["judged"], item["unexplained"], item["band"], item["expected"]) == ("direct", False, None, None, None)
    assert item["sales_gaps"] == ["empty_window"]


async def test_direct_use_with_sales(client, as_admin, db_session, kitchen, make_posting):  # noqa: F811
    """Case 08: every day of the window has sales; 10 kg left against 8 kg expected."""
    tomato = kitchen["tomate"]
    _, first_row = await counted(client, as_admin, tomato, "50")
    first_round = await live(db_session, first_row)
    first_round.marked_at -= timedelta(days=2)  # the previous count two days ago
    await db_session.flush()
    # The report's window is in the company's zone: from the day after the previous count to today (D62)
    zone = ZoneInfo(DEFAULT_TIMEZONE)
    start = first_round.marked_at.astimezone(zone).date() + timedelta(days=1)
    today = datetime.now(UTC).astimezone(zone).date()
    posting = await make_posting(period_start=start, period_end=today)
    db_session.add(
        SalePostingLine(
            company_id=posting.company_id, posting_id=posting.id, item_id=tomato.id, item_name=tomato.name,
            requested=Decimal(8000), total_value=Decimal("64.00"),
        )  # fmt: skip
    )
    await db_session.flush()
    second, _ = await counted(client, as_admin, tomato, "40")

    item = row_of(await report_of(client, as_admin, second), "Tomate Italiano")

    assert (item["judged"], item["sales_gaps"], item["expected"], item["expected_value"]) == (True, [], "8.000", "64.00")
    assert (item["unexplained"], item["unexplained_percent"], item["band"]) == ("2.000", "20.00", "red")


async def test_declared_losses(client, as_admin, as_cook, kitchen, db_session, cook_a):  # noqa: F811
    """Case 09: a loss declared in the window explains part of it."""
    onion = kitchen["cebola"]
    await counted(client, as_admin, onion, "8")
    await complete_order(client, as_admin, kitchen)
    # An explanation row, as the ones before Inventory 39 (the app now writes the ledger instead)
    db_session.add(
        StockDeclaredLoss(
            company_id=onion.company_id, created_by=cook_a[0].id, item_id=onion.id, quantity=Decimal(100),
            input_quantity=Decimal("0.1"), input_unit="kg", cause="dropped", occurred_at=datetime.now(UTC),
            actor_name="Cozinheiro A",
        )  # fmt: skip
    )
    await db_session.flush()
    second, _ = await counted(client, as_admin, onion, "4.9")

    item = row_of(await report_of(client, as_admin, second), "Cebola Branca")

    assert (item["losses"], item["losses_value"], item["unexplained"], item["unexplained_percent"]) == ("0.100", "0.50", "0.000", "0.00")


async def test_a_semi_prepared_item(client, as_admin, as_cook, db_session, make_item, make_lot, as_stockist):
    """Case 10: read less returned, written off without a reading, discarded."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    portioned = await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")
    whole = await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")
    await used(client, as_stockist, portioned, 1)
    use = await used(client, as_stockist, portioned, 2)
    await legacy_return(db_session, use)
    await expire(db_session, whole)
    assert (await client.post(f"/api/v1/inventory/lots/{whole.id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin)).status_code == 200
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(2, 10))
    await submit(client, as_admin, execution)
    assert (await validate(client, as_admin, execution)).status_code == 200

    row = row_of(await report_of(client, as_admin, execution), "Molho")

    assert row["semi"] == {"read": "0.500", "without_reading": "0.500", "discarded": "5.000", "surplus": "0.000"}
    assert (row["kind"], row["real"]) == ("semi_prepared", "6.000")


async def test_the_week(client, as_admin, tomato):
    """Case 11: from one cut to the other, both complete."""
    first, _ = await counted(client, as_admin, tomato, "10")
    second, _ = await counted(client, as_admin, tomato, "7")

    week = (await report_of(client, as_admin, second))["week"]

    assert (week["previous"]["code"], week["closed"]) == (first["code"], True)
    assert {key: week[key] for key in ("raw_counted", "semi_produced", "semi_out", "discards", "surpluses", "others", "total")} == {
        "raw_counted": "60.00", "semi_produced": "0.00", "semi_out": "0.00", "discards": "0.00", "surpluses": "0.00",
        "others": "0.00", "total": "60.00",
    }  # fmt: skip


async def test_a_partial_end(client, as_admin, tomato, make_item, with_cost):
    """Case 12."""
    await counted(client, as_admin, tomato, "10")
    onion = await make_item(name="Cebola")
    await with_cost(onion, 1000, "0.005")
    second, _ = await counted(client, as_admin, tomato, "7")

    data = await report_of(client, as_admin, second)

    assert (data["completeness"], data["missing_items"], data["week"]["closed"]) == ("partial", 1, False)


async def test_past_a_reversed_count(client, as_admin, admin_password, db_session, tomato):  # noqa: F811
    """Case 13: the week and the window start at the count before the reversed one."""
    first, first_row = await counted(client, as_admin, tomato, "10")
    second, _ = await counted(client, as_admin, tomato, "9")
    assert (await reverse(client, admin_password["headers"], second)).status_code == 200
    third, _ = await counted(client, as_admin, tomato, "8")

    data = await report_of(client, as_admin, third)

    item = row_of(data, "Tomate")
    assert data["week"]["previous"]["code"] == first["code"]
    assert item["window_start"][:19] == (await live(db_session, first_row)).marked_at.isoformat()[:19]
    assert item["real"] == "2.000"  # the reversed 1 kg came back


async def test_returned_and_not_found(client, as_admin, as_cook, make_item, make_lot, as_stockist, db_session):
    """Case 14 (count decision 128)."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    portioned = await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")
    use = await used(client, as_stockist, portioned, 10)
    await legacy_return(db_session, use)
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)
    await validate(client, as_admin, execution)

    data = await report_of(client, as_admin, execution)

    assert data["returns_not_found"] == [
        {"returned_by_name": "Cozinheiro A", "item": {"id": item["id"], "name": "Molho"}, "labels": 1, "quantity": "0.500"}
    ]


async def test_refusals(make_item, client, as_admin, admin_password, as_stockist, as_admin_b, tomato):  # noqa: F811
    """Cases 15 and 16."""
    await make_item(name="Outro insumo")  # a count of the only item would be a closing (one open at a time)
    open_, _ = await start_count(client, as_admin, [tomato])
    execution, _ = await counted(client, as_admin, tomato, "7")
    readers = [await report(client, headers, execution) for headers in (as_stockist, as_admin_b)]
    await reverse(client, admin_password["headers"], execution)

    reversed_, not_completed = await report(client, as_admin, execution), await report(client, as_admin, open_)

    assert [answer.status_code for answer in readers] == [403, 404]
    assert (reversed_.status_code, error(reversed_)["code"]) == (409, "COUNT_REVERSED")
    assert (not_completed.status_code, error(not_completed)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_the_overview(client, as_admin, admin_password, db_session, tomato, make_item):  # noqa: F811
    """Case 17 (R19)."""
    url = f"{STOCK_COUNT_URL}/overview"
    assert (await client.get(url, headers=as_admin)).json()["data"]["last_complete_count_at"] is None
    first, _ = await counted(client, as_admin, tomato, "10")
    second, _ = await counted(client, as_admin, tomato, "9")
    await reverse(client, admin_password["headers"], second)
    await make_item(name="Cebola")
    await counted(client, as_admin, tomato, "9")  # partial now

    overview = (await client.get(url, headers=as_admin)).json()["data"]

    detail = (await client.get(f"{EXECUTIONS_URL}/{first['id']}", headers=as_admin)).json()["data"]
    assert overview["last_complete_count_at"] == detail["cut_at"]


# Stock-Count 28: the revenue of the week and the CMV share (cases 03 to 06)


async def _week_with_sales(client, as_admin, db_session, tomato, make_posting, *, days_back: int = 3):
    """Two complete counts of the tomato, the first one `days_back` days ago: (second, sales window)."""
    first, _ = await counted(client, as_admin, tomato, "10")
    await db_session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id == uuid.UUID(first["id"]))
        .values(cut_at=datetime.now(UTC) - timedelta(days=days_back))
    )
    second, _ = await counted(client, as_admin, tomato, "7")
    execution = await db_session.get(StockCountExecution, uuid.UUID(second["id"]))
    zone = ZoneInfo(execution.timezone)
    start = (datetime.now(UTC) - timedelta(days=days_back)).astimezone(zone).date() + timedelta(days=1)
    return second, start, execution.cut.astimezone(zone).date()


def _revenue(value: str) -> dict:
    return {"total_revenue": Decimal(value), "covered_revenue": Decimal(value)}


async def test_sc28_the_revenue_of_a_closed_week(client, as_admin, db_session, tomato, make_posting):
    """Case 03."""
    second, start, end = await _week_with_sales(client, as_admin, db_session, tomato, make_posting)
    await make_posting(period_start=start, period_end=end, **_revenue("200.00"))

    week = (await report_of(client, as_admin, second))["week"]

    assert (week["total"], week["revenue"], week["cmv_percent"]) == ("60.00", "200.00", "30.00")


async def test_sc28_a_day_without_sales(client, as_admin, db_session, tomato, make_posting):
    """Case 04."""
    second, start, end = await _week_with_sales(client, as_admin, db_session, tomato, make_posting)
    await make_posting(period_start=start, period_end=start, **_revenue("200.00"))

    week = (await report_of(client, as_admin, second))["week"]

    assert (week["revenue"], week["cmv_percent"]) == (None, None)


async def test_sc28_an_open_week_shows_the_revenue_only(client, as_admin, db_session, tomato, make_posting, make_item, with_cost):
    """Case 05: one end is partial."""
    onion = await make_item(name="Cebola")
    await with_cost(onion, 1000, "0.005")
    second, start, end = await _week_with_sales(client, as_admin, db_session, tomato, make_posting)
    await make_posting(period_start=start, period_end=end, **_revenue("200.00"))

    week = (await report_of(client, as_admin, second))["week"]

    assert (week["closed"], week["revenue"], week["cmv_percent"]) == (False, "200.00", None)


async def test_sc28_sales_of_another_company(client, as_admin, db_session, tomato, make_posting, company_b):
    """Case 06."""
    second, start, end = await _week_with_sales(client, as_admin, db_session, tomato, make_posting)
    await make_posting(period_start=start, period_end=end, **_revenue("200.00"))
    await make_posting(company=company_b, period_start=start, period_end=end, **_revenue("9999.00"))

    week = (await report_of(client, as_admin, second))["week"]

    assert (week["revenue"], week["cmv_percent"]) == ("200.00", "30.00")


async def test_sc28_both_cuts_on_the_same_day(client, as_admin, tomato):
    """Without a whole day in the window there is nothing to compare."""
    await counted(client, as_admin, tomato, "10")
    second, _ = await counted(client, as_admin, tomato, "7")

    week = (await report_of(client, as_admin, second))["week"]

    assert (week["revenue"], week["cmv_percent"]) == (None, None)
