"""Semi-prepared items used in other semi-prepared items (Production 27 §10)."""

import itertools
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import event, select

from src.modules.inventory.database.model import StockMovement
from src.modules.production.database.model import ProductionOrder, ProductionOrderItem
from src.modules.production.public import get_nested_semi_use
from src.modules.recipes.database.model import RecipeType
from tests.modules.inventory.conftest import replace_item  # noqa: F401
from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio

B0 = datetime(2026, 12, 10, 12, tzinfo=UTC)
B1 = datetime(2026, 12, 17, 12, tzinfo=UTC)
SECOND = timedelta(seconds=1)
SHAPES = {
    "pending": {"status": "pending"},
    "completed": {"status": "completed", "actual_base": D(1000), "actual_quantity": D(1), "real_cost": D(0)},
    "unused": {"status": "cancelled", "cancel_kind": "unused", "justification": "Mudança no cardápio"},
    "loss": {
        "status": "cancelled", "cancel_kind": "loss", "justification": "Caiu no chão", "loss_category": "dropped",
        "loss_cost": D(10),
    },
}  # fmt: skip


@contextmanager
def statements_of(db_session) -> Iterator[list[str]]:
    engine = db_session.sync_session.get_bind()
    statements: list[str] = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", record)


@pytest.fixture
def semi(make_item):
    async def factory(name: str, *args):
        return await make_item(*args, name=name, kind="semi_prepared")

    return factory


@pytest.fixture
def make_order(db_session, make_recipe, company_a, admin_a, admin_b):
    """An order straight in the database: `uses` = [(item, R$ written at the closing)]. Completed with the
    labels read, unless the test says otherwise."""
    recipes: dict = {}
    numbers = itertools.count(1)

    async def factory(uses, *, at: datetime | None, shape: str = "completed", labels_read=True, company=None):
        company = company or company_a
        if company.id not in recipes:
            recipes[company.id] = await make_recipe("Molho da casa", recipe_type=RecipeType.SUB_RECIPE, company=company)
        recipe = recipes[company.id]
        order = ProductionOrder(
            company_id=company.id, created_by=(admin_a if company.id == company_a.id else admin_b)[0].id, code_year=2026,
            code_number=next(numbers), created_by_name="Admin", recipe_id=recipe.id, recipe_code="REC-001", recipe_name=recipe.name,
            recipe_normalized_name="molho da casa", category_name="Bases", output_item_id=recipe.inventory_item_id, unit="kg",
            recipe_yield_quantity=D(1), recipe_yield_base=D(1000), planned_quantity=D(1), planned_base=D(1000), closed_at=at,
            labels_read_confirmed=labels_read if shape == "completed" else None, **SHAPES[shape],
        )  # fmt: skip
        db_session.add(order)
        await db_session.flush()
        for position, (item, value) in enumerate(uses):
            db_session.add(
                ProductionOrderItem(
                    company_id=company.id, order_id=order.id, item_id=item.id, position=position, required_base=D(100),
                    posted_total_value=D(value) if value is not None else None,
                )  # fmt: skip
            )
        await db_session.flush()
        return order

    return factory


async def read(db_session, ctx, *breaks) -> list[tuple]:
    rows = await get_nested_semi_use(db_session, ctx, breaks=breaks)
    return sorted(((row.segment, row.item_id, row.value) for row in rows), key=str)


def table(*rows) -> list[tuple]:
    return sorted(((segment, item.id, D(value)) for segment, item, value in rows), key=str)


async def _complete(client, headers, order_id: str, quantity: str) -> dict:
    body = {"actual_quantity": quantity, "labels_read": True}
    response = await client.post(f"{ORDERS_URL}/{order_id}/completion", json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_the_stock_inside_a_sauce(
    client, as_admin, db_session, ctx, make_item, with_cost, make_lot, make_recipe, open_order
):
    """Case 01: the example of §6.4, through the routes: R$ 40.00 of stock and R$ 60.00 of raw items."""
    stock = await make_item(name="Caldo", kind="semi_prepared")
    await make_lot(stock, code="OP-2026-050", quantity=5000, cost="0.04")
    tomato = await make_item(name="Tomate")
    await with_cost(tomato, 50000, "0.02")
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock, 1000), (tomato, 3000)])

    order = await open_order(sauce, "2.5")
    await _complete(client, as_admin, order["id"], "2.5")

    assert await read(db_session, ctx, datetime.now(UTC)) == table((0, stock, "40.00"))


async def test_the_completions_around_the_breaks(db_session, ctx, semi, make_order):
    """Case 02: the start of a segment is out of it and the end is in."""
    stock = await semi("Caldo")
    for value, at in (("1", B0 - SECOND), ("2", B0), ("4", B0 + SECOND), ("8", B1), ("16", B1 + SECOND)):
        await make_order([(stock, value)], at=at)

    assert await read(db_session, ctx, B0, B1) == table((0, stock, 3), (1, stock, 12))


async def test_the_orders_of_a_segment_add_up_by_item(db_session, ctx, semi, make_item, make_order):
    """Case 03."""
    stock, base, tomato = await semi("Caldo"), await semi("Fundo"), await make_item(name="Tomate")
    await make_order([(stock, "10.10"), (tomato, "99")], at=B0)
    await make_order([(stock, "5.25")], at=B0 - SECOND)
    await make_order([(base, "7")], at=B0)

    assert await read(db_session, ctx, B0) == table((0, stock, "15.35"), (0, base, 7))


