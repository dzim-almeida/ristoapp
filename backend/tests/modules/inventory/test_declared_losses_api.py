"""The contract of the declared losses (Inventory 29 §10, case 16). The app routes, the edit by the
author and the cancellation left with Inventory 39: see test_losses_ledger.py, test_lot_losses.py and
test_cook_app_read_only.py."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import update

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryItem, StockDeclaredLoss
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

pytestmark = pytest.mark.anyio


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    return item


def ago(**delta) -> datetime:
    return datetime.now(UTC) - timedelta(**delta)


async def explained(session, item, occurred_at: datetime, *, cancelled: bool = False) -> StockDeclaredLoss:
    """A declared loss without a ledger line, as the ones before Inventory 39."""
    loss = StockDeclaredLoss(
        company_id=item.company_id, created_by=item.created_by, item_id=item.id, quantity=Decimal(500),
        input_quantity=Decimal("0.5"), input_unit="kg", cause="spoiled", occurred_at=occurred_at, actor_name="Cozinheiro A",
        cancelled_at=datetime.now(UTC) if cancelled else None, cancelled_by=item.created_by if cancelled else None,
        cancelled_by_name="Cozinheiro A" if cancelled else None,
    )  # fmt: skip
    session.add(loss)
    await session.flush()
    return loss


async def test_the_contract(db_session, count_ctx, tomato, make_item, admin_b, company_b, monkeypatch):
    """Case 16."""
    onion = await make_item(name="Cebola")
    sauce = await make_item(name="Molho", kind="semi_prepared")
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-400")
    start, end = ago(days=3), ago(days=1)
    inside = await explained(db_session, tomato, end)
    await explained(db_session, tomato, start)  # exclusive
    await explained(db_session, tomato, datetime.now(UTC))  # after
    await explained(db_session, tomato, ago(days=2), cancelled=True)

    async def refuse():
        raise AssertionError("the contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)
    await db_session.execute(
        update(InventoryItem).where(InventoryItem.id == onion.id).values(last_counted_at=datetime.now(UTC) + timedelta(hours=1))
    )  # D2: a window counted meanwhile does not refuse it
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
    assert losses[tomato.id][1].loss_id == inside.id
    assert [loss.quantity for loss in losses[onion.id]] == [Decimal(500)] and losses[sauce.id] == []
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    assert await get_declared_losses(db_session, other, windows) == {item: [] for item in windows}
    for line in (LossLine(sauce.id, Decimal(1)), LossLine(uuid.uuid4(), Decimal(1)), LossLine(tomato.id, Decimal(0))):
        with pytest.raises(InventoryContractError):
            await declare_losses(db_session, count_ctx, reference, [line], cause=LossCause.OTHER, occurred_at=ago(days=1), notes=None)
    with pytest.raises(InventoryContractError):
        await declare_losses(db_session, other, reference, [LossLine(tomato.id, Decimal(1))], cause=LossCause.OTHER, occurred_at=ago(days=1), notes=None)
