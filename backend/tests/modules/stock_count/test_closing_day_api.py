"""The day a count closes (Stock-Count 31 §10)."""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select, update

from src.modules.sales.database.model import SalePostingLine
from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution
from src.modules.stock_count.services.closing_day import (
    closing_day_choices,
    keep_last_cut_per_day,
    operational_day,
)
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, unit
from tests.modules.stock_count.test_cmv_api import at, cmv_of, cuts, day, line, salt  # noqa: F401
from tests.modules.stock_count.test_count_markers_api import save
from tests.modules.stock_count.test_report_api import report_of, row_of
from tests.modules.stock_count.test_reversal_api import reverse
from tests.modules.stock_count.test_write_off_api import EXECUTIONS_URL, measured, validate

pytestmark = pytest.mark.anyio

ZONE = ZoneInfo("America/Sao_Paulo")
LOSSES_URL = "/api/v1/inventory/declared-losses"
SUMMARY_URL = f"{STOCK_COUNT_URL}/declared-losses/summary"


def today() -> date:
    return operational_day(datetime.now(UTC))


async def submit(client, headers, execution, **body):
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", json=body, headers=headers)


async def execution_of(client, headers, execution) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def events(db_session, execution, event_type: str) -> list[dict]:
    rows = await db_session.scalars(
        select(StockCountEvent.details).where(
            StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == event_type
        )
    )
    return list(rows)


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.02")  # 10 kg at R$ 20.00/kg
    return item


@pytest.fixture
async def onion(make_item, with_cost):
    item = await make_item(name="Cebola")
    await with_cost(item, 10000, "0.01")
    return item


async def measured_count(client, headers, quantities: dict) -> tuple[dict, list[dict]]:
    """A count of the items with their quantities in kg, measured and not submitted."""
    execution, rows = await start_count(client, headers, list(quantities))
    by_name = {item.name: quantity for item, quantity in quantities.items()}
    for row in rows:
        await measured(client, headers, execution, row, unit(by_name[row["item"]["name"]], "kg"))
    return execution, rows


async def validated(client, headers, quantities: dict, *, day_: date | None = None, **body) -> dict:
    """A count submitted (closing today or `day_`) and validated, surpluses accepted."""
    execution, rows = await measured_count(client, headers, quantities)
    response = await submit(client, headers, execution, closing_day=(day_ or today()).isoformat())
    assert response.status_code == 200, response.text
    accepted = [{"item_id": row["id"], "reason": "Sobra conferida na prateleira"} for row in rows]
    response = await validate(client, headers, execution, accepted_surpluses=accepted, **body)
    if response.status_code == 422 and error(response)["code"] != "COUNT_CLOSING_DAY_INVALID":
        response = await validate(client, headers, execution, **body)  # no surplus above the tolerance
    assert response.status_code == 200, response.text
    return response.json()["data"]


# --- the choices and the submission ------------------------------------------------------------


def test_choices_follow_the_operational_day():
    """Case 01: no suggestion; the day turns at 4 a.m."""
    before = closing_day_choices(datetime(2026, 12, 7, 3, 59, tzinfo=ZONE))
    after = closing_day_choices(datetime(2026, 12, 7, 4, 0, tzinfo=ZONE))

    assert (before.previous, before.same) == (date(2026, 12, 5), date(2026, 12, 6))
    assert (after.previous, after.same) == (date(2026, 12, 6), date(2026, 12, 7))
    assert set(vars(type(after))) >= {"previous", "same"}


@pytest.mark.parametrize("offset", [0, 1])
async def test_the_first_submission_records_the_day(client, as_admin, db_session, tomato, offset):
    """Case 02."""
    execution, _ = await measured_count(client, as_admin, {tomato: "10"})
    chosen = today() - timedelta(days=offset)

    response = await submit(client, as_admin, execution, closing_day=chosen.isoformat())

    assert response.status_code == 200, response.text
    assert response.json()["data"]["closing_day"] == chosen.isoformat()
    [details] = await events(db_session, execution, "submitted")
    assert details["closing_day"] == chosen.isoformat()