async def test_three_levels_count_each_one_once(
    client, as_admin, db_session, ctx, make_item, with_cost, make_lot, make_recipe, open_order
):
    """Case 04: base, then stock, then sauce."""
    bone = await make_item(name="Osso")
    await with_cost(bone, 50000, "0.01")
    base = await make_item(name="Fundo", kind="semi_prepared")
    await make_lot(base, code="OP-2026-040", quantity=5000, cost="0.01")
    stock = await make_item(name="Caldo", kind="semi_prepared")
    await make_recipe("Fundo", recipe_type=RecipeType.SUB_RECIPE, item=base, lines=[(bone, 2500)])
    stock_recipe = await make_recipe(
        "Caldo", recipe_type=RecipeType.SUB_RECIPE, item=stock, lines=[(base, 1000), (bone, 1500)]
    )
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock, 500), (bone, 100)])

    for recipe in (stock_recipe, sauce):  # the stock enters at 25.00 / 2500 g = 0.01
        await _complete(client, as_admin, (await open_order(recipe, "2.5"))["id"], "2.5")

    assert await read(db_session, ctx, datetime.now(UTC)) == table((0, base, 10), (0, stock, 5))


@pytest.mark.parametrize(("shape", "at"), [("pending", None), ("unused", B0), ("loss", B0)])
async def test_only_completed_orders(db_session, ctx, semi, make_order, shape, at):
    """Case 05."""
    stock = await semi("Caldo")
    await make_order([(stock, "10")], at=at, shape=shape)
    await make_order([(stock, "3")], at=B0)

    assert await read(db_session, ctx, B0) == table((0, stock, 3))


async def test_orders_without_the_label_check_are_out(db_session, ctx, semi, make_order):
    """Case 06: before Production 22 the item left the stock another way (§6.2)."""
    stock = await semi("Caldo")
    await make_order([(stock, "10")], at=B0, labels_read=None)
    await make_order([(stock, "3")], at=B0)

    assert await read(db_session, ctx, B0) == table((0, stock, 3))


async def test_an_item_without_cost_is_zero(client, as_admin, db_session, ctx, semi, make_recipe, open_order):
    """Case 07."""
    stock = await semi("Caldo")
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock, 1000)])

    await _complete(client, as_admin, (await open_order(sauce, "2.5"))["id"], "2.5")

    assert await read(db_session, ctx, datetime.now(UTC)) == table((0, stock, 0))


async def test_a_change_of_unit_of_a_raw_item_changes_nothing(
    db_session, ctx, semi, make_item, make_order, replace_item  # noqa: F811
):
    """Case 08."""
    stock, tomato = await semi("Caldo"), await make_item(name="Tomate")
    await make_order([(stock, "10"), (tomato, "20")], at=B0)
    before = await read(db_session, ctx, B0)

    await replace_item(tomato, "un", "1000", "5")

    assert await read(db_session, ctx, B0) == before == table((0, stock, 10))


async def test_another_company_is_out(db_session, ctx, semi, make_order, make_category, company_b):
    """Case 09."""
    mine = await semi("Caldo")
    other = await semi("Caldo", company_b, await make_category(company_b, name="Bases B"))
    await make_order([(mine, "3")], at=B0)
    await make_order([(other, "10")], at=B0, company=company_b)

    assert await read(db_session, ctx, B0) == table((0, mine, 3))


@pytest.mark.parametrize("breaks", [[], [B1, B0], [B0, B0], [datetime(2026, 12, 10, 12)]])  # noqa: DTZ001
async def test_invalid_breaks(db_session, ctx, breaks):
    """Case 10."""
    with pytest.raises(ValueError):
        await get_nested_semi_use(db_session, ctx, breaks=breaks)


async def test_the_number_of_queries_is_fixed(db_session, ctx, semi, make_order):
    """Case 11: 1 and 20 orders, each with an item of its own; nothing is locked."""
    sizes, made = [], 0
    for total in (1, 20):
        while made < total:
            await make_order([(await semi(f"Preparo {made}"), "1")], at=B0)
            made += 1
        with statements_of(db_session) as statements:
            assert len(await get_nested_semi_use(db_session, ctx, breaks=[B0])) == total
        assert not [sql for sql in statements if "FOR UPDATE" in sql or "FOR SHARE" in sql]
        sizes.append(len(statements))

    assert sizes[0] == sizes[1]


async def test_the_order_and_its_lot_have_one_instant(client, as_admin, db_session, kitchen, open_order):
    """Case 12: so both fall in the same cycle."""
    order = await open_order(kitchen["massa"], "1")
    await _complete(client, as_admin, order["id"], "1")

    closed_at = await db_session.scalar(select(ProductionOrder.closed_at).where(ProductionOrder.id == uuid.UUID(order["id"])))
    produced = await db_session.scalar(
        select(StockMovement.effective_at).where(
            StockMovement.reference_id == uuid.UUID(order["id"]), StockMovement.movement_type == "production_output"
        )
    )
    assert closed_at is not None and produced == closed_at
