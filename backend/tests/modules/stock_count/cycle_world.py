"""A ledger with dated lines and closings with moved cuts, for the tests of the CMV by cycle
(Stock-Count 30). The ledger is written by hand (`add_movement`, dated); the closings are real
(started, measured at the book balance, submitted and validated through the API) and then have
their cut moved, so a closing writes no count line: the lines of the cycle are the ones planned."""

import uuid
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select, update

from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.sales.database.model import SalePostingLine
from src.modules.stock_count.database.model import StockCountExecution, StockCountItem, StockCountRound
from src.modules.stock_count.services import cmv as cmv_service
from src.modules.stock_count.services import cycle_reads, report
from src.modules.stock_count.services.cmv import operational_day
from src.modules.stock_count.services.executions import reading
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, start_count, unit
from tests.modules.stock_count.test_closings_api import late_counts, start_closing
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, measured, validate

ZONE = ZoneInfo("America/Sao_Paulo")
TODAY = operational_day(datetime.now(UTC))
D0 = TODAY - timedelta(days=40)
CMV_URL = f"{STOCK_COUNT_URL}/cmv"


def switch_sales(monkeypatch, on: bool) -> None:
    """The comparison with the sales on or off, whatever the constant says (Stock-Count 70 §6.4): a test that
    depends on the sales always fixes it, so turning it on or back off breaks nothing."""
    for module in (cmv_service, cycle_reads, report, reading):
        monkeypatch.setattr(module, "SALES_COMPARISON_ENABLED", on)


def day(n: int):
    return D0 + timedelta(days=n)


def at(n: int, hour: int = 12) -> datetime:
    return datetime.combine(day(n), time(hour), tzinfo=ZONE)


COUNT_TYPES = {"count_consumption", "count_surplus"}


async def put(add_movement, item, kind: str, value: str, n: int, hour: int = 12, *, cost: str, reason: str = "Planejado"):
    """A ledger line of R$ `value` (signed) dated at day n; 1 kg moves with it, the cost does not change."""
    money = Decimal(value)
    fields = {
        "movement_type": kind, "quantity": "100000" if kind == "initial_balance" else "1000" if money > 0 else "-1000", "total_value": money,
        "unit_cost": Decimal(cost), "average_cost_after": Decimal(cost), "effective_at": at(n, hour),
    }  # fmt: skip
    if kind in COUNT_TYPES:
        fields |= {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-9999"}
    elif kind == "production_output":
        fields |= {"origin": "production", "reference_id": uuid.uuid4(), "reference_code": "OP-2026-001"}
    elif kind != "purchase" and kind != "initial_balance":
        fields["reason"] = reason
    return await add_movement(item, **fields)


async def book_kilos(db_session, item) -> str:
    grams = await db_session.scalar(
        select(StockMovement.balance_after)
        .where(StockMovement.item_id == item.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )
    return str((grams or Decimal(0)) / 1000)


async def move_cut(db_session, execution: dict, n: int, hour: int = 22) -> None:
    """The cut in the past, with what hangs from it: the start (so that "started after the cut" keeps
    its meaning), the markers of the rounds and the last count of each item counted."""
    execution_id, marked = uuid.UUID(execution["id"]), at(n, hour - 1)
    await db_session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id == execution_id)
        .values(cut_at=at(n, hour), started_at=at(n, hour - 2))
    )
    count_items = select(StockCountItem.id).where(StockCountItem.execution_id == execution_id)
    await db_session.execute(
        update(StockCountRound)
        .where(StockCountRound.count_item_id.in_(count_items), StockCountRound.marked_at.is_not(None))
        .values(marked_at=marked)
    )
    counted = select(StockCountItem.item_id).where(StockCountItem.execution_id == execution_id, StockCountItem.status == "counted")
    await db_session.execute(update(InventoryItem).where(InventoryItem.id.in_(counted)).values(last_counted_at=marked))


