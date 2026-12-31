"""The operational day of the whole module (Sales 33 §10)."""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from src.modules.sales.services import clock
from src.modules.stock_count.services import sales_day
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, resale_line, sold

pytestmark = pytest.mark.anyio

ZONE = ZoneInfo("America/Sao_Paulo")
POSTINGS = f"{SALES_URL}/postings"


def local(year: int, month: int, day: int, hour: int = 12, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=ZONE)


@pytest.fixture
def at(monkeypatch):
    """Moves the module's clock to a moment."""

    def set_now(moment: datetime) -> None:
        monkeypatch.setattr(clock, "now_utc", lambda: moment.astimezone(UTC))

    return set_now


@pytest.mark.parametrize(
    ("moment", "expected"),
    [
        (local(2026, 11, 20, 3, 59), date(2026, 11, 19)),
        (local(2026, 11, 20, 4, 0), date(2026, 11, 20)),
        (local(2026, 12, 1, 3, 59), date(2026, 11, 30)),
        (local(2027, 1, 1, 3, 59), date(2026, 12, 31)),
        (local(2027, 1, 1, 4, 0), date(2027, 1, 1)),
    ],
)
def test_the_day_turns_at_four_in_sao_paulo(moment, expected):
    """Case 01."""
    assert clock.operational_day(moment.astimezone(UTC)) == expected


def test_the_same_day_as_the_stock_count():
    """Case 08: the rule is copied from the stock count, which sales cannot import."""
    start = datetime(2026, 11, 20, tzinfo=UTC)
    moments = [start + timedelta(hours=hour) for hour in range(24)]

    assert [clock.operational_day(m) for m in moments] == [sales_day.operational_day(m) for m in moments]


@pytest.fixture
async def beer(make_item):
    return await make_item(name="Cerveja", base_unit="un", unit="un", is_resale=True)


@pytest.fixture
async def pizza_linked(kitchen, link_recipe):
    await link_recipe("1577", kitchen["pizza"])


async def _confirm(client, headers, body) -> dict:
    response = await client.post(POSTINGS, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


@pytest.mark.parametrize("moment", [local(2027, 1, 1, 2), local(2026, 12, 31, 22)])
async def test_the_code_takes_the_year_of_the_operational_day(client, as_admin, pizza_linked, at, moment):
    """Cases 02 and 03: both moments belong to 31/12/2026, the second already being 2027 in UTC."""
    at(moment)
    day = date(2026, 12, 31)

    data = await _confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1"), start=day, end=day))

    assert data["code"] == "VD-2026-001"


@pytest.mark.parametrize(
    ("start", "end", "field"),
    [(0, 0, None), (0, 1, "period_end"), (1, 1, "period_start")],
)
async def test_the_period_stops_today(client, as_admin, at, start, end, field):
    """Case 04: days relative to the operational today."""
    at(local(2026, 11, 20, 2))  # still the 19th
    today = date(2026, 11, 19)
    params = {
        "period_start": (today + timedelta(days=start)).isoformat(),
        "period_end": (today + timedelta(days=end)).isoformat(),
    }

    response = await client.get(f"{SALES_URL}/periods/check", params=params, headers=as_admin)

    body = response.json()
    if field is None:
        assert response.status_code == 200, response.text
    else:
        assert (body["error"]["code"], body["error"]["field"]) == ("PERIOD_INVALID", field)
        assert body["error"]["message"].endswith("não pode passar de hoje.")


async def test_the_delay_counts_from_the_operational_day(client, as_admin, make_posting, at):
    """Case 05: at 10 p.m. it is already the next day in UTC."""
    at(local(2026, 11, 20, 22))
    await make_posting(period_start=date(2026, 11, 19), period_end=date(2026, 11, 19))

    data = (await client.get(f"{SALES_URL}/status", headers=as_admin)).json()["data"]

    assert (data["today"], data["days_behind"]) == ("2026-11-20", 1)


async def test_the_month_starts_at_four_of_the_first_day(client, as_admin, make_posting, at):
    """Case 06."""
    at(local(2026, 11, 15))
    await make_posting(confirmed_at=local(2026, 11, 1, 3).astimezone(UTC))
    await make_posting(confirmed_at=local(2026, 11, 1, 5).astimezone(UTC))

    data = (await client.get(f"{POSTINGS}/summary", headers=as_admin)).json()["data"]

    assert data["month_postings"] == 1


async def test_the_repeated_file_names_the_local_date(client, as_admin, pizza_linked, make_posting, at):
    """Case 07: confirmed at 10 p.m. of the 10th, the 11th in UTC."""
    at(local(2026, 11, 20))
    day = date(2026, 11, 10)
    body = file_body(sold("001577", "PIZZA", "1"), start=day, end=day)
    await make_posting(
        source="file", file_name="vendas.csv", file_size=1234, file_hash=body["file"]["sha256"],
        uploaded_at=local(2026, 11, 10, 22).astimezone(UTC), confirmed_at=local(2026, 11, 10, 22).astimezone(UTC),
        code_year=2026, period_start=day, period_end=day,
    )  # fmt: skip

    response = await client.post(POSTINGS, json=body, headers=as_admin)

    assert response.json()["error"]["message"].startswith("Este arquivo já foi lançado em 10/11/2026 (")


async def test_each_company_counts_alone_at_the_turn_of_the_year(
    client, as_admin, as_admin_b, pizza_linked, make_item, make_category, company_b, beer, at
):
    """Case 09."""
    at(local(2027, 1, 1, 2))
    day = date(2026, 12, 31)
    foreign = await make_item(
        company_b, await make_category(company_b, name="Bebidas"), name="Suco", base_unit="un", unit="un", is_resale=True
    )
    ours = manual_body(resale_line(beer, "1"), start=day, end=day)
    theirs = manual_body(resale_line(foreign, "1"), start=day, end=day)

    codes = [
        (await _confirm(client, as_admin, ours))["code"],
        (await _confirm(client, as_admin_b, theirs))["code"],
        (await _confirm(client, as_admin, ours))["code"],
    ]

    assert codes == ["VD-2026-001", "VD-2026-001", "VD-2026-002"]
