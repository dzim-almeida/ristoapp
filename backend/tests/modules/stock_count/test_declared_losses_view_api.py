"""The declared losses seen by the count (Stock-Count 27 §10)."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import uuid
from decimal import Decimal

import pytest

from src.modules.inventory.database.model import StockDeclaredLoss
from src.modules.inventory.public import LossCause, LossLine, StockOrigin, StockReference, declare_losses
from src.modules.stock_count.constants import DEFAULT_TIMEZONE
from src.modules.stock_count.services import declared_losses as view
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error
from tests.modules.stock_count.test_reversal_api import counted, reverse

pytestmark = pytest.mark.anyio

URL = f"{STOCK_COUNT_URL}/declared-losses"


def ago(**delta) -> datetime:
    return datetime.now(UTC) - timedelta(**delta)


_ROWS: dict = {}


@pytest.fixture(autouse=True)
def _row_writer(db_session, cook_a, stockist_a, admin_a, as_cook, as_stockist, as_admin):
    """Since Inventory 39 the app no longer declares a loss with a past date: the rows this view reads
    (the ones that explain a window) are written straight into the database."""
    authors = {
        as_cook["Authorization"]: (cook_a[0], "Cozinheiro A"),
        as_stockist["Authorization"]: (stockist_a[0], "Estoquista A"),
        as_admin["Authorization"]: (admin_a[0], "Admin A"),
    }
    _ROWS.update(session=db_session, authors=authors)


async def declare(client, headers, item, quantity: str = "2", cause: str = "spoiled", **fields) -> dict:
    session = _ROWS["session"]
    author, name = _ROWS["authors"][headers["Authorization"]]
    when = datetime.fromisoformat(fields["occurred_at"]) if "occurred_at" in fields else datetime.now(UTC)
    loss = StockDeclaredLoss(
        company_id=item.company_id, created_by=author.id, item_id=item.id, quantity=Decimal(quantity) * 1000,
        input_quantity=Decimal(quantity), input_unit="kg", cause=cause, occurred_at=when, notes=fields.get("notes"),
        actor_name=name,
    )  # fmt: skip
    session.add(loss)
    await session.flush()
    return {"id": str(loss.id)}


async def cancel(loss_id: str) -> None:
    loss = await _ROWS["session"].get(StockDeclaredLoss, uuid.UUID(loss_id))
    loss.cancelled_at, loss.cancelled_by, loss.cancelled_by_name = datetime.now(UTC), loss.created_by, "Cozinheiro A"
    await _ROWS["session"].flush()


async def listed(client, headers, **params) -> list[dict]:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def summary(client, headers) -> dict:
    response = await client.get(f"{URL}/summary", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def by_notes(rows: list[dict]) -> dict[str, dict]:
    return {row["notes"]: row for row in rows}


@pytest.fixture
async def tomato(make_item, with_cost):
    """10 kg at R$ 20.00/kg."""
    item = await make_item(name="Tomate italiano")
    await with_cost(item, 10000, "0.02")
    return item


async def test_an_open_loss(client, as_admin, as_cook, tomato):
    """Case 01."""
    await counted(client, as_admin, tomato, "10")
    await declare(client, as_cook, tomato, notes="after")

    [row] = await listed(client, as_admin)

    assert (row["situation"], row["count"]) == ("open", None)


async def test_a_counted_loss(client, as_admin, as_cook, tomato):
    """Case 02: 3 kg left, 2 kg declared."""
    await declare(client, as_cook, tomato, occurred_at=ago(hours=1).isoformat())
    execution, _ = await counted(client, as_admin, tomato, "7")

    [row] = await listed(client, as_admin)

    assert (row["situation"], row["count"]) == ("counted", {"id": execution["id"], "code": execution["code"]})


async def test_between_two_counts(client, as_admin, as_cook, tomato, db_session):
    """Case 03: each loss in the window of its own count, from the previous one; what left: 5 kg,
    0.5 kg and 1.5 kg."""
    await declare(client, as_cook, tomato, "3", occurred_at=ago(hours=1).isoformat(), notes="before")
    first, _ = await counted(client, as_admin, tomato, "5")
    await declare(client, as_cook, tomato, "1", notes="between")
    second, _ = await counted(client, as_admin, tomato, "4.5")
    await declare(client, as_cook, tomato, "1", notes="after")
    third, _ = await counted(client, as_admin, tomato, "3")

    rows = by_notes(await listed(client, as_admin))

    assert (rows["before"]["count"]["code"], rows["before"]["situation"]) == (first["code"], "counted")
    assert (rows["between"]["count"]["code"], rows["between"]["situation"]) == (second["code"], "exceeds")
    assert (rows["after"]["count"]["code"], rows["after"]["situation"]) == (third["code"], "counted")


async def test_a_reversed_count(client, as_admin, as_cook, tomato, admin_password):  # noqa: F811
    """Case 04."""
    await declare(client, as_cook, tomato, "1", occurred_at=ago(hours=1).isoformat())
    execution, _ = await counted(client, as_admin, tomato, "8")
    assert (await reverse(client, admin_password["headers"], execution)).status_code == 200

    [row] = await listed(client, as_admin)
    assert (row["situation"], row["count"]) == ("open", None)

    again, _ = await counted(client, as_admin, tomato, "8")
    [row] = await listed(client, as_admin)
    assert (row["situation"], row["count"]["code"]) == ("counted", again["code"])


async def test_larger_than_what_left(client, as_admin, as_cook, tomato):
    """Case 05: 1 kg left, 2 kg declared in two losses."""
    await declare(client, as_cook, tomato, "1", occurred_at=ago(hours=2).isoformat(), notes="a")
    await declare(client, as_cook, tomato, "1", occurred_at=ago(hours=1).isoformat(), notes="b")
    await counted(client, as_admin, tomato, "9")

    rows = by_notes(await listed(client, as_admin))

    assert (rows["a"]["situation"], rows["b"]["situation"]) == ("exceeds", "exceeds")
    assert rows["a"]["count"] is not None


async def test_a_cancelled_loss(client, as_admin, as_cook, tomato):
    """Case 06."""
    loss = await declare(client, as_cook, tomato)
    await cancel(loss["id"])

    [row] = await listed(client, as_admin)

    assert (row["situation"], row["count"], row["cancelled_by_name"], row["can_edit"]) == (
        "cancelled", None, "Cozinheiro A", False,
    )  # fmt: skip
    assert row["cancelled_at"] is not None


async def test_the_filters(client, as_admin, as_cook, as_stockist, tomato, make_item, cook_a):
    """Case 07."""
    cheese = await make_item(name="Queijo muçarela")
    await declare(client, as_cook, tomato, cause="dropped", occurred_at=ago(days=2).isoformat(), notes="dropped")
    await declare(client, as_stockist, tomato, notes="stockist")
    await declare(client, as_cook, cheese, notes="cheese")

    assert [row["notes"] for row in await listed(client, as_admin, search="muça")] == ["cheese"]
    assert [row["notes"] for row in await listed(client, as_admin, cause="dropped")] == ["dropped"]
    assert sorted(row["notes"] for row in await listed(client, as_admin, actor_id=str(cook_a[0].id))) == ["cheese", "dropped"]
    period = {"occurred_from": ago(days=3).isoformat(), "occurred_to": ago(days=1).isoformat()}
    assert [row["notes"] for row in await listed(client, as_admin, **period)] == ["dropped"]
    assert [row["notes"] for row in await listed(client, as_admin, item_id=str(cheese.id))] == ["cheese"]

    inverted = await client.get(URL, params={"occurred_from": period["occurred_to"], "occurred_to": period["occurred_from"]}, headers=as_admin)
    long = await client.get(URL, params={"search": "x" * 121}, headers=as_admin)
    cause = await client.get(URL, params={"cause": "stolen"}, headers=as_admin)
    assert [(r.status_code, error(r)["code"]) for r in (inverted, long, cause)] == [(422, "VALIDATION_ERROR")] * 3


async def test_who_sees_values(client, as_admin, as_stockist, as_cook, tomato):
    """Case 08."""
    await declare(client, as_cook, tomato)

    [admin_row] = await listed(client, as_admin)
    [stockist_row] = await listed(client, as_stockist)

    assert admin_row["estimated_value"] == "40.00"
    assert "estimated_value" not in stockist_row
    assert set(admin_row) - set(stockist_row) == {"estimated_value"}
    assert admin_row["item"] == {"id": str(tomato.id), "name": "Tomate italiano", "unit": "kg", "category_name": "Secos"}
    assert (admin_row["from_device"], admin_row["reference"]) == (False, None)


async def test_the_order_reference(client, as_admin, db_session, count_ctx, tomato):
    """Case 08: the order cancelled with a loss."""
    order = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-0007")
    await declare_losses(
        db_session, count_ctx, order, [LossLine(tomato.id, Decimal(500))],
        cause=LossCause.PREP_ERROR, occurred_at=ago(minutes=5), notes=None,
    )  # fmt: skip
    await db_session.flush()

    [row] = await listed(client, as_admin)

    assert row["reference"] == {"id": str(order.id), "code": "OP-0007"}


async def test_the_summary_before_any_count(client, as_admin, as_cook, tomato):
    """Case 09."""
    await declare(client, as_cook, tomato)
    gone = await declare(client, as_cook, tomato)
    await cancel(gone["id"])

    data = await summary(client, as_admin)

    assert (data["since"], data["open_count"], data["open_items"], data["open_value"]) == (None, 1, 1, "40.00")
    assert (data["last_count"], data["exceeding_count"]) == (None, 0)


async def test_the_summary_after_a_count(client, as_admin, as_stockist, as_cook, tomato, make_item):
    """Case 10."""
    onion = await make_item(name="Cebola")
    await declare(client, as_cook, tomato, "1", occurred_at=ago(hours=1).isoformat())  # before the cut
    execution, _ = await counted(client, as_admin, tomato, "8")
    await declare(client, as_cook, tomato, "1")
    await declare(client, as_cook, onion, "1")
    gone = await declare(client, as_cook, onion, "1")
    await cancel(gone["id"])

    admin = await summary(client, as_admin)
    stockist = await summary(client, as_stockist)

    assert admin["since"] is not None
    assert (admin["open_count"], admin["open_items"], admin["open_value"]) == (2, 2, "20.00")
    assert admin["last_count"] == {"id": execution["id"], "code": execution["code"]}
    assert "open_value" not in stockist and stockist["open_count"] == 2


async def test_the_most_common_cause(client, as_admin, as_cook, tomato):
    """Case 11: a tie goes to the first cause of the list; the first one of the list, less frequent, loses."""
    await declare(client, as_cook, tomato, cause="spoiled")
    await declare(client, as_cook, tomato, cause="other")
    await declare(client, as_cook, tomato, cause="dropped")
    await declare(client, as_cook, tomato, cause="other")
    await declare(client, as_cook, tomato, cause="dropped")

    data = await summary(client, as_admin)

    assert data["top_cause"] == "dropped"
    assert data["month"] == datetime.now(ZoneInfo(DEFAULT_TIMEZONE)).strftime("%Y-%m")


async def test_items_larger_than_what_left(client, as_admin, as_cook, tomato, make_item, with_cost):
    """Case 12: the tomato, counted twice, lost 2 kg and only 1 kg left; the onion lost less than what left."""
    onion = await make_item(name="Cebola")
    await with_cost(onion, 10000, "0.01")
    await counted(client, as_admin, tomato, "10")
    await declare(client, as_cook, tomato, "2")
    await declare(client, as_cook, onion, "1", occurred_at=ago(hours=1).isoformat())
    await counted(client, as_admin, onion, "5")
    await counted(client, as_admin, tomato, "9")

    data = await summary(client, as_admin)

    assert data["exceeding_count"] == 1


async def test_the_actors(client, as_admin, as_cook, as_stockist, tomato, cook_a, stockist_a):
    """Case 13."""
    await declare(client, as_stockist, tomato)
    await declare(client, as_cook, tomato)

    data = await summary(client, as_admin)

    assert data["actors"] == [
        {"id": str(cook_a[0].id), "name": "Cozinheiro A"}, {"id": str(stockist_a[0].id), "name": "Estoquista A"},
    ]  # fmt: skip


async def test_the_cook(client, as_cook):
    """Case 14."""
    for url in (URL, f"{URL}/summary"):
        response = await client.get(url, headers=as_cook)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_isolation(client, as_admin, as_cook, as_admin_b, tomato, make_item, company_b):
    """Case 15."""
    await declare(client, as_cook, tomato, occurred_at=ago(hours=1).isoformat())
    await counted(client, as_admin, tomato, "8")

    assert await listed(client, as_admin_b) == []
    data = await summary(client, as_admin_b)
    assert (data["open_count"], data["open_value"], data["last_count"], data["actors"]) == (0, "0.00", None, [])


async def test_a_page_with_two_counts(client, as_admin, as_cook, tomato, make_item, with_cost, monkeypatch):
    """Case 16: one call per count."""
    onion = await make_item(name="Cebola")
    await with_cost(onion, 10000, "0.01")
    await declare(client, as_cook, tomato, "1", occurred_at=ago(hours=1).isoformat(), notes="tomato")
    await declare(client, as_cook, onion, "4", occurred_at=ago(hours=1).isoformat(), notes="onion")
    await counted(client, as_admin, tomato, "8")
    await counted(client, as_admin, onion, "9")
    calls = []
    original = view.consumption_and_losses

    async def spy(session, ctx, windows):
        calls.append(set(windows))
        return await original(session, ctx, windows)

    monkeypatch.setattr(view, "consumption_and_losses", spy)

    rows = by_notes(await listed(client, as_admin))

    assert (rows["tomato"]["situation"], rows["onion"]["situation"]) == ("counted", "exceeds")
    assert rows["tomato"]["count"]["code"] != rows["onion"]["count"]["code"]
    assert sorted(calls, key=lambda ids: str(next(iter(ids)))) == sorted([{tomato.id}, {onion.id}], key=lambda ids: str(next(iter(ids))))