async def measure_book(client, headers, db_session, execution, rows, items, *, exclude=()) -> None:
    for row in rows:
        name = row["item"]["name"]
        if name in exclude:
            response = await client.post(
                f"{EXECUTIONS_URL}/{execution['id']}/items/{row['id']}/exclude",
                json={"version": row["version"], "reason": "Fora do estoque hoje"}, headers=headers,
            )  # fmt: skip
            assert response.status_code == 200, response.text
            continue
        await measured(client, headers, execution, row, unit(await book_kilos(db_session, items[name]), "kg"))


async def close_at(client, headers, db_session, items, n: int | None, *, exclude=()) -> dict:
    """A closing validated, the items measured at the book, its cut moved to day n (22:00)."""
    execution, rows = await start_closing(client, headers)
    await measure_book(client, headers, db_session, execution, rows, items, exclude=exclude)
    await submit(client, headers, execution)
    response = await validate(client, headers, execution)
    assert response.status_code == 200, response.text
    if n is not None:  # None: the cut stays where it is, now
        await move_cut(db_session, execution, n)
    return response.json()["data"]


async def late_at_book(client, headers, db_session, items, closing: dict, *names: str, minus: dict | None = None) -> dict:
    """The late count of the items asked (every item it lists must be among them), measured at the
    book (no line) less `minus[name]` kilos when given (a line of the count), validated."""
    response = await late_counts(client, headers, closing, start=True)
    assert response.status_code == 201, response.text
    late = response.json()["data"]
    listed = await client.get(f"{EXECUTIONS_URL}/{late['id']}/items", params={"page_size": 100}, headers=headers)
    rows = listed.json()["data"]
    assert sorted(row["item"]["name"] for row in rows) == sorted(names)
    for row in rows:
        name = row["item"]["name"]
        kilos = Decimal(await book_kilos(db_session, items[name])) - Decimal((minus or {}).get(name, 0))
        await measured(client, headers, late, row, unit(str(kilos), "kg"))
    await submit(client, headers, late)
    assert (await validate(client, headers, late)).status_code == 200
    return late


async def cmv(client, headers, first: int, last: int):
    return await client.get(CMV_URL, params={"start": day(first).isoformat(), "end": day(last).isoformat()}, headers=headers)


async def cmv_of(client, headers, first: int, last: int) -> dict:
    response = await cmv(client, headers, first, last)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def partial_at(client, headers, db_session, item, n: int, hour: int = 20) -> dict:
    """A partial count of one item, at the book, with its cut moved to day n."""
    execution, [row] = await start_count(client, headers, [item])
    await measured(client, headers, execution, row, unit(await book_kilos(db_session, item), "kg"))
    await submit(client, headers, execution)
    assert (await validate(client, headers, execution)).status_code == 200
    await move_cut(db_session, execution, n, hour)
    return execution


# --- the sales of the days of the world (Stock-Count 60) ------------------------------------------


async def sales_on(
    db_session, make_posting, first: int, last: int, revenue: str | None = "1000.00", *, covered: str | None = None,
    lines: dict | None = None, **columns,
):  # fmt: skip
    """A confirmed posting of the days [first, last] of the world: `revenue` None = a posting without value;
    `lines` {item: (quantity in the base unit, value in R$)}."""
    if revenue is not None:
        columns |= {"total_revenue": Decimal(revenue), "covered_revenue": Decimal(covered or revenue)}
    posting = await make_posting(period_start=day(first), period_end=day(last), **columns)
    for item, (quantity, value) in (lines or {}).items():
        db_session.add(
            SalePostingLine(
                company_id=posting.company_id, posting_id=posting.id, item_id=item.id, item_name=item.name,
                requested=Decimal(quantity), total_value=Decimal(value),
            )  # fmt: skip
        )
    await db_session.flush()
    return posting


async def confirm_sales_day(client, headers, closing: dict, n: int | None = None) -> None:
    """Confirm the last day of sales of a closing: day n, or the one the system suggests."""
    url = f"{EXECUTIONS_URL}/{closing['id']}"
    if n is None:
        suggested = (await client.get(url, headers=headers)).json()["data"]["sales_day"]["suggested"]
    else:
        suggested = day(n).isoformat()
    response = await client.patch(f"{url}/sales-day", json={"last_sales_day": suggested}, headers=headers)
    assert response.status_code == 200, response.text