@pytest.mark.parametrize("body", [{}, {"closing_day": "two days ago"}, {"closing_day": "tomorrow"}])
async def test_the_first_submission_needs_one_of_the_two_days(client, as_admin, tomato, body):
    """Case 03."""
    execution, _ = await measured_count(client, as_admin, {tomato: "10"})
    if body.get("closing_day") == "two days ago":
        body = {"closing_day": (today() - timedelta(days=2)).isoformat()}
    elif body.get("closing_day") == "tomorrow":
        body = {"closing_day": (today() + timedelta(days=1)).isoformat()}

    response = await submit(client, as_admin, execution, **body)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "COUNT_CLOSING_DAY_INVALID", "closing_day")
    data = await execution_of(client, as_admin, execution)
    assert (data["status"], data["cut_at"], data["closing_day"]) == ("in_progress", None, None)


async def test_a_resubmission_keeps_the_day(client, as_admin, tomato):
    """Case 04."""
    execution, rows = await measured_count(client, as_admin, {tomato: "10"})
    yesterday = today() - timedelta(days=1)
    await submit(client, as_admin, execution, closing_day=yesterday.isoformat())
    recount = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{rows[0]['id']}/recount", json={"version": 2, "reason": "Conferir de novo"},
        headers=as_admin,
    )  # fmt: skip
    assert recount.status_code == 200, recount.text
    await save(client, as_admin, execution, recount.json()["data"], unit("9", "kg"))

    other = await submit(client, as_admin, execution, closing_day=today().isoformat())
    bare = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)

    assert other.json()["data"]["closing_day"] == yesterday.isoformat()
    assert (bare.status_code, bare.json()["data"]["closing_day"]) == (200, yesterday.isoformat())


async def test_submitting_a_count_awaiting_validation_changes_nothing(client, as_admin, tomato):
    """Case 05."""
    execution, _ = await measured_count(client, as_admin, {tomato: "10"})
    await submit(client, as_admin, execution, closing_day=today().isoformat())

    again = await submit(client, as_admin, execution, closing_day=(today() - timedelta(days=1)).isoformat())

    assert (again.status_code, again.json()["data"]["closing_day"]) == (200, today().isoformat())


async def test_the_choices_by_status(client, as_admin, tomato):
    """Case 06."""
    execution, rows = await measured_count(client, as_admin, {tomato: "10"})
    in_progress = await execution_of(client, as_admin, execution)
    submitted = (await submit(client, as_admin, execution, closing_day=today().isoformat())).json()["data"]
    recount = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{rows[0]['id']}/recount", json={"version": 2, "reason": "Conferir de novo"},
        headers=as_admin,
    )  # fmt: skip
    recounting = await execution_of(client, as_admin, execution)
    await save(client, as_admin, execution, recount.json()["data"], unit("10", "kg"))
    await submit(client, as_admin, execution)
    done = (await validate(client, as_admin, execution)).json()["data"]
    now_choices = closing_day_choices(datetime.now(UTC))
    cut_choices = closing_day_choices(datetime.fromisoformat(submitted["cut_at"]))

    assert in_progress["closing_day_choices"] == {"previous": now_choices.previous.isoformat(), "same": now_choices.same.isoformat()}
    assert in_progress["closing_day"] is None
    assert submitted["closing_day_choices"] == {"previous": cut_choices.previous.isoformat(), "same": cut_choices.same.isoformat()}
    assert submitted["closing_day"] == today().isoformat()
    assert (recounting["closing_day_choices"], done["closing_day_choices"]) == (None, None)


async def test_an_unknown_field_is_refused(client, as_admin, tomato):
    """Case 07."""
    execution, _ = await measured_count(client, as_admin, {tomato: "10"})

    response = await submit(client, as_admin, execution, closing_day=today().isoformat(), when="now")

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@dataclass(frozen=True)
class _Cut:
    cut_at: datetime
    closing_day: date


def test_keep_the_last_cut_per_day():
    """Case 08."""
    d = date(2026, 12, 1)
    first, same_day, earlier_day, next_day = (
        _Cut(datetime(2026, 12, 1, 22, tzinfo=UTC), d),
        _Cut(datetime(2026, 12, 2, 10, tzinfo=UTC), d),
        _Cut(datetime(2026, 12, 3, 10, tzinfo=UTC), d - timedelta(days=1)),
        _Cut(datetime(2026, 12, 4, 10, tzinfo=UTC), d + timedelta(days=3)),
    )

    assert keep_last_cut_per_day([same_day, first]) == [same_day]
    assert keep_last_cut_per_day([first, earlier_day, next_day]) == [earlier_day, next_day]
    assert keep_last_cut_per_day([next_day, first]) == [first, next_day]


# --- the period CMV ----------------------------------------------------------------------------


