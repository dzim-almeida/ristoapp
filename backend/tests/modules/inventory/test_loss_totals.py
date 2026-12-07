"""The losses of a window by category, read from the ledger (Inventory 45 §10, cases 01 to 17).

The `waste` lines are written by hand with the shape each writing path of the count-and-label series
gives them (origin, reason and the declared loss linked by `movement_id`); the case 15 (the same
total as the cycle of the CMV) lives in the stock count tests, next to the closings it needs.
"""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory
from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from src.modules.inventory.public import LossCategory, LossCause, StockOrigin
from src.modules.inventory.services.loss_totals import classify_loss

pytestmark = pytest.mark.anyio

T0 = datetime(2026, 1, 1, 12, tzinfo=UTC)
EXPIRED = "Validade vencida"


def at(days: int) -> datetime:
    return T0 + timedelta(days=days)


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 1_000_000, "0.008")  # a balance to lose from
    return item


@pytest.fixture
def waste(db_session, add_movement):
    """A `waste` line of R$ `value` dated `when`, with the declared loss linked when a cause is given."""

    async def factory(
        item, value: str, when: datetime, *, origin=None, reason: str = "Estragou", cause: str | None = None, order: bool = False
    ) -> StockMovement:
        fields = {
            "movement_type": "waste", "quantity": "-2000", "total_value": -Decimal(value), "effective_at": when,
            "reason": reason, "unit_cost": Decimal("0.008"), "average_cost_after": Decimal("0.008"),
        }  # fmt: skip
        reference = {"origin": origin, "reference_id": uuid.uuid4(), "reference_code": "X-1"} if origin else {}
        line = await add_movement(item, **fields, **reference)
        if cause is not None:
            db_session.add(
                StockDeclaredLoss(
                    company_id=item.company_id, created_by=item.created_by, item_id=item.id, quantity=Decimal(2000),
                    input_quantity=Decimal(2), input_unit="kg", cause=cause, occurred_at=when, actor_name="Admin A",
                    movement_id=line.id,
                )  # fmt: skip
            )
            await db_session.flush()
        return line

    return factory


@pytest.fixture
def reverse(add_movement):
    """The reversal of a line: the opposite value, dated `when`, with the origin of the original."""

    async def factory(item, line: StockMovement, when: datetime) -> StockMovement:
        origin = {"origin": line.origin, "reference_id": line.reference_id, "reference_code": line.reference_code} if line.origin else {}
        return await add_movement(
            item, movement_type="reversal", reversal_of_id=line.id, quantity="2000", total_value=-line.total_value,
            effective_at=when, reason="Estorno", **origin,
        )  # fmt: skip

    return factory


async def totals(db_session, ctx, after: int, until: int):
    return await inventory.get_loss_totals(db_session, ctx, after=at(after), until=at(until))


def by_category(result) -> dict[LossCategory, tuple[Decimal, int, int]]:
    return {row.category: (row.value, row.lines, row.without_value_count) for row in result.by_category}


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"origin": "stock_count", "reason": "Descartada: pote", "cause": None}, LossCategory.COUNT_DISCARD),
        ({"origin": "stock_count", "reason": EXPIRED, "cause": None}, LossCategory.COUNT_DISCARD),
        ({"origin": "production", "reason": "Estragou", "cause": LossCause.SPOILED}, LossCategory.CANCELLED_ORDER),
        ({"origin": None, "reason": None, "cause": LossCause.SPOILED, "has_reference": True}, LossCategory.CANCELLED_ORDER),
        ({"origin": None, "reason": EXPIRED, "cause": None}, LossCategory.EXPIRED),
        ({"origin": None, "reason": "Estragou", "cause": LossCause.SPOILED}, LossCategory.SPOILED),
        ({"origin": None, "reason": "Queda ou quebra", "cause": LossCause.DROPPED}, LossCategory.DROPPED),
        ({"origin": None, "reason": "Contaminação", "cause": LossCause.CONTAMINATION}, LossCategory.OTHER),
        ({"origin": None, "reason": "Erro de preparo", "cause": LossCause.PREP_ERROR}, LossCategory.OTHER),
        ({"origin": None, "reason": "Outro", "cause": LossCause.OTHER}, LossCategory.OTHER),
        ({"origin": None, "reason": "Digitado", "cause": None}, LossCategory.OTHER),
    ],
)
def test_the_category_follows_the_rules_in_order(kwargs, expected):
    """Case 01."""
    assert classify_loss(**kwargs) == expected


