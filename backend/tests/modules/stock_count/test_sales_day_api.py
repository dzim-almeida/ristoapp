"""The last day of sales of a closing (Stock-Count 59 §10, cases 01 to 21; sales decisions 205 to 211).

The measurements are dated by hand, on fixed days of November 2026.
"""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select, update

from src.modules.stock_count.database.model import (
    StockCountEvent,
    StockCountExecution,
    StockCountItem,
    StockCountRound,
)
from src.modules.stock_count.services import cmv, report, sales_day
from src.modules.stock_count.services.executions import reading
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.stock_count.conftest import error, send_cards, start_count, unit
from tests.modules.stock_count.cycle_world import at as cycle_at
from tests.modules.stock_count.cycle_world import close_at, cmv_of, day as cycle_day
from tests.modules.stock_count.test_closings_api import (
    closed,
    late_counts,
    measure_all,
    start_closing,
    stock,  # noqa: F401
)
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, measured, validate

pytestmark = pytest.mark.anyio

ZONE = ZoneInfo("America/Sao_Paulo")
TUESDAY = date(2026, 11, 24)
MONDAY = TUESDAY - timedelta(days=1)


@pytest.fixture(autouse=True)
def reading_on(monkeypatch):
    """The reading of the sales switched on, in every module that imports the constant."""
    for module in (cmv, report, reading):
        monkeypatch.setattr(module, "SALES_COMPARISON_ENABLED", True)


def local(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=ZONE)


def operational_today() -> date:
    return sales_day.operational_day(datetime.now(UTC))


def url(execution: dict, suffix: str = "") -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}{suffix}"


async def detail(client, headers, execution: dict) -> dict:
    response = await client.get(url(execution), headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def set_marks(db_session, execution: dict, *moments: datetime) -> None:
    """Date the measurements of the execution, in item order; the last moment repeats."""
    stmt = (
        select(StockCountRound.id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(StockCountItem.execution_id == uuid.UUID(execution["id"]), StockCountRound.marked_at.is_not(None))
        .order_by(StockCountItem.position)
    )
    for index, round_id in enumerate(list(await db_session.scalars(stmt))):
        await db_session.execute(
            update(StockCountRound)
            .where(StockCountRound.id == round_id)
            .values(marked_at=moments[min(index, len(moments) - 1)])
        )


@pytest.fixture
async def open_closing(client, as_admin, stock, db_session):
    """A closing in progress, everything measured at 22 h of Tuesday, the cards not sent yet."""
    execution, rows = await start_closing(client, as_admin)
    await measure_all(client, as_admin, execution, rows)
    await set_marks(db_session, execution, local(TUESDAY, 22))
    return execution


async def finalize(client, headers, execution: dict, body: dict | None = None):
    assert await send_cards(client, headers, execution) is None
    kwargs = {} if body is None else {"json": body}
    return await client.post(url(execution, "/submit"), headers=headers, **kwargs)


async def set_day(client, headers, execution: dict, day: date):
    return await client.patch(url(execution, "/sales-day"), json={"last_sales_day": day.isoformat()}, headers=headers)


async def events(db_session, execution: dict, event_type: str) -> list[dict | None]:
    stmt = (
        select(StockCountEvent.details)
        .where(StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == event_type)
        .order_by(StockCountEvent.created_at)
    )
    return list(await db_session.scalars(stmt))


async def row_of(db_session, execution: dict) -> StockCountExecution:
    return await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)


@pytest.mark.parametrize(
    "moment, expected",
    [
        (local(TUESDAY, 8), MONDAY),
        (local(TUESDAY, 11, 59), MONDAY),
        (local(TUESDAY, 12), TUESDAY),
        (local(TUESDAY, 22), TUESDAY),
        (local(TUESDAY + timedelta(days=1), 1, 30), TUESDAY),
        (local(TUESDAY + timedelta(days=1), 4), TUESDAY),
    ],
    ids=["08:00", "11:59", "12:00", "22:00", "01:30 of the next", "04:00 of the next"],
)
def test_the_suggestion_follows_the_hour_of_the_measurement(moment, expected):
    """Case 01 (decision 207)."""
    assert sales_day.suggested_sales_day(moment) == expected


async def test_the_detail_of_a_closing_in_progress(client, as_admin, open_closing):
    """Case 02."""
    before = operational_today()

    data = (await detail(client, as_admin, open_closing))["sales_day"]

    assert (data["suggested"], data["confirmed"], data["earliest"], data["spans_days"]) == (
        "2026-11-24", None, "2026-11-23", False,
    )  # fmt: skip
    assert data["latest"] in {before.isoformat(), operational_today().isoformat()}


async def test_no_suggestion_without_a_measurement(client, as_admin, stock):
    """Case 03."""
    execution, _ = await start_closing(client, as_admin)

    data = (await detail(client, as_admin, execution))["sales_day"]

    assert (data["suggested"], data["confirmed"], data["spans_days"]) == (None, None, False)


@pytest.mark.parametrize(
    "hours, spans", [((10, 14), True), ((14, 22), False)], ids=["across noon", "same side of noon"]
)
async def test_measurements_that_lead_to_different_days(client, as_admin, open_closing, db_session, hours, spans):
    """Cases 04 and 05: the suggestion is the one of the latest measurement."""
    await set_marks(db_session, open_closing, local(TUESDAY, hours[0]), local(TUESDAY, hours[1]))

    data = (await detail(client, as_admin, open_closing))["sales_day"]

    assert (data["spans_days"], data["suggested"]) == (spans, "2026-11-24")


async def test_finalizing_with_the_day(client, as_admin, open_closing, db_session, admin_a):
    """Case 06."""
    response = await finalize(client, as_admin, open_closing, {"last_sales_day": "2026-11-24"})

    assert response.status_code == 200, response.text
    assert response.json()["data"]["sales_day"]["confirmed"] == "2026-11-24"
    assert len(await events(db_session, open_closing, "submitted")) == 2  # the card and the finalization
    assert await events(db_session, open_closing, "sales_day_set") == [
        {"from": None, "to": "2026-11-24", "suggested": "2026-11-24"}
    ]
    stmt = select(StockCountEvent.actor_name).where(StockCountEvent.event_type == "sales_day_set")
    assert await db_session.scalar(stmt) == admin_a[0].name


@pytest.mark.parametrize("body", [None, {}, {"last_sales_day": None}], ids=["no body", "empty", "null"])
async def test_finalizing_without_the_day(client, as_admin, open_closing, db_session, body):
    """Case 07: the suggestion is never written by itself."""
    response = await finalize(client, as_admin, open_closing, body)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "awaiting_validation"
    assert (await row_of(db_session, open_closing)).last_sales_day is None
    assert await events(db_session, open_closing, "sales_day_set") == []


@pytest.mark.parametrize("side", ["below", "above"])
async def test_a_day_out_of_the_limits(client, as_admin, open_closing, db_session, side):
    """Case 08 (decision 208): nothing is written."""
    day = MONDAY - timedelta(days=1) if side == "below" else operational_today() + timedelta(days=2)

    response = await finalize(client, as_admin, open_closing, {"last_sales_day": day.isoformat()})

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "SALES_DAY_INVALID", "last_sales_day",
    ), response.text  # fmt: skip
    assert "23/11/2026" in error(response)["message"]
    row = await row_of(db_session, open_closing)
    assert (row.status, row.cut_at, row.last_sales_day) == ("in_progress", None, None)
    assert await events(db_session, open_closing, "sales_day_set") == []