async def declare_days(db_session, ids: list[uuid.UUID], days: list[date | None]) -> None:
    for execution_id, closing in zip(ids, days, strict=True):
        await db_session.execute(
            update(StockCountExecution).where(StockCountExecution.id == execution_id).values(closing_day=closing)
        )


async def test_cmv_windows_follow_the_declared_days(client, as_admin, db_session, cuts, line):  # noqa: F811
    """Case 09: counts on Monday mornings declared as Sunday; the total is the same (split by the instant)."""
    ids = await cuts(at(1, 9), at(8, 9))
    await line("waste", "-14.00", at(4, 12))
    before = await cmv_of(client, as_admin, day(0), day(8))
    await declare_days(db_session, ids, [day(0), day(7)])

    after = await cmv_of(client, as_admin, day(0), day(8))

    [old] = before["windows"]
    [window] = after["windows"]
    assert (old["first_day"], old["last_day"]) == (day(2).isoformat(), day(8).isoformat())
    assert (window["first_day"], window["last_day"], window["total"]) == (day(1).isoformat(), day(7).isoformat(), old["total"])


async def test_a_line_between_the_turn_and_the_cut_stays_in_the_window(client, as_admin, db_session, cuts, line):  # noqa: F811
    """Case 10: a purchase-like line at 6 a.m. on Monday, before a cut that closes Sunday."""
    ids = await cuts(at(1, 9), at(8, 9))
    await declare_days(db_session, ids, [day(0), day(7)])
    await line("waste", "-7.00", at(8, 6))

    data = await cmv_of(client, as_admin, day(1), day(7))

    [window] = data["windows"]
    assert (window["last_day"], window["known"]) == (day(7).isoformat(), "7.00")


async def test_a_count_without_the_day_uses_the_day_of_its_cut(client, as_admin, cuts):  # noqa: F811
    """Case 11."""
    await cuts(at(1), at(8))

    [window] = (await cmv_of(client, as_admin, day(0), day(8)))["windows"]

    assert (window["first_day"], window["last_day"]) == (day(2).isoformat(), day(8).isoformat())


# --- the report --------------------------------------------------------------------------------


async def move_back(db_session, execution: dict, days: int, *, closing: date | None) -> None:
    """Move the cut and every marker of a count `days` back, with its declared day."""
    from src.modules.stock_count.database.model import StockCountItem, StockCountRound

    execution_id = uuid.UUID(execution["id"])
    shift = timedelta(days=days)
    await db_session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id == execution_id)
        .values(cut_at=StockCountExecution.cut_at - shift, submitted_at=StockCountExecution.submitted_at - shift, closing_day=closing)
    )
    items = select(StockCountItem.id).where(StockCountItem.execution_id == execution_id)
    await db_session.execute(
        update(StockCountRound).where(StockCountRound.count_item_id.in_(items)).values(marked_at=StockCountRound.marked_at - shift)
    )


async def add_sales(db_session, make_posting, item, first: date, last: date, grams: str, value: str):  # noqa: F811
    posting = await make_posting(period_start=first, period_end=last, total_revenue=Decimal("700.00"), covered_revenue=Decimal("700.00"))
    db_session.add(
        SalePostingLine(
            company_id=posting.company_id, posting_id=posting.id, item_id=item.id, item_name=item.name,
            requested=Decimal(grams), total_value=Decimal(value),
        )  # fmt: skip
    )
    await db_session.flush()


async def test_the_report_follows_the_declared_days(client, as_admin, db_session, tomato, make_posting):  # noqa: F811
    """Case 12: a Monday-to-Sunday posting is compared when both counts close on Sundays."""
    first = await validated(client, as_admin, {tomato: "10"})
    sunday = today() - timedelta(days=1)
    await move_back(db_session, first, 7, closing=sunday - timedelta(days=7))
    await add_sales(db_session, make_posting, tomato, sunday - timedelta(days=6), sunday, "1000", "20.00")
    second = await validated(client, as_admin, {tomato: "9"}, day_=sunday)

    data = await report_of(client, as_admin, second)

    row = row_of(data, "Tomate")
    assert (row["sales_gaps"], row["expected"]) == ([], "1.000")
    assert data["week"]["revenue"] == "700.00"
    assert (data["closing_day"], data["week"]["previous_closing_day"]) == (sunday.isoformat(), (sunday - timedelta(days=7)).isoformat())