async def test_a_loss_of_an_item(db_session, count_ctx, tomato, waste):
    """Case 02: 2 kg at R$ 8.00/kg is R$ 16.00 of Estragou."""
    await waste(tomato, "16.00", at(1), cause="spoiled")

    result = await totals(db_session, count_ctx, 0, 2)

    assert (result.total_value, result.without_value_count) == (Decimal("16.00"), 0)
    assert by_category(result) == {LossCategory.SPOILED: (Decimal("16.00"), 1, 0)}


async def test_a_loss_of_a_lot_by_drop(db_session, count_ctx, tomato, waste):
    """Case 03."""
    await waste(tomato, "5.00", at(1), reason="Queda ou quebra", cause="dropped")

    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.DROPPED: (Decimal("5.00"), 1, 0)}


async def test_the_other_causes_add_up(db_session, count_ctx, tomato, waste):
    """Case 04."""
    for value, cause in (("1.00", "contamination"), ("2.00", "prep_error"), ("4.00", "other")):
        await waste(tomato, value, at(1), cause=cause)

    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.OTHER: (Decimal("7.00"), 3, 0)}


async def test_an_expired_discard(db_session, count_ctx, tomato, waste):
    """Case 05."""
    await waste(tomato, "9.00", at(1), reason=EXPIRED)

    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.EXPIRED: (Decimal("9.00"), 1, 0)}


async def test_a_cancelled_order(db_session, count_ctx, tomato, waste):
    """Case 06: the order has a cause too, and the order wins."""
    await waste(tomato, "12.00", at(1), origin=StockOrigin.PRODUCTION, cause="spoiled")

    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.CANCELLED_ORDER: (Decimal("12.00"), 1, 0)}


async def test_a_count_discard_and_its_reversal(db_session, count_ctx, tomato, waste, reverse):
    """Case 07: reversing the count in the same window zeroes the category."""
    line = await waste(tomato, "6.00", at(1), origin=StockOrigin.STOCK_COUNT, reason="Descartada: pote")
    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.COUNT_DISCARD: (Decimal("6.00"), 1, 0)}
    await reverse(tomato, line, at(1))

    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.COUNT_DISCARD: (Decimal("0.00"), 1, 0)}


async def test_a_manual_loss(db_session, count_ctx, tomato, waste):
    """Case 08: no cause linked, a typed reason."""
    await waste(tomato, "3.00", at(1), reason="Caiu no chão")

    assert by_category(await totals(db_session, count_ctx, 0, 2)) == {LossCategory.OTHER: (Decimal("3.00"), 1, 0)}


async def test_a_reversal_in_the_same_window(db_session, count_ctx, tomato, waste, reverse):
    """Case 09: the category goes back to zero and the line is still counted."""
    line = await waste(tomato, "16.00", at(1), cause="spoiled")
    await reverse(tomato, line, at(1))

    result = await totals(db_session, count_ctx, 0, 2)

    assert by_category(result) == {LossCategory.SPOILED: (Decimal("0.00"), 1, 0)}
    assert result.total_value == Decimal("0.00")


async def test_a_reversal_in_the_next_window(db_session, count_ctx, tomato, waste, reverse):
    """Case 10: the first cycle keeps its value; the second one carries the negative."""
    line = await waste(tomato, "16.00", at(1), cause="spoiled")
    await reverse(tomato, line, at(12))

    first, second = await totals(db_session, count_ctx, 0, 10), await totals(db_session, count_ctx, 10, 20)

    assert by_category(first) == {LossCategory.SPOILED: (Decimal("16.00"), 1, 0)}
    assert by_category(second) == {LossCategory.SPOILED: (Decimal("-16.00"), 0, 0)}
    assert second.total_value == Decimal("-16.00")