@pytest.mark.parametrize("side", ["earliest", "latest"])
async def test_the_limits_are_accepted(client, as_admin, open_closing, db_session, side):
    """Case 09."""
    day = (await detail(client, as_admin, open_closing))["sales_day"][side]

    response = await finalize(client, as_admin, open_closing, {"last_sales_day": day})

    assert response.status_code == 200, response.text
    assert (await row_of(db_session, open_closing)).last_sales_day == date.fromisoformat(day)


async def test_a_partial_count_has_no_day(client, as_admin, stock, db_session):
    """Case 10."""
    execution, [row] = await start_count(client, as_admin, [stock["Arroz"]])
    await measured(client, as_admin, execution, row, unit("10", "kg"))

    response = await finalize(client, as_admin, execution, {"last_sales_day": "2026-11-24"})

    assert (response.status_code, error(response)["code"]) == (422, "SALES_DAY_INVALID"), response.text
    assert (await detail(client, as_admin, execution))["sales_day"] is None


async def test_a_late_count_has_no_day(client, as_admin, stock, db_session):
    """Case 10, the late count: the cycle uses the day of the closing."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))
    late = (await late_counts(client, as_admin, closing, start=True)).json()["data"]
    listed = await client.get(url(late, "/items"), params={"page_size": 100}, headers=as_admin)
    for row in listed.json()["data"]:
        await measured(client, as_admin, late, row, unit("58", "kg"))

    response = await finalize(client, as_admin, late, {"last_sales_day": "2026-11-24"})

    assert (response.status_code, error(response)["code"]) == (422, "SALES_DAY_INVALID"), response.text
    assert (await detail(client, as_admin, late))["sales_day"] is None


async def test_finalizing_again_ignores_the_body(client, as_admin, open_closing, db_session):
    """Case 11: the day is changed through its own route."""
    await finalize(client, as_admin, open_closing, {"last_sales_day": "2026-11-24"})

    response = await client.post(url(open_closing, "/submit"), json={"last_sales_day": "2026-11-23"}, headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["sales_day"]["confirmed"] == "2026-11-24"
    assert len(await events(db_session, open_closing, "sales_day_set")) == 1


async def test_the_day_is_set_and_corrected_after(client, as_admin, admin_password, open_closing, db_session):
    """Case 12: awaiting validation, validated and reversed."""
    await finalize(client, as_admin, open_closing)

    first = await set_day(client, as_admin, open_closing, TUESDAY)
    assert (await validate(client, as_admin, open_closing)).status_code == 200
    second = await set_day(client, as_admin, open_closing, MONDAY)
    reversal = await client.post(
        url(open_closing, "/reversal"), json={"password": ADMIN_PASSWORD, "reason": "Lançada errada"},
        headers=admin_password["headers"],
    )  # fmt: skip
    assert reversal.status_code == 200, reversal.text
    third = await set_day(client, as_admin, open_closing, TUESDAY)

    assert [r.status_code for r in (first, second, third)] == [200, 200, 200], third.text
    assert [(d["from"], d["to"]) for d in await events(db_session, open_closing, "sales_day_set")] == [
        (None, "2026-11-24"), ("2026-11-24", "2026-11-23"), ("2026-11-23", "2026-11-24"),
    ]  # fmt: skip
    assert third.json()["data"]["sales_day"]["confirmed"] == "2026-11-24"


async def test_setting_the_same_day_writes_nothing(client, as_admin, open_closing, db_session):
    """Case 13."""
    await finalize(client, as_admin, open_closing, {"last_sales_day": "2026-11-24"})

    response = await set_day(client, as_admin, open_closing, TUESDAY)

    assert response.status_code == 200, response.text
    assert len(await events(db_session, open_closing, "sales_day_set")) == 1


@pytest.mark.parametrize("state", ["in_progress", "recount", "cancelled"])
async def test_the_route_refuses_a_count_still_being_worked(client, as_admin, open_closing, db_session, state):
    """Case 14."""
    if state == "recount":
        await finalize(client, as_admin, open_closing)
        rows = (await client.get(url(open_closing, "/items"), params={"page_size": 100}, headers=as_admin)).json()["data"]
        again = await client.post(
            url(open_closing, f"/items/{rows[0]['id']}/recount"),
            json={"version": rows[0]["version"], "reason": "Conferir de novo"}, headers=as_admin,
        )  # fmt: skip
        assert again.status_code == 200, again.text
    elif state == "cancelled":
        cancelled = await client.post(url(open_closing, "/cancel"), json={"reason": "Aberta por engano"}, headers=as_admin)
        assert cancelled.status_code == 200, cancelled.text

    response = await set_day(client, as_admin, open_closing, TUESDAY)

    assert (response.status_code, error(response)["code"]) == (409, "EXECUTION_STATUS_INVALID"), response.text
    assert await events(db_session, open_closing, "sales_day_set") == []


async def test_an_old_closing_takes_its_limits_from_the_cut(client, as_admin, open_closing, db_session):
    """Case 15: validated before the series, with no measurement dated."""
    await finalize(client, as_admin, open_closing)
    assert (await validate(client, as_admin, open_closing)).status_code == 200
    items = select(StockCountItem.id).where(StockCountItem.execution_id == uuid.UUID(open_closing["id"]))
    await db_session.execute(
        update(StockCountRound)
        .where(StockCountRound.count_item_id.in_(items))
        .values(marked_at=None, marker_balance=None, marker_entry=None, marker_average_cost=None)
    )
    await db_session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id == uuid.UUID(open_closing["id"]))
        .values(cut_at=local(TUESDAY, 9), submitted_at=local(TUESDAY, 9))
    )

    data = (await detail(client, as_admin, open_closing))["sales_day"]
    response = await set_day(client, as_admin, open_closing, MONDAY)

    assert (data["earliest"], data["latest"], data["suggested"]) == ("2026-11-23", "2026-11-24", "2026-11-23")
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("body", [None, {"last_sales_day": "2026-11-23"}], ids=["kept", "changed"])
async def test_a_recount_and_a_new_finalization(client, as_admin, open_closing, db_session, body):
    """Case 16 (decision 211): the confirmed day stays unless another is given, and the latest day follows
    the new finalization."""
    await finalize(client, as_admin, open_closing, {"last_sales_day": "2026-11-24"})
    await db_session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id == uuid.UUID(open_closing["id"]))
        .values(cut_at=local(TUESDAY, 23), submitted_at=local(TUESDAY, 23))
    )
    assert (await detail(client, as_admin, open_closing))["sales_day"]["latest"] == "2026-11-24"
    rows = (await client.get(url(open_closing, "/items"), params={"page_size": 100}, headers=as_admin)).json()["data"]
    recount = await client.post(
        url(open_closing, f"/items/{rows[0]['id']}/recount"),
        json={"version": rows[0]["version"], "reason": "Conferir de novo"}, headers=as_admin,
    )  # fmt: skip
    assert recount.status_code == 200, recount.text
    await measured(client, as_admin, open_closing, recount.json()["data"], unit("10", "kg"))

    response = await finalize(client, as_admin, open_closing, body)

    assert response.status_code == 200, response.text
    data = response.json()["data"]["sales_day"]
    assert data["confirmed"] == ("2026-11-24" if body is None else "2026-11-23")
    assert data["latest"] >= "2026-11-25"
    assert len(await events(db_session, open_closing, "sales_day_set")) == (1 if body is None else 2)


async def test_the_day_does_not_touch_the_cmv(client, as_admin, stock, db_session):
    """Case 17 (decision 210): only the revenue compared changes, never the money of the CMV."""
    await close_at(client, as_admin, db_session, stock, 1)
    end = await close_at(client, as_admin, db_session, stock, 8)
    before = (await cmv_of(client, as_admin, 0, 20))["cycles"]

    response = await set_day(client, as_admin, end, cycle_day(8))

    assert response.status_code == 200, response.text
    after = (await cmv_of(client, as_admin, 0, 20))["cycles"]
    assert [(c["total"], c["parts"]) for c in after] == [(c["total"], c["parts"]) for c in before]
    assert cycle_at(8).date() == cycle_day(8)


async def test_the_stockist_never_sees_the_day(client, as_admin, as_stockist, open_closing, db_session):
    """Case 18 (decision 227)."""
    await finalize(client, as_admin, open_closing, {"last_sales_day": "2026-11-24"})

    data = await detail(client, as_stockist, open_closing)
    listed = await client.get(url(open_closing, "/events"), params={"page_size": 100}, headers=as_stockist)
    by_admin = await client.get(url(open_closing, "/events"), params={"page_size": 100}, headers=as_admin)
    refused = [
        await set_day(client, as_stockist, open_closing, MONDAY),
        await client.post(url(open_closing, "/submit"), json={"last_sales_day": "2026-11-23"}, headers=as_stockist),
    ]

    assert data["sales_day"] is None
    types = [event["event_type"] for event in listed.json()["data"]]
    assert "sales_day_set" not in types
    assert listed.json()["meta"]["total_items"] == len(types) == by_admin.json()["meta"]["total_items"] - 1
    assert "2026-11-24" not in listed.text
    assert [(r.status_code, error(r)["code"]) for r in refused] == [(403, "FORBIDDEN_ROLE")] * 2


async def test_the_cook_gets_no_key_of_the_day(client, as_admin, as_cook, cook_a, stock):
    """Case 19."""
    execution, _ = await start_closing(client, as_admin)
    card = (await detail(client, as_admin, execution))["groups"][0]
    assigned = await client.post(
        url(execution, f"/cards/{card['id']}/assign"), json={"responsible_id": str(cook_a[0].id)}, headers=as_admin
    )
    assert assigned.status_code == 200, assigned.text

    data = await detail(client, as_cook, execution)

    assert "sales_day" not in data and data["cards"]


async def test_another_company_never_sets_the_day(client, as_admin, as_admin_b, open_closing, db_session):
    """Case 20."""
    await finalize(client, as_admin, open_closing)

    responses = [
        await set_day(client, as_admin_b, open_closing, TUESDAY),
        await client.post(url(open_closing, "/submit"), json={"last_sales_day": "2026-11-24"}, headers=as_admin_b),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(404, "EXECUTION_NOT_FOUND")] * 2
    assert (await row_of(db_session, open_closing)).last_sales_day is None
    assert await events(db_session, open_closing, "sales_day_set") == []


async def test_with_the_reading_off_the_day_is_written_but_not_shown(
    client, as_admin, open_closing, db_session, monkeypatch
):
    """Case 21 (D2)."""
    monkeypatch.setattr(reading, "SALES_COMPARISON_ENABLED", False)
    finalized = await finalize(client, as_admin, open_closing)

    response = await set_day(client, as_admin, open_closing, TUESDAY)

    assert finalized.json()["data"]["sales_day"] is None
    assert (response.status_code, response.json()["data"]["sales_day"]) == (200, None), response.text
    assert (await row_of(db_session, open_closing)).last_sales_day == TUESDAY