async def test_two_counts_closing_the_same_day_compare_no_sales(client, as_admin, tomato):
    """Case 13."""
    await validated(client, as_admin, {tomato: "10"})
    second = await validated(client, as_admin, {tomato: "9"})

    data = await report_of(client, as_admin, second)

    assert data["week"]["revenue"] is None
    assert row_of(data, "Tomate")["expected"] is None


async def test_another_company_neither_submits_nor_reads(client, as_admin, as_admin_b, tomato):
    """Case 14."""
    execution, _ = await measured_count(client, as_admin, {tomato: "10"})

    response = await submit(client, as_admin_b, execution, closing_day=today().isoformat())
    read = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin_b)

    assert (response.status_code, read.status_code) == (404, 404)


@pytest.fixture
async def three_counts(client, as_admin, db_session, tomato, onion, as_cook):
    """Complete (6 days ago), partial of the tomato (3 days ago), complete (today)."""
    first = await validated(client, as_admin, {tomato: "10", onion: "10"})
    await move_back(db_session, first, 6, closing=today() - timedelta(days=6))
    await client.post(LOSSES_URL, json={"item_id": str(tomato.id), "quantity": "0.5", "unit": "kg", "cause": "spoiled",
                                        "occurred_at": (datetime.now(UTC) - timedelta(days=5)).isoformat()}, headers=as_admin)  # fmt: skip
    partial = await validated(client, as_admin, {tomato: "8"})
    await move_back(db_session, partial, 3, closing=today() - timedelta(days=3))
    await client.post(LOSSES_URL, json={"item_id": str(tomato.id), "quantity": "0.25", "unit": "kg", "cause": "spoiled"}, headers=as_admin)
    last = await validated(client, as_admin, {tomato: "7", onion: "9"})
    return {"first": first, "partial": partial, "last": last}


async def test_a_complete_count_compares_since_the_previous_complete(client, as_admin, three_counts):
    """Case 15."""
    data = await report_of(client, as_admin, three_counts["last"])

    first = three_counts["first"]
    assert (data["week"]["previous"]["id"], data["week"]["closed"]) == (first["id"], True)
    row = row_of(data, "Tomate")
    assert row["real"] == "3.000"  # 2 kg in the partial and 1 kg after it
    assert datetime.fromisoformat(row["window_start"]) < datetime.fromisoformat(three_counts["partial"]["cut_at"])
    assert data["week"]["raw_counted"] == "70.00"  # 3 kg of tomato and 1 kg of onion


async def test_both_stretches_explain_the_item(client, as_admin, three_counts):
    """Case 16: the losses declared in both stretches enter the tomato."""
    row = row_of(await report_of(client, as_admin, three_counts["last"]), "Tomate")

    assert row["losses"] == "0.750"


async def test_an_item_registered_after_the_previous_complete(client, as_admin, db_session, tomato, make_item, with_cost):
    """Case 17."""
    first = await validated(client, as_admin, {tomato: "10"})
    await move_back(db_session, first, 6, closing=today() - timedelta(days=6))
    garlic = await make_item(name="Alho")
    await with_cost(garlic, 5000, "0.03")
    partial = await validated(client, as_admin, {garlic: "5"})
    await move_back(db_session, partial, 3, closing=today() - timedelta(days=3))
    last = await validated(client, as_admin, {tomato: "9", garlic: "4"})

    row = row_of(await report_of(client, as_admin, last), "Alho")

    assert datetime.fromisoformat(row["window_start"]) == await execution_round_marked(db_session, partial, garlic)
    assert row["real"] == "1.000"


async def execution_round_marked(db_session, execution, item) -> datetime:
    from src.modules.stock_count.database.model import StockCountItem, StockCountRound

    return await db_session.scalar(
        select(StockCountRound.marked_at)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(StockCountItem.execution_id == uuid.UUID(execution["id"]), StockCountItem.item_id == item.id)
    )


async def test_a_partial_count_is_unchanged(client, as_admin, db_session, tomato, onion):
    """Case 18: a partial count after a complete one and another partial one."""
    first = await validated(client, as_admin, {tomato: "10", onion: "10"})
    await move_back(db_session, first, 6, closing=today() - timedelta(days=6))
    middle = await validated(client, as_admin, {tomato: "9"})
    await move_back(db_session, middle, 3, closing=today() - timedelta(days=3))
    last = await validated(client, as_admin, {tomato: "8"})

    data = await report_of(client, as_admin, last)

    assert (data["week"]["previous"]["id"], data["week"]["closed"], data["period_start"]) == (middle["id"], False, None)
    assert row_of(data, "Tomate")["real"] == "1.000"


