"""The loss of a raw item in the ledger (Inventory 39 §10, cases 01 to 12; count decisions 149, 159, 160)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select, update

from src.core.errors import AppError
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryItem, StockDeclaredLoss, StockMovement
from src.modules.inventory.public import (
    DeclareLossRequest,
    LossCause,
    LossLine,
    StockOrigin,
    StockReference,
    post_order_loss,
    register_declared_loss,
)
from tests.modules.inventory.conftest import ADMIN_PASSWORD, error

pytestmark = pytest.mark.anyio

JUSTIFICATION = "Caiu da bancada na hora do preparo"


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")  # 10 kg at R$ 8,00/kg
    return item


@pytest.fixture
def cook_ctx(cook_a, company_a):
    return SecurityContext(user_id=cook_a[0].id, company_id=company_a.id, role=CompanyRole.COOK, name="Cozinheiro A")


def body(item, quantity="2", unit="kg", cause="spoiled", justification=JUSTIFICATION, **extra) -> DeclareLossRequest:
    return DeclareLossRequest.model_validate(
        {"item_id": item.id, "quantity": quantity, "unit": unit, "cause": cause, "justification": justification, **extra}
    )


async def lines(session, item, movement_type="waste") -> list[StockMovement]:
    stmt = (
        select(StockMovement)
        .where(StockMovement.item_id == item.id, StockMovement.movement_type == movement_type)
        .order_by(StockMovement.entry_number)
    )
    return list(await session.scalars(stmt))


async def declare(session, ctx, item, **fields):
    return await register_declared_loss(session, ctx, body(item, **fields))


async def reverse(client, headers, movement_id, password=ADMIN_PASSWORD):
    return await client.post(
        f"/api/v1/inventory/movements/{movement_id}/reversal",
        json={"password": password, "reason": "Perda lançada por engano"},
        headers=headers,
    )


async def test_a_loss_writes_the_ledger(db_session, cook_ctx, tomato):
    """Case 01."""
    out = await declare(db_session, cook_ctx, tomato, cause="spoiled")

    [waste] = await lines(db_session, tomato)
    loss = await db_session.get(StockDeclaredLoss, out.id)
    assert (waste.quantity, waste.total_value, waste.reason, waste.notes) == (
        Decimal(-2000), Decimal("-16.00"), "Estragou", JUSTIFICATION,
    )  # fmt: skip
    assert abs(waste.effective_at - datetime.now(UTC)) < timedelta(minutes=1)
    assert (loss.movement_id, loss.lot_id, loss.notes, loss.quantity) == (waste.id, None, JUSTIFICATION, Decimal(2000))
    assert (out.movement_id, out.lot, out.quantity, out.unit, out.actor_name) == (waste.id, None, Decimal("2.000"), "kg", "Cozinheiro A")


@pytest.mark.parametrize("justification", ["x" * 9, None])
async def test_the_justification_is_required(tomato, justification):
    """Case 02."""
    fields = {"item_id": tomato.id, "quantity": "1", "unit": "kg", "cause": "other"}
    if justification is not None:
        fields["justification"] = justification

    with pytest.raises(ValidationError):
        DeclareLossRequest.model_validate(fields)


async def test_the_date_is_not_typed(tomato):
    """Case 03."""
    with pytest.raises(ValidationError):
        body(tomato, occurred_at=datetime.now(UTC).isoformat())


async def test_more_than_the_balance_is_refused_without_the_number(db_session, cook_ctx, tomato):
    """Case 04 (decision 122)."""
    with pytest.raises(AppError) as refused:
        await declare(db_session, cook_ctx, tomato, quantity="10.001")

    assert (refused.value.status_code, refused.value.code) == (409, "LOSS_EXCEEDS_STOCK")
    assert not any(char.isdigit() for char in refused.value.message)
    assert await lines(db_session, tomato) == []
    assert await db_session.scalar(select(func.count()).select_from(StockDeclaredLoss)) == 0


async def test_a_semi_prepared_item_goes_by_the_lot(db_session, cook_ctx, make_item):
    """Case 05."""
    sauce = await make_item(name="Molho", kind="semi_prepared")

    with pytest.raises(AppError) as refused:
        await declare(db_session, cook_ctx, sauce)

    assert (refused.value.status_code, refused.value.code) == (422, "LOSS_SEMI_BY_LOT")


async def test_an_inactive_item_with_balance_is_accepted(db_session, cook_ctx, make_item, with_cost):
    """Case 06 (decision 150)."""
    stopped = await make_item(name="Inativo", is_active=False)
    await with_cost(stopped, 5000, "0.01")

    await declare(db_session, cook_ctx, stopped, quantity="1")

    assert len(await lines(db_session, stopped)) == 1


async def test_the_admin_reverses_the_loss(client, db_session, cook_ctx, admin_password, tomato):
    """Case 07."""
    await declare(db_session, cook_ctx, tomato)
    [waste] = await lines(db_session, tomato)

    response = await reverse(client, admin_password["headers"], waste.id)

    assert response.status_code == 201, response.text
    [back] = await lines(db_session, tomato, "reversal")
    assert (back.quantity, back.total_value, back.balance_after, back.reversal_of_id) == (
        Decimal(2000), Decimal("16.00"), Decimal(10000), waste.id,
    )  # fmt: skip


async def test_the_reversal_after_a_count_is_dated_now(client, db_session, cook_ctx, admin_password, tomato):
    """Case 08 (decision 148)."""
    await declare(db_session, cook_ctx, tomato)
    [waste] = await lines(db_session, tomato)
    await db_session.execute(
        update(InventoryItem).where(InventoryItem.id == tomato.id).values(last_counted_at=datetime.now(UTC))
    )

    response = await reverse(client, admin_password["headers"], waste.id)

    assert response.status_code == 201, response.text
    [back] = await lines(db_session, tomato, "reversal")
    assert back.effective_at > waste.effective_at


REFERENCE = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-400")


async def test_an_order_loss_goes_up_to_the_balance(db_session, count_ctx, make_item, with_cost):
    """Case 09 (decision 158)."""
    tomato = await make_item(name="Tomate")
    await with_cost(tomato, 2000, "0.008")

    result = await post_order_loss(
        db_session, count_ctx, REFERENCE, [LossLine(tomato.id, Decimal(5000))],
        cause=LossCause.PREP_ERROR, justification="Ordem cancelada com perda",
    )  # fmt: skip

    [waste] = await lines(db_session, tomato)
    assert [(line.item_id, line.quantity) for line in result.written] == [(tomato.id, Decimal(2000))]
    assert [(line.item_id, line.quantity) for line in result.short] == [(tomato.id, Decimal(3000))]
    assert result.value == Decimal("16.00")
    assert (waste.quantity, waste.origin, waste.reference_code, waste.reason) == (
        Decimal(-2000), "production", "OP-2026-400", "Erro de preparo",
    )  # fmt: skip


async def test_an_order_loss_without_balance_writes_nothing(db_session, count_ctx, make_item):
    """Case 10."""
    empty = await make_item(name="Sem saldo")

    result = await post_order_loss(
        db_session, count_ctx, REFERENCE, [LossLine(empty.id, Decimal(1000))],
        cause=LossCause.OTHER, justification="Ordem cancelada com perda",
    )  # fmt: skip

    assert result.written == [] and [line.quantity for line in result.short] == [Decimal(1000)]
    assert result.value == Decimal(0)
    assert await lines(db_session, empty) == []


async def test_a_production_waste_line_is_not_reversible(client, db_session, admin_password, tomato, add_movement):
    """Case 11."""
    waste = await add_movement(
        tomato, movement_type="waste", quantity="-1000", total_value=Decimal("-8.00"), unit_cost=Decimal("0.008"),
        origin="production", reference_id=uuid.uuid4(), reference_code="OP-2026-401",
    )  # fmt: skip

    response = await reverse(client, admin_password["headers"], waste.id)

    assert (response.status_code, error(response)["code"]) == (409, "PRODUCTION_MOVEMENT_NOT_REVERSIBLE")


async def test_an_item_of_another_company(db_session, company_b, admin_b, tomato):
    """Case 12."""
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    with pytest.raises(AppError) as refused:
        await declare(db_session, other, tomato, quantity="1")

    assert (refused.value.status_code, refused.value.code) == (404, "ITEM_NOT_FOUND")
