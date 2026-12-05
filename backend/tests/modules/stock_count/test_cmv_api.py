"""The CMV of a period of days (Stock-Count 23 §10, cases 04 to 15)."""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import update

from src.modules.sales.database.model import SalePostingLine
from src.modules.stock_count.database.model import StockCountExecution
from src.modules.stock_count.services.cmv import operational_day
from tests.modules.production.conftest import ORDERS_URL, kitchen, open_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error
from tests.modules.stock_count.test_reversal_api import counted

pytestmark = pytest.mark.anyio

URL = f"{STOCK_COUNT_URL}/cmv"
ZONE = ZoneInfo("America/Sao_Paulo")
TODAY = operational_day(datetime.now(UTC))
D0 = TODAY - timedelta(days=10)


def day(n: int) -> date:
    return D0 + timedelta(days=n)


def at(n: int, hour: int = 22) -> datetime:
    return datetime.combine(day(n), time(hour), tzinfo=ZONE)


async def cmv(client, headers, first: date, last: date):
    return await client.get(URL, params={"start": first.isoformat(), "end": last.isoformat()}, headers=headers)


async def cmv_of(client, headers, first: date, last: date) -> dict:
    response = await cmv(client, headers, first, last)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def values(data: dict) -> dict[date, str | None]:
    return {date.fromisoformat(row["day"]): row["value"] for row in data["days"]}


@pytest.fixture
async def salt(make_item, with_cost):
    """10 kg; every ledger line below moves 10 g and carries its own value."""
    item = await make_item(name="Sal")
    await with_cost(item, 10000, "0.02")
    return item


@pytest.fixture
def cuts(client, as_admin, db_session, salt):
    """Complete counts of the salt with their cuts moved to the given moments."""

    async def factory(*moments: datetime) -> list[uuid.UUID]:
        ids = [uuid.UUID((await counted(client, as_admin, salt, "10"))[0]["id"]) for _ in moments]
        for execution_id, moment in zip(ids, moments, strict=True):
            await db_session.execute(
                update(StockCountExecution)
                .where(StockCountExecution.id == execution_id)
                .values(cut_at=moment, closing_day=None, completeness="complete", missing_items=0)
            )
        return ids

    return factory


@pytest.fixture
def line(add_movement, salt):
    async def factory(kind: str, value: str, when: datetime, item=None):
        fields = {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-9999"}
        extra = fields if kind.startswith("count_") else {"reason": "Teste"}
        quantity = "10" if kind == "count_surplus" else "-10"
        return await add_movement(item or salt, movement_type=kind, quantity=quantity, total_value=Decimal(value), effective_at=when, **extra)

    return factory


@pytest.fixture
async def week(cuts, line):
    """C27: a window of seven days, R$ 32.00 known on day 3 and R$ 108.00 counted."""
    ids = await cuts(at(0), at(7))
    await line("waste", "-32.00", at(3, 12))
    await line("count_consumption", "-108.00", at(7))
    return ids


async def test_without_a_complete_count(client, as_admin, cuts):
    """Case 04 and D3."""
    before = await cmv_of(client, as_admin, day(5), day(7))
    await cuts(at(6))
    single = await cmv_of(client, as_admin, day(5), day(7))

    for data in (before, single):
        assert (data["seal"], data["total"], data["days_without_cmv"], data["cmv_percent"]) == (None, None, 3, None)
        assert {row["status"] for row in data["days"]} == {"none"}


async def test_c27_even_parts(client, as_admin, week):
    """Case 05."""
    data = await cmv_of(client, as_admin, day(1), day(7))

    assert (data["seal"], data["total"], data["inexact_days"], data["inexact_value"]) == ("exact", "140.00", 0, "0.00")
    assert values(data) == {day(n): "15.43" for n in (1, 2, 4, 5, 6)} | {day(3): "47.43", day(7): "15.42"}
    [window] = data["windows"]
    assert (window["total"], window["known"], window["spread"], window["first_day"]) == ("140.00", "32.00", "even", day(1).isoformat())


async def add_day_posting(db_session, make_posting, salt, on: date, value: str, revenue: str = "100.00"):  # noqa: F811
    posting = await make_posting(period_start=on, period_end=on, total_revenue=Decimal(revenue), covered_revenue=Decimal(revenue))
    db_session.add(
        SalePostingLine(
            company_id=posting.company_id, posting_id=posting.id, item_id=salt.id, item_name=salt.name,
            requested=Decimal(10), total_value=Decimal(value),
        )  # fmt: skip
    )
    await db_session.flush()


async def test_by_the_sales(client, as_admin, db_session, week, salt, make_posting):  # noqa: F811
    """Case 06: the seventh day sold twice as much."""
    for n in range(1, 8):
        await add_day_posting(db_session, make_posting, salt, day(n), "20.00" if n == 7 else "10.00")

    data = await cmv_of(client, as_admin, day(1), day(7))

    assert values(data) == {day(n): "13.50" for n in (1, 2, 4, 5, 6)} | {day(3): "45.50", day(7): "27.00"}
    assert (data["total"], data["windows"][0]["spread"]) == ("140.00", "sales")


async def test_a_day_without_sales(client, as_admin, db_session, week, salt, make_posting):  # noqa: F811
    """Case 07."""
    for n in range(1, 7):
        await add_day_posting(db_session, make_posting, salt, day(n), "10.00")

    data = await cmv_of(client, as_admin, day(1), day(7))

    assert (data["windows"][0]["spread"], values(data)[day(1)]) == ("even", "15.43")


async def test_c29_on_the_day_of_the_cut(client, as_admin, cuts, line):
    """Case 08: written today, the count lines belong to the day of the cut."""
    await cuts(at(0), at(7, 23))
    written = await line("count_consumption", "-140.00", at(7, 23))
    assert operational_day(written.created_at) == TODAY

    window, after = await cmv_of(client, as_admin, day(1), day(7)), await cmv_of(client, as_admin, day(8), day(8))

    assert (window["total"], window["seal"]) == ("140.00", "exact")
    assert after["total"] == "20.00"  # the estimate: 140.00 / 7


async def test_c30_a_reversed_count_joins_the_windows(client, as_admin, admin_a, db_session, cuts, line):
    """Case 09."""
    _, middle, _ = await cuts(at(0), at(4), at(7))
    await line("count_consumption", "-140.00", at(4))
    await line("count_consumption", "-12.80", at(7))
    await db_session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id == middle)
        .values(reversed_at=at(8), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Contagem errada")
    )

    data = await cmv_of(client, as_admin, day(1), day(7))

    assert [(w["total"], w["first_day"], w["last_day"]) for w in data["windows"]] == [("152.80", day(1).isoformat(), day(7).isoformat())]
    assert (data["total"], data["seal"]) == ("152.80", "exact")