async def test_the_first_complete_count_after_partial_ones(client, as_admin, db_session, tomato, onion):
    """Case 19."""
    partial = await validated(client, as_admin, {tomato: "10"})
    await move_back(db_session, partial, 3, closing=today() - timedelta(days=3))
    complete = await validated(client, as_admin, {tomato: "9", onion: "10"})

    data = await report_of(client, as_admin, complete)

    assert (data["week"]["previous"]["id"], data["week"]["closed"], data["period_start"]) == (partial["id"], False, None)


async def test_a_reversed_complete_count_is_skipped(client, as_admin, db_session, tomato, onion, admin_password):  # noqa: F811
    """Case 20."""
    first = await validated(client, as_admin, {tomato: "10", onion: "10"})
    await move_back(db_session, first, 6, closing=today() - timedelta(days=6))
    second = await validated(client, as_admin, {tomato: "9", onion: "10"})
    await move_back(db_session, second, 3, closing=today() - timedelta(days=3))
    response = await reverse(client, admin_password["headers"], second)
    assert response.status_code == 200, response.text
    last = await validated(client, admin_password["headers"], {tomato: "8", onion: "10"})

    data = await report_of(client, admin_password["headers"], last)

    assert (data["week"]["previous"]["id"], data["period_start"]) == (first["id"], (today() - timedelta(days=5)).isoformat())


async def test_covers_all_items_and_the_period_start(client, as_admin, db_session, tomato, onion):
    """Case 21."""
    first_all, _ = await measured_count(client, as_admin, {tomato: "10", onion: "10"})
    some, _ = await measured_count(client, as_admin, {tomato: "10"})
    first_data = await execution_of(client, as_admin, first_all)
    assert (first_data["covers_all_items"], first_data["period_start"]) == (True, None)
    assert ((await execution_of(client, as_admin, some))["covers_all_items"]) is False
    await submit(client, as_admin, first_all, closing_day=today().isoformat())
    assert (await validate(client, as_admin, first_all)).status_code == 200
    await move_back(db_session, first_all, 6, closing=today() - timedelta(days=6))
    await submit(client, as_admin, some, closing_day=today().isoformat())
    assert (await validate(client, as_admin, some)).status_code == 200
    await move_back(db_session, some, 3, closing=today() - timedelta(days=3))

    next_all, _ = await measured_count(client, as_admin, {tomato: "10", onion: "10"})
    data = await execution_of(client, as_admin, next_all)
    partial = await execution_of(client, as_admin, (await measured_count(client, as_admin, {onion: "10"}))[0])

    assert (data["covers_all_items"], data["period_start"]) == (True, (today() - timedelta(days=5)).isoformat())
    assert (partial["covers_all_items"], partial["period_start"]) == (False, None)


# --- changing the day on validation ------------------------------------------------------------


async def awaiting(client, headers, quantities, closing: date) -> dict:
    execution, _ = await measured_count(client, headers, quantities)
    response = await submit(client, headers, execution, closing_day=closing.isoformat())
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.mark.parametrize("same", [False, True])
async def test_validating_without_a_new_day_keeps_it(client, as_admin, db_session, tomato, same):
    """Case 22."""
    execution = await awaiting(client, as_admin, {tomato: "10"}, today())

    response = await validate(client, as_admin, execution, **({"closing_day": today().isoformat()} if same else {}))

    assert response.json()["data"]["closing_day"] == today().isoformat()
    [details] = await events(db_session, execution, "validated")
    assert "previous_closing_day" not in details


async def test_validating_with_the_other_day_of_the_cut(client, as_admin, db_session, tomato):
    """Case 23, also days after the cut."""
    first = await validated(client, as_admin, {tomato: "10"})
    await move_back(db_session, first, 10, closing=today() - timedelta(days=10))
    execution = await awaiting(client, as_admin, {tomato: "9"}, today())
    await move_back(db_session, execution, 2, closing=today() - timedelta(days=2))
    two_days_ago = today() - timedelta(days=2)

    response = await validate(client, as_admin, execution, closing_day=(two_days_ago - timedelta(days=1)).isoformat())

    assert response.status_code == 200, response.text
    assert response.json()["data"]["closing_day"] == (two_days_ago - timedelta(days=1)).isoformat()
    [details] = await events(db_session, execution, "validated")
    assert (details["closing_day"], details["previous_closing_day"]) == (
        (two_days_ago - timedelta(days=1)).isoformat(), two_days_ago.isoformat(),
    )  # fmt: skip
    data = await report_of(client, as_admin, execution)
    assert data["closing_day"] == (two_days_ago - timedelta(days=1)).isoformat()
    cmv = await cmv_of(client, as_admin, today() - timedelta(days=9), today() - timedelta(days=3))
    assert cmv["windows"][0]["last_day"] == (two_days_ago - timedelta(days=1)).isoformat()


