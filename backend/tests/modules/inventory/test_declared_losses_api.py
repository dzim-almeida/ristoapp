"""Declared losses (Inventory 29 §10, cases 07 to 17)."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, func, select, update

from src.main import app
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryItem, StockDeclaredLoss, StockMovement
from src.modules.inventory.public import (
    InventoryContractError,
    LossCause,
    LossLine,
    LossWindow,
    StockOrigin,
    StockReference,
    declare_losses,
    get_declared_losses,
)
from tests.modules.inventory.conftest import error
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/declared-losses"


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    return item


def ago(**delta) -> datetime:
    return datetime.now(UTC) - timedelta(**delta)


def declare(client, headers, item, quantity: str = "0.5", unit: str = "kg", cause: str = "spoiled", **fields):
    body = {"item_id": str(item.id), "quantity": quantity, "unit": unit, "cause": cause}
    return client.post(URL, json=body | fields, headers=headers)


async def declared(client, headers, item, **fields) -> dict:
    response = await declare(client, headers, item, **fields)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def count_item(session, item, when: datetime) -> None:
    await session.execute(update(InventoryItem).where(InventoryItem.id == item.id).values(last_counted_at=when))
    await session.refresh(item)


async def test_every_role_declares(client, headers_of, tomato):
    """Case 07."""
    for role, name in (("admin", "Admin A"), ("stockist", "Estoquista A"), ("cook", "Cozinheiro A")):
        data = await declared(client, headers_of[role], tomato, notes="  Caiu no chão ", cause="dropped")
        assert (data["quantity"], data["unit"], data["cause"], data["notes"], data["actor_name"], data["can_edit"]) == (
            "0.500", "kg", "dropped", "Caiu no chão", name, True,
        )  # fmt: skip
        assert data["item"] == {"id": str(tomato.id), "name": "Tomate", "unit": "kg"}
        assert set(data) == {
            "id", "item", "quantity", "unit", "cause", "occurred_at", "notes", "actor_id", "actor_name", "reference",
            "created_at", "can_edit",
        }  # fmt: skip
    assert (await declare(client, {}, tomato)).status_code == 401


async def test_what_can_be_declared(client, as_cook, db_session, tomato, make_item):
    """Case 07."""
    stopped = await make_item(name="Inativo", is_active=False)
    sauce = await make_item(name="Molho", kind="semi_prepared")
    responses = [
        await declare(client, as_cook, sauce),
        await declare(client, as_cook, tomato, unit="ml"),
        await declare(client, as_cook, tomato, "0.5", "g"),
        await declare(client, as_cook, tomato, "0"),
        await declare(client, as_cook, tomato, cause="stolen"),
        await declare(client, as_cook, tomato, notes="x" * 501),
        await client.post(URL, json={"item_id": str(uuid.uuid4()), "quantity": "1", "unit": "kg", "cause": "other"}, headers=as_cook),
    ]

    assert (await declare(client, as_cook, stopped)).status_code == 201
    assert [(r.status_code, error(r)["code"]) for r in responses] == [
        (422, "DECLARED_LOSS_RAW_ONLY"), (422, "UNIT_NOT_ALLOWED"), (422, "DECLARED_LOSS_QUANTITY_INVALID"),
        (422, "VALIDATION_ERROR"), (422, "VALIDATION_ERROR"), (422, "VALIDATION_ERROR"), (404, "ITEM_NOT_FOUND"),
    ]  # fmt: skip
    assert await db_session.scalar(select(func.count()).select_from(StockDeclaredLoss)) == 1


async def test_it_only_explains(client, as_admin, db_session, tomato):
    """Case 08 (decision 105)."""
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    await declared(client, as_admin, tomato, quantity="20")  # more than the balance: it is not a write-off

    item = (await client.get(f"/api/v1/inventory/items/{tomato.id}", headers=as_admin)).json()["data"]
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before
    assert (item["stock"], item["average_cost"]) == ("10.000", "8.0000")


async def test_the_date(client, as_cook, tomato):
    """Case 09."""
    yesterday = ago(days=1)
    default = await declared(client, as_cook, tomato)
    given = await declared(client, as_cook, tomato, occurred_at=yesterday.isoformat())
    future = await declare(client, as_cook, tomato, occurred_at=(datetime.now(UTC) + timedelta(minutes=1)).isoformat())

    assert datetime.fromisoformat(default["occurred_at"]) > ago(minutes=1)
    assert datetime.fromisoformat(given["occurred_at"]) == yesterday
    assert (future.status_code, error(future)["code"], error(future)["field"]) == (422, "DECLARED_LOSS_IN_FUTURE", "occurred_at")


async def test_correcting_and_cancelling(client, as_admin, as_cook, as_stockist, db_session, tomato):
    """Case 10."""
    loss = await declared(client, as_cook, tomato, notes="Antes")
    url = f"{URL}/{loss['id']}"

    mine = await client.patch(url, json={"quantity": "300", "unit": "g", "cause": "other", "notes": None}, headers=as_cook)
    others = [await client.patch(url, json={"cause": "dropped"}, headers=as_stockist), await client.delete(url, headers=as_stockist)]
    admin = await client.patch(url, json={"cause": "prep_error"}, headers=as_admin)
    invalid = [
        await client.patch(url, json=body, headers=as_cook)
        for body in ({"quantity": "1"}, {"unit": "kg"}, {"cause": None}, {"occurred_at": None}, {"item_id": str(tomato.id)})
    ]
    cancelled = await client.delete(url, headers=as_cook)
    again = [await client.delete(url, headers=as_cook), await client.patch(url, json={"cause": "other"}, headers=as_admin)]

    assert (mine.status_code, mine.json()["data"]["quantity"], mine.json()["data"]["unit"], mine.json()["data"]["notes"]) == (200, "300.000", "g", None)
    assert [(r.status_code, error(r)["code"]) for r in others] == [(403, "DECLARED_LOSS_NOT_YOURS")] * 2
    assert admin.json()["data"]["cause"] == "prep_error" and admin.json()["data"]["actor_name"] == "Cozinheiro A"
    assert [(r.status_code, error(r)["code"]) for r in invalid] == [(422, "VALIDATION_ERROR")] * 5
    assert cancelled.status_code == 204
    assert [(r.status_code, error(r)["code"]) for r in again] == [(404, "DECLARED_LOSS_NOT_FOUND")] * 2
    stored = await db_session.scalar(select(StockDeclaredLoss).execution_options(populate_existing=True))
    assert (stored.quantity, stored.cancelled_by_name) == (Decimal(300), "Cozinheiro A")


async def test_after_the_count(client, as_admin, as_cook, db_session, tomato):
    """Case 11 (decision 106): before the count and at its very instant are closed."""
    counted_at = ago(hours=2)
    old = await declared(client, as_cook, tomato, occurred_at=ago(hours=5).isoformat())
    same = await declared(client, as_cook, tomato, occurred_at=counted_at.isoformat())
    late = await declared(client, as_cook, tomato, occurred_at=ago(hours=1).isoformat())
    await count_item(db_session, tomato, counted_at)

    closed = [await client.patch(f"{URL}/{loss['id']}", json={"cause": "other"}, headers=as_cook) for loss in (old, same)]
    closed.append(await client.delete(f"{URL}/{old['id']}", headers=as_cook))
    opened = await client.patch(f"{URL}/{late['id']}", json={"cause": "other"}, headers=as_cook)
    by_admin = [
        await client.patch(f"{URL}/{old['id']}", json={"cause": "other"}, headers=as_admin),
        await client.delete(f"{URL}/{same['id']}", headers=as_admin),
    ]

    assert [(r.status_code, error(r)["code"]) for r in closed] == [(409, "DECLARED_LOSS_CLOSED")] * 3
    assert opened.status_code == 200
    assert [r.status_code for r in by_admin] == [200, 204]


async def test_dates_around_a_closed_window(client, as_admin, as_cook, db_session, tomato):
    """Case 12."""
    counted_at = ago(hours=2)
    late = await declared(client, as_cook, tomato)
    await count_item(db_session, tomato, counted_at)
    inside = ago(hours=3).isoformat()

    moved_in = await client.patch(f"{URL}/{late['id']}", json={"occurred_at": inside}, headers=as_cook)
    declared_in = await declare(client, as_cook, tomato, occurred_at=inside)
    by_admin = await declare(client, as_admin, tomato, occurred_at=inside)
    admins = by_admin.json()["data"]
    moved_out = await client.patch(f"{URL}/{admins['id']}", json={"occurred_at": ago(minutes=1).isoformat()}, headers=as_admin)

    assert [(r.status_code, error(r)["code"]) for r in (moved_in, declared_in)] == [(409, "DECLARED_LOSS_CLOSED")] * 2
    assert (by_admin.status_code, moved_out.status_code) == (201, 200)


async def test_the_list(client, as_admin, as_cook, as_stockist, db_session, db_engine, tomato, make_item, cook_a):
    """Case 13."""
    onion = await make_item(name="Cebola")
    first = await declared(client, as_cook, tomato, occurred_at=ago(days=3).isoformat())
    second = await declared(client, as_stockist, onion, occurred_at=ago(days=2).isoformat())
    third = await declared(client, as_cook, onion, occurred_at=ago(days=1).isoformat())
    gone = await declared(client, as_cook, tomato)
    await client.delete(f"{URL}/{gone['id']}", headers=as_cook)

    async def ids(**params):
        response = await client.get(URL, params=params, headers=as_admin)
        assert response.status_code == 200, response.text
        return [row["id"] for row in response.json()["data"]]

    assert await ids() == [third["id"], second["id"], first["id"]]
    assert await ids(item_id=str(onion.id)) == [third["id"], second["id"]]
    assert await ids(actor_id=str(cook_a[0].id)) == [third["id"], first["id"]]
    assert await ids(occurred_from=second["occurred_at"], occurred_to=third["occurred_at"]) == [second["id"]]
    assert await ids(page=2, page_size=2) == [first["id"]]
    bad = await client.get(URL, params={"occurred_from": second["occurred_at"], "occurred_to": second["occurred_at"]}, headers=as_admin)
    assert bad.status_code == 422
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await ids(page_size=1)
        few = len(statements)
        statements.clear()
        await ids()
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)
    assert len(statements) == few


async def test_who_sees_values(client, as_admin, as_stockist, as_cook, tomato, make_item):
    """Case 14 (decision 138)."""
    never = await make_item(name="Sem custo")
    await declared(client, as_cook, tomato, occurred_at=ago(hours=1).isoformat())
    await declared(client, as_cook, never, occurred_at=ago(hours=2).isoformat())

    admin = (await client.get(URL, headers=as_admin)).json()["data"]
    stockist = (await client.get(URL, headers=as_stockist)).json()["data"]
    cook = await client.get(URL, headers=as_cook)

    assert [row["estimated_value"] for row in admin] == ["4.00", None]
    assert all("estimated_value" not in row for row in stockist)
    assert [row["can_edit"] for row in stockist] == [False, False] and [row["can_edit"] for row in admin] == [True, True]
    assert cook.status_code == 403


async def test_isolation(client, as_admin, as_admin_b, tomato):
    """Case 15."""
    loss = await declared(client, as_admin, tomato)

    responses = [
        await declare(client, as_admin_b, tomato),
        await client.patch(f"{URL}/{loss['id']}", json={"cause": "other"}, headers=as_admin_b),
        await client.delete(f"{URL}/{loss['id']}", headers=as_admin_b),
    ]

    assert [r.status_code for r in responses] == [404, 404, 404]
    assert (await client.get(URL, headers=as_admin_b)).json()["data"] == []


async def test_the_contract(client, as_cook, db_session, count_ctx, tomato, make_item, admin_b, company_b, monkeypatch):
    """Case 16."""
    onion = await make_item(name="Cebola")
    sauce = await make_item(name="Molho", kind="semi_prepared")
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-400")
    start, end = ago(days=3), ago(days=1)
    inside = await declared(client, as_cook, tomato, occurred_at=end.isoformat())
    await declared(client, as_cook, tomato, occurred_at=start.isoformat())  # exclusive
    await declared(client, as_cook, tomato)  # after
    gone = await declared(client, as_cook, tomato, occurred_at=ago(days=2).isoformat())
    await client.delete(f"{URL}/{gone['id']}", headers=as_cook)

    async def refuse():
        raise AssertionError("the contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)
    await count_item(db_session, onion, datetime.now(UTC) + timedelta(hours=1))  # D2
    declared_count = await declare_losses(
        db_session, count_ctx, reference, [LossLine(tomato.id, Decimal(8000)), LossLine(onion.id, Decimal(500))],
        cause=LossCause.PREP_ERROR, occurred_at=ago(days=2), notes="Queimou", device_id=None,
    )  # fmt: skip
    windows = {tomato.id: LossWindow(start, end), onion.id: LossWindow(None, datetime.now(UTC)), sauce.id: LossWindow(None, end)}
    losses = await get_declared_losses(db_session, count_ctx, windows)

    assert declared_count == 2
    assert [(loss.quantity, loss.cause, loss.reference_code) for loss in losses[tomato.id]] == [
        (Decimal(8000), LossCause.PREP_ERROR, "OP-2026-400"), (Decimal(500), LossCause.SPOILED, None),
    ]  # fmt: skip
    assert losses[tomato.id][1].loss_id == uuid.UUID(inside["id"])
    assert [loss.quantity for loss in losses[onion.id]] == [Decimal(500)] and losses[sauce.id] == []
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    assert await get_declared_losses(db_session, other, windows) == {item: [] for item in windows}
    for line in (LossLine(sauce.id, Decimal(1)), LossLine(uuid.uuid4(), Decimal(1)), LossLine(tomato.id, Decimal(0))):
        with pytest.raises(InventoryContractError):
            await declare_losses(db_session, count_ctx, reference, [line], cause=LossCause.OTHER, occurred_at=ago(days=1), notes=None)
    with pytest.raises(InventoryContractError):
        await declare_losses(db_session, other, reference, [LossLine(tomato.id, Decimal(1))], cause=LossCause.OTHER, occurred_at=ago(days=1), notes=None)


async def test_the_loss_of_an_order_in_the_list(client, as_admin, db_session, count_ctx, tomato):
    """Case 16: the reference and the display unit."""
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-400")
    await declare_losses(
        db_session, count_ctx, reference, [LossLine(tomato.id, Decimal(8000))], cause=LossCause.OTHER, occurred_at=ago(days=1), notes=None
    )

    [row] = (await client.get(URL, headers=as_admin)).json()["data"]

    assert (row["reference"], row["quantity"], row["unit"]) == ({"id": str(reference.id), "code": "OP-2026-400"}, "8.000", "kg")


async def test_another_stockist_of_the_company(client, as_stockist, db_session, company_a, tomato):
    """Case 10: the same role is not the same person."""
    loss = await declared(client, as_stockist, tomato)
    user = (await create_member(db_session, company_a, name="Outro", role="stockist"))[0]

    response = await client.delete(f"{URL}/{loss['id']}", headers=bearer(user, company_a, "stockist"))

    assert error(response)["code"] == "DECLARED_LOSS_NOT_YOURS"


async def test_correcting_while_the_count_is_validated(committed_company, item_payload):
    """Case 17: the correction waits for the item and finds the window closed."""
    company = committed_company
    body = item_payload(category_id=str(company["category"].id), packages=[], initial_stock={"quantity": "10", "unit": "kg"}, initial_cost={"total_value": "100.00"})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        created = await http.post("/api/v1/inventory/items", json=body, headers=company["admin"])
        item_id = uuid.UUID(created.json()["data"]["id"])
        payload = {"item_id": str(item_id), "quantity": "1", "unit": "kg", "cause": "other"}
        loss = (await http.post(URL, json=payload, headers=company["cook"])).json()["data"]
        async with company["factory"]() as session:
            item = await session.scalar(select(InventoryItem).where(InventoryItem.id == item_id).with_for_update())
            task = asyncio.create_task(http.patch(f"{URL}/{loss['id']}", json={"cause": "spoiled"}, headers=company["cook"]))
            await asyncio.sleep(0.4)
            assert not task.done()
            item.last_counted_at = datetime.now(UTC)
            await session.commit()
        response = await asyncio.wait_for(task, timeout=15)

    assert (response.status_code, error(response)["code"]) == (409, "DECLARED_LOSS_CLOSED")


# --- the cost recorded on the declaration (Inventory 39) --------------------------------------


async def _values(client, headers) -> list[str | None]:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return [row["estimated_value"] for row in response.json()["data"]]


async def _new_cost(add_movement, item, cost: str) -> None:
    """A purchase that moves the average cost of the item to `cost` per base unit."""
    await add_movement(
        item, movement_type="purchase", quantity="1000", total_value=Decimal("1000") * Decimal(cost),
        unit_cost=Decimal(cost), average_cost_after=Decimal(cost),
    )  # fmt: skip


async def _unit_cost(db_session, loss_id: str) -> Decimal | None:
    return await db_session.scalar(select(StockDeclaredLoss.unit_cost).where(StockDeclaredLoss.id == uuid.UUID(loss_id)))


async def test_the_declaration_records_the_cost_of_now(client, as_admin, as_cook, db_session, tomato):
    """Inventory 39 · case 01."""
    loss = await declared(client, as_cook, tomato, quantity="2")

    assert await _unit_cost(db_session, loss["id"]) == Decimal("0.008")
    assert await _values(client, as_admin) == ["16.00"]


async def test_item_without_cost_records_none(client, as_admin, as_cook, db_session, make_item):
    """Inventory 39 · case 02."""
    loss = await declared(client, as_cook, await make_item(name="Sem custo"))

    assert await _unit_cost(db_session, loss["id"]) is None
    assert await _values(client, as_admin) == [None]


async def test_a_new_cost_does_not_change_an_old_loss(client, as_admin, as_cook, tomato, add_movement):
    """Inventory 39 · case 03."""
    await declared(client, as_cook, tomato, quantity="2")
    await _new_cost(add_movement, tomato, "0.02")

    assert await _values(client, as_admin) == ["16.00"]


@pytest.mark.parametrize(("quantity", "unit", "value"), [("3", "kg", "24.00"), ("500", "g", "4.00")])
async def test_correcting_the_quantity_keeps_the_cost(client, as_admin, tomato, add_movement, quantity, unit, value):
    """Inventory 39 · cases 04 and 05."""
    loss = await declared(client, as_admin, tomato, quantity="2")
    await _new_cost(add_movement, tomato, "0.02")

    response = await client.patch(f"{URL}/{loss['id']}", json={"quantity": quantity, "unit": unit}, headers=as_admin)

    assert response.status_code == 200, response.text
    assert await _values(client, as_admin) == [value]


async def test_correcting_the_cause_and_the_date_keep_the_cost(client, as_admin, db_session, tomato, add_movement):
    """Inventory 39 · case 06."""
    loss = await declared(client, as_admin, tomato, quantity="2")
    await _new_cost(add_movement, tomato, "0.02")

    body = {"cause": "other", "occurred_at": ago(days=1).isoformat()}
    assert (await client.patch(f"{URL}/{loss['id']}", json=body, headers=as_admin)).status_code == 200

    assert await _unit_cost(db_session, loss["id"]) == Decimal("0.008")


async def test_without_cost_stays_without_value(client, as_admin, as_cook, make_item, add_movement):
    """Inventory 39 · case 07."""
    never = await make_item(name="Sem custo")
    loss = await declared(client, as_cook, never)
    await _new_cost(add_movement, never, "0.02")
    await client.patch(f"{URL}/{loss['id']}", json={"quantity": "1", "unit": "kg"}, headers=as_admin)

    assert await _values(client, as_admin) == [None]


async def test_a_retroactive_declaration_records_the_cost_of_today(client, as_admin, db_session, make_item, add_movement):
    """Inventory 39 · case 08 (D1): the cost three days ago was another one."""
    rice = await make_item(name="Arroz")
    await add_movement(rice, quantity="1000", unit_cost=Decimal("0.004"), average_cost_after=Decimal("0.004"), effective_at=ago(days=5))
    await _new_cost(add_movement, rice, "0.006")

    loss = await declared(client, as_admin, rice, quantity="1", occurred_at=ago(days=3).isoformat())

    assert await _unit_cost(db_session, loss["id"]) == Decimal("0.006")


async def test_reads_never_ask_the_cost_of_now(client, as_admin, as_cook, db_session, count_ctx, tomato, monkeypatch):
    """Inventory 39 · case 09: the rows and the route give the same value without the markers."""
    from src.modules.inventory.database import repository
    from src.modules.inventory.public import LossRowFilters, list_declared_loss_rows

    await declared(client, as_cook, tomato, quantity="2")

    async def refuse(*args, **kwargs):
        raise AssertionError("the cost of now must not be read")

    monkeypatch.setattr(repository, "get_latest_markers", refuse)
    [row], _ = await list_declared_loss_rows(db_session, count_ctx, LossRowFilters())

    assert [str(row.estimated_value)] == await _values(client, as_admin) == ["16.00"]


async def test_cancelling_an_order_records_each_cost_in_one_read(db_session, count_ctx, tomato, make_item, with_cost, monkeypatch):
    """Inventory 39 · case 10."""
    from src.modules.inventory.database import repository

    onion = await make_item(name="Cebola")
    await with_cost(onion, 5000, "0.004")
    calls = []
    original = repository.get_latest_markers

    async def spy(*args, **kwargs):
        calls.append(1)
        return await original(*args, **kwargs)

    monkeypatch.setattr(repository, "get_latest_markers", spy)
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-401")
    await declare_losses(
        db_session, count_ctx, reference, [LossLine(tomato.id, Decimal(1000)), LossLine(onion.id, Decimal(500))],
        cause=LossCause.PREP_ERROR, occurred_at=ago(hours=1), notes=None,
    )  # fmt: skip

    costs = dict((await db_session.execute(select(StockDeclaredLoss.item_id, StockDeclaredLoss.unit_cost))).tuples().all())
    assert costs == {tomato.id: Decimal("0.008"), onion.id: Decimal("0.004")}
    assert len(calls) == 1


async def test_stockist_and_cook_still_see_no_value(client, as_stockist, as_cook, tomato):
    """Inventory 39 · case 11."""
    await declared(client, as_cook, tomato)

    stockist = (await client.get(URL, headers=as_stockist)).json()["data"]

    assert all("estimated_value" not in row for row in stockist)
    assert (await client.get(URL, headers=as_cook)).status_code == 403


def _migration():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[3] / "alembic" / "versions" / "7ae5f156f43e_inventory_add_declared_loss_unit_cost.py"
    spec = importlib.util.spec_from_file_location("inventory_declared_loss_unit_cost", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def test_the_backfill_takes_the_cost_of_the_moment_recorded(db_session, make_item, add_movement, admin_a, company_a):
    """Inventory 39 · case 12 (D3). The downgrade is checked by hand (it needs the user's yes)."""
    from sqlalchemy import text

    rice = await make_item(name="Arroz")
    early = await make_item(name="Feijão")
    day = datetime(2026, 11, 10, 12, tzinfo=UTC)
    await add_movement(rice, quantity="1000", unit_cost=Decimal("0.004"), average_cost_after=Decimal("0.004"), created_at=day)
    await add_movement(
        rice, movement_type="purchase", quantity="1000", unit_cost=Decimal("0.008"), average_cost_after=Decimal("0.006"),
        created_at=day + timedelta(days=2),
    )  # fmt: skip
    await add_movement(early, quantity="1000", unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"), created_at=day + timedelta(days=2))

    def loss(item, when):
        return StockDeclaredLoss(
            company_id=company_a.id, created_by=admin_a[0].id, item_id=item.id, quantity=Decimal(100),
            input_quantity=Decimal(100), input_unit="g", cause="spoiled", occurred_at=when, actor_name="Admin A",
            created_at=when,
        )  # fmt: skip

    between, before = loss(rice, day + timedelta(days=1)), loss(early, day + timedelta(days=1))
    db_session.add_all([between, before])
    await db_session.flush()

    await db_session.execute(text(_migration().BACKFILL))

    await db_session.refresh(between)
    await db_session.refresh(before)
    assert (between.unit_cost, before.unit_cost) == (Decimal("0.004"), None)