async def test_c31_estimated_after_the_last_cut(client, as_admin, week, line):
    """Case 10: 12.80 + 108.00 / 7."""
    await line("label_use", "-12.80", at(8, 12))

    data = await cmv_of(client, as_admin, day(8), day(8))

    assert (data["seal"], data["total"], data["inexact_days"], data["inexact_value"]) == ("estimated", "28.23", 1, "28.23")
    assert data["days"] == [{"day": day(8).isoformat(), "status": "estimated", "value": "28.23", "known": "12.80"}]
    assert data["windows"] == []


async def test_a_period_across_a_window(client, as_admin, week):
    """Case 11."""
    data = await cmv_of(client, as_admin, day(2), day(7))

    assert (data["seal"], data["total"], data["inexact_days"], data["inexact_value"]) == ("prorated", "124.57", 6, "124.57")
    assert {row["status"] for row in data["days"]} == {"prorated"}
    assert data["windows"][0]["total"] == "140.00"


async def test_an_order_has_its_day(client, as_admin, cuts, line, kitchen):  # noqa: F811
    """Case 12: the raw of the recipe on the day of the order; only the difference stays known."""
    await cuts(at(0), at(7))
    await line("count_consumption", "-70.00", at(7))
    response = await client.post(
        ORDERS_URL, json={"lines": [{"recipe_id": str(kitchen["molho"].id), "quantity": "15"}]}, headers=as_admin
    )
    assert response.status_code == 201, response.text
    order = response.json()["data"][0]
    done = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "15"}, headers=as_admin)
    assert done.status_code == 200, done.text

    data = await cmv_of(client, as_admin, TODAY, TODAY)

    [today] = data["days"]
    assert (today["status"], today["known"], today["value"]) == ("estimated", "0.00", "10.00")


async def test_the_share_of_revenue(client, as_admin, db_session, week, salt, make_posting):  # noqa: F811
    """Case 13."""
    for n in range(1, 8):
        await add_day_posting(db_session, make_posting, salt, day(n), "10.00", revenue="100.00")

    covered = await cmv_of(client, as_admin, day(1), day(7))
    short = await cmv_of(client, as_admin, day(1), day(8))  # day 8 has no posting

    assert (covered["revenue"], covered["cmv_percent"]) == ("700.00", "20.00")
    assert (short["revenue"], short["cmv_percent"]) == (None, None)


async def test_an_invalid_period(client, as_admin):
    """Case 14."""
    for first, last in ((day(5), day(4)), (TODAY - timedelta(days=366), TODAY), (TODAY, TODAY + timedelta(days=1))):
        response = await cmv(client, as_admin, first, last)
        assert (response.status_code, error(response)["code"]) == (422, "CMV_PERIOD_INVALID")
    assert (await cmv(client, as_admin, TODAY - timedelta(days=365), TODAY)).status_code == 200


async def test_only_the_admin_and_the_own_company(client, as_admin, as_stockist, week, line, make_item, make_category, company_b, add_movement):  # fmt: skip
    """Case 15."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await add_movement(other, quantity="1000", total_value=Decimal("10.00"), effective_at=at(0, 12))
    await line("waste", "-5.00", at(2, 12), item=other)

    assert (await cmv(client, as_stockist, day(1), day(7))).status_code == 403
    assert (await cmv_of(client, as_admin, day(1), day(7)))["total"] == "140.00"