async def test_validating_with_a_day_outside_the_two(client, as_admin, db_session, tomato):
    """Case 24: today, after a cut of two days ago, is not one of them."""
    execution = await awaiting(client, as_admin, {tomato: "10"}, today())
    await move_back(db_session, execution, 2, closing=today() - timedelta(days=2))

    response = await validate(client, as_admin, execution, closing_day=today().isoformat())

    assert (response.status_code, error(response)["code"]) == (422, "COUNT_CLOSING_DAY_INVALID")
    data = await execution_of(client, as_admin, execution)
    assert (data["status"], data["closing_day"]) == ("awaiting_validation", (today() - timedelta(days=2)).isoformat())


async def test_a_count_from_before_the_series(client, as_admin, db_session, tomato):
    """Case 25: awaiting validation without closing_day nor cut_at."""
    execution = await awaiting(client, as_admin, {tomato: "10"}, today())
    row = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]))
    cut = row.cut_at
    await db_session.execute(
        update(StockCountExecution).where(StockCountExecution.id == row.id).values(cut_at=None, closing_day=None)
    )

    response = await validate(client, as_admin, execution, closing_day=(operational_day(cut) - timedelta(days=1)).isoformat())

    assert response.status_code == 200, response.text
    await db_session.refresh(row)
    assert (row.cut_at, row.closing_day) == (cut, operational_day(cut) - timedelta(days=1))


# --- the losses tab ----------------------------------------------------------------------------


async def summary(client, headers) -> dict:
    response = await client.get(SUMMARY_URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_a_partial_count_does_not_restart_the_open_week(client, as_admin, tomato, onion):
    """Case 26."""
    complete = await validated(client, as_admin, {tomato: "10", onion: "10"})
    await client.post(LOSSES_URL, json={"item_id": str(onion.id), "quantity": "1", "unit": "kg", "cause": "spoiled"}, headers=as_admin)
    await validated(client, as_admin, {tomato: "10"})

    data = await summary(client, as_admin)

    assert (data["last_count"]["id"], data["since"]) == (complete["id"], complete["cut_at"])
    assert data["open_count"] == 1


async def test_exceeding_by_the_stretch_of_the_report(client, as_admin, db_session, tomato, onion):
    """Case 27: the complete count compares since the previous complete one: 3 kg declared against 3 kg
    that left is not larger; the stretch of the partial alone (2.5 kg against 1 kg) would be. The loss
    explained by the partial reads the partial's stretch (0.5 kg against 2 kg)."""
    first = await validated(client, as_admin, {tomato: "10", onion: "10"})
    await move_back(db_session, first, 6, closing=today() - timedelta(days=6))
    await client.post(LOSSES_URL, json={"item_id": str(tomato.id), "quantity": "0.5", "unit": "kg", "cause": "spoiled",
                                        "occurred_at": (datetime.now(UTC) - timedelta(days=5)).isoformat()}, headers=as_admin)  # fmt: skip
    partial = await validated(client, as_admin, {tomato: "8"})
    await move_back(db_session, partial, 3, closing=today() - timedelta(days=3))
    await client.post(LOSSES_URL, json={"item_id": str(tomato.id), "quantity": "2.5", "unit": "kg", "cause": "spoiled"}, headers=as_admin)
    await validated(client, as_admin, {tomato: "7", onion: "10"})

    data = await summary(client, as_admin)
    rows = (await client.get(f"{STOCK_COUNT_URL}/declared-losses", headers=as_admin)).json()["data"]

    assert data["exceeding_count"] == 0
    assert [row["situation"] for row in rows] == ["counted", "counted"]


async def test_only_partial_counts(client, as_admin, tomato, onion):
    """Case 28."""
    await validated(client, as_admin, {tomato: "10"})

    data = await summary(client, as_admin)

    assert (data["since"], data["last_count"], data["exceeding_count"]) == (None, None, 0)
