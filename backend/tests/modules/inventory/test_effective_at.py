"""The date of the fact of a ledger line (Inventory 28 §10, cases 01 to 06; count decision 130)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.schemas.lots import DiscardRequest
from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.inventory.public import InventoryContractError
from src.modules.inventory.services import ledger, lots
from tests.modules.inventory.conftest import ADMIN_PASSWORD, TO_UNITS

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


async def _lines(session, item_id) -> list[StockMovement]:
    return list(
        await session.scalars(
            select(StockMovement).where(StockMovement.item_id == uuid.UUID(str(item_id))).order_by(StockMovement.entry_number)
        )
    )


async def test_common_lines_happen_now(client, as_admin, db_session, created_item, make_item, make_lot, count_ctx):
    """Case 01: initial balance, Entrada and discard."""
    start = datetime.now(UTC) - timedelta(minutes=1)
    body = {"movement_type": "purchase", "quantity": "1", "unit": "kg", "cost": {"total_value": "10.00"}}
    response = await client.post(URL, json=body | {"item_id": created_item["id"]}, headers=as_admin)
    assert response.status_code == 201, response.text
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=1000, expires_in=-1)
    await lots.discard_lot(db_session, count_ctx, lot.id, DiscardRequest(justification="Validade vencida na câmara"))

    written = [*await _lines(db_session, created_item["id"]), (await _lines(db_session, sauce.id))[-1]]

    assert len(written) == 3
    assert all(start < line.effective_at <= datetime.now(UTC) for line in written)


async def test_a_reversal_takes_the_date_of_its_line(client, db_session, admin_password, make_item, with_cost, add_movement):
    """Case 03: the Entrada; the base unit change is below."""
    item = await make_item(name="Tomate")
    received = datetime.now(UTC) - timedelta(days=3)
    purchase = await add_movement(
        item, movement_type="purchase", quantity="1000", total_value=Decimal("8.00"), unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"), effective_at=received,
    )  # fmt: skip

    response = await client.post(
        f"{URL}/{purchase.id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Lançado no insumo errado"},
        headers=admin_password["headers"],
    )

    assert response.status_code == 201, response.text
    assert (await _lines(db_session, item.id))[-1].effective_at == received


async def test_a_base_unit_change_takes_the_date_of_the_balance(client, as_admin, db_session, created_item):
    """Case 03."""
    [initial] = await _lines(db_session, created_item["id"])

    response = await client.post(
        f"/api/v1/inventory/items/{created_item['id']}/base-unit-change", json=TO_UNITS, headers=as_admin
    )

    assert response.status_code == 200, response.text
    [_, reversal, again] = await _lines(db_session, created_item["id"])
    assert (reversal.movement_type, reversal.effective_at) == ("reversal", initial.effective_at)
    assert again.effective_at > initial.effective_at


def _movement(item, quantity: str, value: str, average: str, **fields) -> StockMovement:
    return StockMovement(
        item_id=item.id, movement_type="purchase", input_quantity=Decimal(quantity), input_unit="g", applied_factor=Decimal(1),
        quantity=Decimal(quantity), total_value=Decimal(value), unit_cost=Decimal(value) / Decimal(quantity),
        average_cost_after=Decimal(average), **fields,
    )  # fmt: skip


async def test_a_past_date_changes_nothing_else(db_session, count_ctx, make_item):
    """Case 04."""
    item = await make_item(name="Tomate")
    await ledger.append(db_session, count_ctx, _movement(item, "1000", "8.00", "0.008"))
    past = datetime.now(UTC) - timedelta(days=30)

    late = await ledger.append(db_session, count_ctx, _movement(item, "1000", "10.00", "0.009"), effective_at=past)
    last = await ledger.append(db_session, count_ctx, _movement(item, "1000", "9.00", "0.009"))

    assert late.effective_at == past
    assert (late.balance_after, last.balance_after) == (Decimal(2000), Decimal(3000))
    assert [line.id for line in await _lines(db_session, item.id)][1:] == [late.id, last.id]


@pytest.mark.parametrize("effective_at", [datetime.now(UTC) + timedelta(days=1), datetime(2026, 10, 1)])
async def test_future_and_naive_dates(db_session, count_ctx, make_item, effective_at):
    """Case 05."""
    item = await make_item(name="Tomate")

    with pytest.raises(InventoryContractError):
        await ledger.append(db_session, count_ctx, _movement(item, "1000", "8.00", "0.008"), effective_at=effective_at)


async def test_the_column(db_session, make_item, add_movement):
    """Case 06."""
    item = await make_item(name="Tomate")
    line = await add_movement(item)
    await db_session.refresh(line)
    assert line.effective_at is not None

    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            await db_session.execute(
                insert(StockMovement).values(
                    company_id=item.company_id, created_by=item.created_by, item_id=item.id, movement_type="purchase",
                    input_quantity=1, input_unit="g", applied_factor=1, quantity=1, actor_name="A", balance_after=1, effective_at=None,
                )  # fmt: skip
            )


async def test_an_order_is_one_instant(db_session, count_ctx, make_item, with_cost, make_conservation_mode):
    """Case 02: the lines of a completion carry the instant of its lot (Stock-Count 22: the Entrada
    of Inventory 31, the old closing is gone)."""
    from src.modules.inventory.public import EstimateLine, LotRequest, PortioningKind, StockOrigin, StockReference, post_production_output

    tomate = await make_item(name="Tomate")
    await with_cost(tomate, 5000, "0.008")
    scenario = {
        "molho": await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l"),
        "reference": StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-001"),
    }
    mode = await make_conservation_mode()
    produced_at = datetime.now(UTC) - timedelta(seconds=30)
    await post_production_output(
        db_session,
        count_ctx,
        scenario["reference"],
        output_item_id=scenario["molho"].id,
        output_quantity=Decimal(1000),
        estimate=[EstimateLine(item_id=tomate.id, quantity=Decimal(2000))],
        reason=None,
        lot=LotRequest(
            conservation_mode_id=mode.id, conservation_mode_name="Refrigerado", temperature_range="até 4 °C",
            shelf_life_hours=72, portioning=PortioningKind.WHOLE, portion_quantity=None, portion_count=None, produced_at=produced_at,
        ),
    )  # fmt: skip

    dates = set(
        await db_session.scalars(
            select(StockMovement.effective_at).where(StockMovement.reference_id == scenario["reference"].id)
        )
    )
    assert dates == {produced_at}
    assert await db_session.scalar(select(StockLot.produced_at).where(StockLot.reference_id == scenario["reference"].id)) == produced_at