async def test_the_edges_of_the_window(db_session, count_ctx, tomato, waste):
    """Case 11: (after, until]."""
    await waste(tomato, "1.00", at(0), cause="spoiled")  # == after: out
    await waste(tomato, "2.00", at(10), cause="spoiled")  # == until: in

    assert (await totals(db_session, count_ctx, 0, 10)).total_value == Decimal("2.00")


async def old_loss(db_session, item, when, *, cause="spoiled", cancelled=False, reference=False) -> StockDeclaredLoss:
    loss = StockDeclaredLoss(
        company_id=item.company_id, created_by=item.created_by, item_id=item.id, quantity=Decimal(500), input_quantity=Decimal("0.5"),
        input_unit="kg", cause=cause, occurred_at=when, actor_name="Cozinheiro A",
        cancelled_at=when if cancelled else None, cancelled_by=item.created_by if cancelled else None,
        cancelled_by_name="Cozinheiro A" if cancelled else None,
        reference_id=uuid.uuid4() if reference else None, reference_code="OP-2026-1" if reference else None,
    )  # fmt: skip
    db_session.add(loss)
    await db_session.flush()
    return loss


async def test_an_old_loss_without_a_line_has_no_value(db_session, count_ctx, tomato, waste):
    """Case 12: counted apart, no value; a cancelled one does not count."""
    await old_loss(db_session, tomato, at(1))
    await old_loss(db_session, tomato, at(1), cancelled=True)
    await waste(tomato, "4.00", at(1), cause="spoiled")

    result = await totals(db_session, count_ctx, 0, 2)

    assert result.without_value_count == 1
    assert by_category(result) == {LossCategory.SPOILED: (Decimal("4.00"), 1, 1)}
    assert result.total_value == Decimal("4.00")


async def test_an_old_cancelled_order_loss(db_session, count_ctx, tomato):
    """Case 13."""
    await old_loss(db_session, tomato, at(1), reference=True)

    result = await totals(db_session, count_ctx, 0, 2)

    assert by_category(result) == {LossCategory.CANCELLED_ORDER: (Decimal("0.00"), 0, 1)}
    assert (result.total_value, result.without_value_count) == (Decimal("0.00"), 1)


async def test_the_categories_come_by_value_then_enum_order(db_session, count_ctx, tomato, waste):
    """Case 14: only the categories with something, the highest value first."""
    await waste(tomato, "10.00", at(1), reason=EXPIRED)
    await waste(tomato, "20.00", at(1), reason="Queda ou quebra", cause="dropped")
    await waste(tomato, "20.00", at(1), cause="spoiled")

    result = await totals(db_session, count_ctx, 0, 2)

    assert [row.category for row in result.by_category] == [LossCategory.SPOILED, LossCategory.DROPPED, LossCategory.EXPIRED]


async def test_an_empty_or_naive_window(db_session, count_ctx, tomato, waste):
    """Case 16: nothing to ask for zeros, a window without a time zone is a programming error."""
    await waste(tomato, "5.00", at(1), cause="spoiled")

    empty = await totals(db_session, count_ctx, 2, 2)

    assert (empty.total_value, empty.without_value_count, empty.by_category) == (Decimal("0.00"), 0, [])
    with pytest.raises(ValueError):
        await inventory.get_loss_totals(db_session, count_ctx, after=datetime(2026, 1, 1), until=at(5))


async def test_another_company_stays_out_and_two_queries_are_enough(db_session, db_engine, count_ctx, tomato, waste, admin_b, company_b):
    """Case 17."""
    await waste(tomato, "5.00", at(1), cause="spoiled")
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        mine = await totals(db_session, count_ctx, 0, 2)
        count_mine = len(statements)
        theirs = await totals(db_session, other, 0, 2)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert mine.total_value == Decimal("5.00")
    assert (theirs.total_value, theirs.by_category) == (Decimal("0.00"), [])
    assert count_mine == 2
