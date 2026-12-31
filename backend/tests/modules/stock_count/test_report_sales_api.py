"""The sales of the count report, item by item, by the same date as the CMV (Stock-Count 60 §10, cases 28 to
35; sales decisions 206, 211 and 225)."""

from decimal import Decimal

import pytest
from sqlalchemy import update

from src.modules.stock_count import public
from src.modules.stock_count.database.model import StockCountExecution
from src.modules.stock_count.services import cmv, report
from src.modules.stock_count.services.executions import reading
from tests.item_replacement import replace
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import SALES_URL, make_posting  # noqa: F401
from tests.modules.stock_count.conftest import error
from tests.modules.stock_count.cycle_world import (
    at,
    close_at,
    confirm_sales_day,
    day,
    late_at_book,
    move_cut,
    partial_at,
    put,
    sales_on,
)
from tests.modules.stock_count.test_item_replacement_cmv import _close, _new
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL

pytestmark = pytest.mark.anyio

COST = "0.04"


@pytest.fixture(autouse=True)
def reading_on(monkeypatch):
    for module in (cmv, report, reading):
        monkeypatch.setattr(module, "SALES_COMPARISON_ENABLED", True)


@pytest.fixture
async def beef(make_item, add_movement):
    """10 kg at R$ 40.00/kg."""
    item = await make_item(name="Carne")
    await put(add_movement, item, "initial_balance", "4000.00", 0, cost=COST)
    return item


@pytest.fixture
async def salt(make_item):
    return await make_item(name="Sal")


@pytest.fixture
def items(beef, salt):
    return {"Carne": beef, "Sal": salt}


@pytest.fixture
def sell(db_session, make_posting):
    async def factory(first: int, last: int, revenue: str | None = "1000.00", **kwargs):
        return await sales_on(db_session, make_posting, first, last, revenue, **kwargs)

    return factory


async def closing(client, headers, db_session, items, n: int, *, cut: int = 22, confirm: bool = True) -> dict:
    """A closing on day n, measured one hour before `cut`, with the suggested day confirmed."""
    execution = await close_at(client, headers, db_session, items, None)
    await move_cut(db_session, execution, n, cut)
    if confirm:
        await confirm_sales_day(client, headers, execution)
    return execution


async def report_of(client, headers, execution: dict) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/report", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def row_of(client, headers, execution: dict, name: str = "Carne") -> dict:
    [row] = [row for row in (await report_of(client, headers, execution))["items"] if row["item"]["name"] == name]
    return row


def sold(row: dict) -> tuple:
    return row["expected"], row["sales_gaps"]


async def test_the_report_and_the_cycle_read_the_same_window(client, as_admin, db_session, items, beef, sell):
    """Case 28: a closing measured at 8 h, with sales up to the day before."""
    await closing(client, as_admin, db_session, items, 1, cut=9)
    final = await closing(client, as_admin, db_session, items, 8, cut=9)
    await sell(1, 7, lines={beef: ("2000", "80.00")})

    data = await report_of(client, as_admin, final)

    assert sold(await row_of(client, as_admin, final)) == ("2.000", [])
    cycle = data["cycle"]["sales"]
    assert (cycle["start"], cycle["end"], cycle["reasons"]) == (day(1).isoformat(), day(7).isoformat(), [])


@pytest.mark.parametrize("hours, window", [((9, 22), (2, 5)), ((22, 9), (3, 4))], ids=["8 h then 21 h", "21 h then 8 h"])
async def test_between_partial_counts_each_end_follows_its_hour(
    client, as_admin, db_session, items, beef, sell, hours, window
):
    """Case 29: counted before opening, the last day of sales is the one before."""
    await partial_at(client, as_admin, db_session, beef, 2, hours[0])
    second = await partial_at(client, as_admin, db_session, beef, 5, hours[1])
    for n in range(window[0], window[1] + 1):
        await sell(n, n, lines={beef: ("1000", "40.00")})

    row = await row_of(client, as_admin, second)

    assert sold(row) == (f"{window[1] - window[0] + 1}.000", [])


