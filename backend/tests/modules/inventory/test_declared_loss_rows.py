"""The declared losses read by the losses tab (Inventory 35 §10). The rows are written straight into the
database with a date: since Inventory 39 a loss is dated now and written by `register_declared_loss`."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import (
    DeclaredLossRow,
    DeclareLossRequest,
    LossCause,
    LossRowFilters,
    list_declared_loss_actors,
    list_declared_loss_rows,
    register_declared_loss,
)
from src.modules.inventory.database.model import StockDeclaredLoss
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.units import factor_to_base, to_base

pytestmark = pytest.mark.anyio


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate italiano")
    await with_cost(item, 10000, "0.008")
    return item


def ago(**delta) -> datetime:
    return datetime.now(UTC) - timedelta(**delta)


_ACTORS = {"admin": "Admin A", "stockist": "Estoquista A", "cook": "Cozinheiro A", "admin_b": "Admin B"}


@pytest.fixture
def declared(db_session, admin_a, stockist_a, cook_a, admin_b):
    """A declared loss as a row, by role, with the date given; returns {"id", "occurred_at"}."""
    users = {"admin": admin_a[0], "stockist": stockist_a[0], "cook": cook_a[0], "admin_b": admin_b[0]}

    async def factory(role, item, *, quantity="0.5", unit="kg", cause="spoiled", occurred_at=None, notes=None) -> dict:
        when = datetime.fromisoformat(occurred_at) if occurred_at else datetime.now(UTC)
        loss = StockDeclaredLoss(
            company_id=item.company_id, created_by=users[role].id, item_id=item.id,
            quantity=to_base(Decimal(quantity), factor_to_base(Unit(unit))), input_quantity=Decimal(quantity),
            input_unit=unit, cause=cause, occurred_at=when, notes=notes, actor_name=_ACTORS[role],
        )  # fmt: skip
        db_session.add(loss)
        await db_session.flush()
        return {"id": str(loss.id), "occurred_at": when.isoformat()}

    return factory


@pytest.fixture
def cancel(db_session, admin_a):
    async def run(loss_id: str) -> None:
        loss = await db_session.get(StockDeclaredLoss, uuid.UUID(loss_id))
        loss.cancelled_at, loss.cancelled_by, loss.cancelled_by_name = datetime.now(UTC), admin_a[0].id, "Admin A"
        await db_session.flush()

    return run


@pytest.fixture
def stockist_ctx(stockist_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=stockist_a[0].id, company_id=company_a.id, role=CompanyRole.STOCKIST, name="Estoquista A")


async def rows(session, ctx, **filters) -> list[DeclaredLossRow]:
    found, _ = await list_declared_loss_rows(session, ctx, LossRowFilters(**filters))
    return found


async def test_newest_first(declared, as_cook, db_session, count_ctx, tomato):
    """Inventory 35 · case 01."""
    for days in (3, 1, 2):
        await declared("cook", tomato, occurred_at=ago(days=days).isoformat(), notes=f"d{days}")

    found, total = await list_declared_loss_rows(db_session, count_ctx, LossRowFilters())

    assert [row.notes for row in found] == ["d1", "d2", "d3"] and total == 3


async def test_cancelled_ones(declared, cancel, db_session, count_ctx, tomato):
    """Inventory 35 · case 02."""
    kept = await declared("cook", tomato)
    gone = await declared("cook", tomato, occurred_at=ago(days=1).isoformat())
    await cancel(gone["id"])

    without = await rows(db_session, count_ctx)
    found, total = await list_declared_loss_rows(db_session, count_ctx, LossRowFilters(include_cancelled=True))

    assert [str(row.loss_id) for row in without] == [kept["id"]]
    assert total == 2
    cancelled = next(row for row in found if str(row.loss_id) == gone["id"])
    assert (cancelled.cancelled_by_name, cancelled.can_edit) == ("Admin A", False)
    assert cancelled.cancelled_at is not None
    assert next(row for row in found if str(row.loss_id) == kept["id"]).cancelled_at is None


async def test_by_cause(declared, as_cook, db_session, count_ctx, tomato):
    """Inventory 35 · case 03."""
    await declared("cook", tomato, cause="dropped")
    await declared("cook", tomato, cause="spoiled")

    found = await rows(db_session, count_ctx, cause=LossCause.DROPPED)

    assert [row.cause for row in found] == [LossCause.DROPPED]


async def test_search_by_item_name(declared, as_cook, db_session, count_ctx, tomato, make_item):
    """Inventory 35 · case 04."""
    cheese = await make_item(name="Queijo muçarela")
    await declared("cook", tomato)
    await declared("cook", cheese)

    assert [row.item_name for row in await rows(db_session, count_ctx, search="MUÇA")] == ["Queijo muçarela"]
    assert [row.item_name for row in await rows(db_session, count_ctx, search="  ")] != []
    assert await rows(db_session, count_ctx, search="%") == []


async def test_item_actor_and_period(declared, as_cook, as_stockist, db_session, count_ctx, tomato, make_item, cook_a):
    """Inventory 35 · case 05."""
    onion = await make_item(name="Cebola")
    start, end = ago(days=3), ago(days=1)
    await declared("cook", tomato, occurred_at=start.isoformat(), notes="start")  # inclusive
    await declared("cook", tomato, occurred_at=end.isoformat(), notes="end")  # exclusive
    await declared("stockist", tomato, occurred_at=ago(days=2).isoformat(), notes="stockist")
    await declared("cook", onion, occurred_at=ago(days=2).isoformat(), notes="onion")

    found = await rows(db_session, count_ctx, item_id=tomato.id, actor_id=cook_a[0].id, occurred_from=start, occurred_to=end)

    assert [row.notes for row in found] == ["start"]


async def test_a_page(declared, as_cook, db_session, count_ctx, tomato):
    """Inventory 35 · case 06."""
    for days in (1, 2, 3, 4, 5):
        await declared("cook", tomato, occurred_at=ago(days=days).isoformat(), notes=f"d{days}")

    found, total = await list_declared_loss_rows(db_session, count_ctx, LossRowFilters(), offset=2, limit=2)

    assert [row.notes for row in found] == ["d3", "d4"] and total == 5


async def test_from_a_device(declared, as_cook, db_session, count_ctx, stockist_ctx, tomato):
    """Inventory 35 · case 07."""
    await declared("cook", tomato, notes="app")
    request = DeclareLossRequest(
        item_id=tomato.id, quantity="0.2", unit="kg", cause=LossCause.OTHER, justification="Caiu da bancada de inox"
    )
    await register_declared_loss(db_session, stockist_ctx, request, device_id=uuid.uuid4())

    found = {row.notes: row.from_device for row in await rows(db_session, count_ctx)}

    assert found == {"app": False, "Caiu da bancada de inox": True}


async def test_item_fields(declared, as_cook, db_session, count_ctx, make_item, make_category):
    """Inventory 35 · case 08."""
    dairy = await make_category(name="Laticínios")
    cream = await make_item(name="Creme de leite", category=dairy, base_unit="ml", unit="l")
    await declared("cook", cream, quantity="250", unit="ml")

    [row] = await rows(db_session, count_ctx)

    assert (row.item_name, row.category_name, row.item_unit, row.quantity, row.unit, row.base_quantity) == (
        "Creme de leite", "Laticínios", "l", Decimal("250.000"), "ml", Decimal(250),
    )  # fmt: skip


async def test_estimated_value(declared, as_cook, db_session, count_ctx, tomato, make_item):
    """Inventory 35 · case 09."""
    onion = await make_item(name="Cebola")
    await declared("cook", tomato, quantity="2")
    await declared("cook", onion, quantity="1")

    found = {row.item_name: row.estimated_value for row in await rows(db_session, count_ctx)}

    assert found == {"Tomate italiano": Decimal("16.00"), "Cebola": None}


async def test_nobody_edits_a_loss(declared, db_session, count_ctx, stockist_ctx, tomato):
    """Inventory 35 · case 10, revised by Inventory 39: the author no longer edits; only the admin
    undoes a loss, by reversal (count decision 160)."""
    await declared("stockist", tomato, occurred_at=ago(days=3).isoformat(), notes="closed")
    await declared("stockist", tomato, occurred_at=ago(hours=1).isoformat(), notes="open")

    assert {row.can_edit for row in await rows(db_session, stockist_ctx)} == {False}
    assert {row.can_edit for row in await rows(db_session, count_ctx)} == {False}


async def test_the_actors(declared, cancel, db_session, count_ctx, tomato, cook_a, stockist_a):
    """Inventory 35 · case 11."""
    await declared("stockist", tomato)
    gone = await declared("cook", tomato)
    await declared("cook", tomato)
    await cancel(gone["id"])

    actors = await list_declared_loss_actors(db_session, count_ctx)

    assert actors == [(cook_a[0].id, "Cozinheiro A"), (stockist_a[0].id, "Estoquista A")]


async def test_isolation(declared, as_cook, as_admin_b, db_session, count_ctx, tomato, make_item, company_b, admin_b):
    """Inventory 35 · case 12."""
    other_item = await make_item(company=company_b, name="Tomate B")
    await declared("cook", tomato)
    await declared("admin_b", other_item)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert [row.item_name for row in await rows(db_session, count_ctx)] == ["Tomate italiano"]
    assert [row.item_name for row in await rows(db_session, other)] == ["Tomate B"]
    assert [name for _, name in await list_declared_loss_actors(db_session, other)] == ["Admin B"]
    assert datetime.now(UTC) - timedelta(minutes=5) < (await rows(db_session, other))[0].created_at