@pytest.mark.parametrize("confirmed", [True, False], ids=["confirmed", "unconfirmed"])
async def test_a_partial_after_a_closing(client, as_admin, db_session, items, beef, sell, confirmed):
    """Case 30: from the day the admin confirmed; without it, no window."""
    first = await closing(client, as_admin, db_session, items, 1, cut=9, confirm=False)
    if confirmed:
        await confirm_sales_day(client, as_admin, first, 1)  # corrected: he sold after the count
    partial = await partial_at(client, as_admin, db_session, beef, 3, 22)
    await sell(2, 3, lines={beef: ("1500", "60.00")})

    row = await row_of(client, as_admin, partial)

    assert sold(row) == (("1.500", []) if confirmed else (None, ["sales_day_unconfirmed"]))


async def test_a_late_count_reads_by_its_own_hour(client, as_admin, db_session, make_item, add_movement, sell):
    """Case 31: the line of the item goes up to the late measurement; the cycle, up to the closing."""
    rice = await make_item(name="Arroz")
    other = await make_item(name="Feijão")
    await put(add_movement, rice, "initial_balance", "400.00", 0, cost=COST)
    items = {"Arroz": rice, "Feijão": other}
    await closing(client, as_admin, db_session, items, 1)
    final = await close_at(client, as_admin, db_session, items, None, exclude=("Arroz",))
    await move_cut(db_session, final, 8)
    await confirm_sales_day(client, as_admin, final, 8)
    late = await late_at_book(client, as_admin, db_session, items, final, "Arroz")
    await move_cut(db_session, late, 10)
    await db_session.execute(
        update(StockCountExecution).where(StockCountExecution.id == late["id"]).values(cut_at=at(8), started_at=at(10, 8))
    )
    await sell(2, 8, lines={rice: ("1000", "40.00")})
    await sell(9, 10, lines={rice: ("300", "12.00")})

    row = await row_of(client, as_admin, late, "Arroz")
    cycle = (await report_of(client, as_admin, late))["cycle"]["sales"]

    assert sold(row) == ("1.300", [])
    assert cycle["end"] == day(8).isoformat()


async def test_the_expected_follows_the_change_of_unit(client, as_admin, count_ctx, db_session, items, beef, sell):
    """Case 32 (decision 225): 20 kg sold of the old item, counted as the new one in un (5 un per kg)."""
    await closing(client, as_admin, db_session, items, 1)
    await sell(2, 4, lines={beef: ("20000", "800.00")})
    replaced = await replace(db_session, count_ctx, beef, "un", 1000, 5, handlers=[public.stock_count_replacement])
    new = await _new(db_session, replaced)
    final = await _close(client, as_admin, db_session, 8)
    await confirm_sales_day(client, as_admin, final)
    await sell(5, 8, lines={new: ("10", "8.00")})

    row = await row_of(client, as_admin, final)

    assert sold(row) == ("110.000", [])  # 20 kg = 100 un, plus 10 un


async def test_a_posting_without_value_still_expects(client, as_admin, db_session, items, beef, sell):
    """Case 33."""
    await closing(client, as_admin, db_session, items, 1)
    final = await closing(client, as_admin, db_session, items, 8)
    await sell(2, 8, None, lines={beef: ("1000", "40.00")})

    assert sold(await row_of(client, as_admin, final)) == ("1.000", [])


async def test_a_repeated_period_is_not_compared(client, as_admin, db_session, items, beef, sell, make_recipe):
    """Case 34: and the item used directly in a dish is not judged."""
    await make_recipe("Bife", lines=[(beef, 200)])
    await closing(client, as_admin, db_session, items, 1)
    final = await closing(client, as_admin, db_session, items, 8)
    await sell(2, 8, lines={beef: ("1000", "40.00")})
    await sell(2, 8, lines={beef: ("1000", "40.00")})

    row = await row_of(client, as_admin, final)

    assert sold(row) == (None, ["unconfirmed_overlap"])
    assert (row["judged"], row["unexplained"]) == (False, None)


async def test_only_the_admin_of_the_company_reads(client, as_admin, as_stockist, as_admin_b, db_session, items):
    """Case 35."""
    final = await closing(client, as_admin, db_session, items, 1)

    stockist = await client.get(f"{EXECUTIONS_URL}/{final['id']}/report", headers=as_stockist)
    other = await client.get(f"{EXECUTIONS_URL}/{final['id']}/report", headers=as_admin_b)

    assert (stockist.status_code, error(stockist)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (other.status_code, error(other)["code"]) == (404, "EXECUTION_NOT_FOUND")
