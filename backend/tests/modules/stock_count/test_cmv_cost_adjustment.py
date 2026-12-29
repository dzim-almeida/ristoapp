"""The cost adjustment out of the CMV of the cycle (Stock-Count 42 §10). The ledger is written by hand and
the closings are real; see `cycle_world.py`."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory.public import CycleLedgerTotal, ItemKind, LedgerTotal, MovementType
from src.modules.stock_count.services.cmv import ClosingInfo, Parts, build_cycles
from src.modules.stock_count.services.consumption import consumed_quantity, consumed_value
from tests.modules.stock_count.cycle_world import CMV_URL, at, close_at, cmv_of

pytestmark = pytest.mark.anyio

START = datetime(2026, 1, 1, tzinfo=UTC)
REASON = "Preço da nota digitado errado"


def _closings(count: int) -> list[ClosingInfo]:
    return [ClosingInfo(uuid.uuid4(), f"CT-{k:04d}", START + timedelta(days=7 * k), True, None, None) for k in range(count)]


def _row(segment: int, item: uuid.UUID, kind: MovementType, value: str) -> CycleLedgerTotal:
    return CycleLedgerTotal(segment=segment, item_id=item, movement_type=kind, value=Decimal(value))


def test_build_cycles_keeps_the_adjustment_out_of_the_parts():
    """Case 1: §1 example, pure."""
    item = uuid.uuid4()
    totals = [
        _row(0, item, MovementType.INITIAL_BALANCE, "4000.00"),
        _row(1, item, MovementType.COST_ADJUSTMENT, "-500.00"),
        _row(1, item, MovementType.COUNT_CONSUMPTION, "-700.00"),
    ]

    [cycle] = build_cycles(_closings(2), totals, {item: ItemKind.RAW})

    found = cycle.items[item]
    assert (found.opening, found.entries, found.cost_adjustments, found.closing) == (
        Decimal("4000.00"), 0, Decimal("-500.00"), Decimal("2800.00")
    )
    assert found.cmv == found.parts.total == Decimal("700.00")
    assert found.parts == Parts(raw_counted=Decimal("700.00"))
    assert (cycle.total, cycle.cost_adjustments_value) == (Decimal("700.00"), Decimal("-500.00"))


def test_an_adjustment_before_the_first_closing_is_in_the_opening():
    """Case 2."""
    item = uuid.uuid4()
    totals = [
        _row(0, item, MovementType.INITIAL_BALANCE, "4000.00"),
        _row(0, item, MovementType.COST_ADJUSTMENT, "-500.00"),
        _row(1, item, MovementType.COUNT_CONSUMPTION, "-700.00"),
    ]

    [cycle] = build_cycles(_closings(2), totals, {item: ItemKind.RAW})

    found = cycle.items[item]
    assert (found.opening, found.cost_adjustments, found.closing, found.cmv) == (
        Decimal("3500.00"), 0, Decimal("2800.00"), Decimal("700.00")
    )


@pytest.fixture
async def beef(make_item):
    return await make_item(name="Carne")


@pytest.fixture
async def cheese(make_item):
    return await make_item(name="Queijo")


async def _adjustment(add_movement, item, value: str, cost: str, n: int, hour: int = 12):
    return await add_movement(
        item, movement_type="cost_adjustment", quantity="0", input_quantity=Decimal(0), input_unit="kg",
        applied_factor=Decimal(1000), total_value=Decimal(value), unit_cost=Decimal(cost),
        average_cost_after=Decimal(cost), reason=REASON, effective_at=at(n, hour),
    )  # fmt: skip


@pytest.fixture
async def adjusted(client, as_admin, db_session, add_movement, beef, cheese):
    """§1: beef 100 kg at R$ 40; adjusted to R$ 35 on day 3; 20 kg counted out on day 5. Cheese 1 kg at
    R$ 60, adjusted to R$ 50: nothing else moves it. Closings on days 1 and 8."""
    await add_movement(
        beef, quantity="100000", total_value=Decimal("4000.00"), unit_cost=Decimal("0.04"),
        average_cost_after=Decimal("0.04"), effective_at=at(0),
    )  # fmt: skip
    await _adjustment(add_movement, beef, "-500.00", "0.035", 3)
    await add_movement(
        beef, movement_type="count_consumption", quantity="-20000", total_value=Decimal("-700.00"),
        unit_cost=Decimal("0.035"), average_cost_after=Decimal("0.035"), effective_at=at(5),
        origin="stock_count", reference_id=uuid.uuid4(), reference_code="CT-9999",
    )  # fmt: skip
    await add_movement(
        cheese, quantity="1000", total_value=Decimal("60.00"), unit_cost=Decimal("0.06"),
        average_cost_after=Decimal("0.06"), effective_at=at(0),
    )  # fmt: skip
    await _adjustment(add_movement, cheese, "-10.00", "0.05", 4)
    items = {"Carne": beef, "Queijo": cheese}
    await close_at(client, as_admin, db_session, items, 1)
    return await close_at(client, as_admin, db_session, items, 8)


async def test_the_cycle_shows_the_adjustment_out_of_the_cmv(client, as_admin, adjusted):
    """Case 3."""
    [cycle] = (await cmv_of(client, as_admin, 1, 8))["cycles"]

    figures = ("opening_value", "entries_value", "cost_adjustments_value", "closing_value")
    assert [Decimal(cycle[name]) for name in figures] == [Decimal("4060.00"), 0, Decimal("-510.00"), Decimal("2850.00")]
    assert (cycle["total"], cycle["parts"]["raw_counted"], Decimal(cycle["parts"]["others"])) == ("700.00", "700.00", 0)
    assert (cycle["stock_value"], cycle["stock_cmv_percent"], cycle["revisions"]) == ("3550.00", "19.7", [])
    assert Decimal(cycle["composition"]["unexplained"]) == Decimal(cycle["total"])


async def test_each_item_closes_its_account_with_the_adjustment(client, as_admin, adjusted):
    """Cases 4 and 5: the beef with its CMV; the cheese, only adjusted, with a zero CMV."""
    response = await client.get(f"{CMV_URL}/cycles/{adjusted['id']}", headers=as_admin)

    assert response.status_code == 200, response.text
    items = {item["name"]: item for item in response.json()["data"]["items"]}
    for item in items.values():
        assert Decimal(item["opening_value"]) + Decimal(item["entries_value"]) + Decimal(
            item["cost_adjustments_value"]
        ) - Decimal(item["closing_value"]) == Decimal(item["cmv"])
    assert (items["Carne"]["cost_adjustments_value"], items["Carne"]["cmv"]) == ("-500.00", "700.00")
    assert (items["Queijo"]["cost_adjustments_value"], items["Queijo"]["closing_value"], items["Queijo"]["cmv"]) == (
        "-10.00", "50.00", "0.00"
    )
    assert items["Queijo"]["negative"] is False


def test_the_consumption_leaves_the_adjustment_out():
    """Case 6."""
    item = uuid.uuid4()
    lines = [
        LedgerTotal(item_id=item, movement_type=MovementType.COST_ADJUSTMENT, reversal=False, quantity=Decimal(0), value=Decimal("-500.00")),
        LedgerTotal(item_id=item, movement_type=MovementType.COUNT_CONSUMPTION, reversal=False, quantity=Decimal(-20000), value=Decimal("-700.00")),
    ]  # fmt: skip

    assert (consumed_quantity(lines), consumed_value(lines)) == (Decimal(20000), Decimal("700.00"))
    assert consumed_quantity(lines, without_losses=True) == Decimal(20000)


async def test_a_compensated_reversal_stays_out_of_the_cmv(client, as_admin, db_session, add_movement, beef):
    """Transactions 25 · case 13: 10 kg at R$ 50, a purchase of R$ 700.00 typed twice, the cost set to
    R$ 45 and the purchase reversed. The kitchen used nothing: the CMV is zero."""
    await add_movement(
        beef, quantity="10000", total_value=Decimal("500.00"), unit_cost=Decimal("0.05"),
        average_cost_after=Decimal("0.05"), effective_at=at(0),
    )  # fmt: skip
    bought = await add_movement(
        beef, movement_type="purchase", quantity="10000", total_value=Decimal("700.00"), unit_cost=Decimal("0.07"),
        average_cost_after=Decimal("0.06"), effective_at=at(2),
    )  # fmt: skip
    await _adjustment(add_movement, beef, "-300.00", "0.045", 3)
    reversal = await add_movement(
        beef, movement_type="reversal", quantity="-10000", total_value=Decimal("-700.00"), unit_cost=Decimal("0.07"),
        average_cost_after=Decimal("0.045"), reversal_of_id=bought.id, reason=REASON, effective_at=at(2),
    )  # fmt: skip
    await add_movement(
        beef, movement_type="cost_adjustment", quantity="0", input_quantity=Decimal(0), input_unit="kg",
        applied_factor=Decimal(1000), total_value=Decimal("250.00"), unit_cost=Decimal("0.045"),
        average_cost_after=Decimal("0.045"), compensates_id=reversal.id, reason=REASON, effective_at=at(3),
    )  # fmt: skip
    await close_at(client, as_admin, db_session, {"Carne": beef}, 1)
    await close_at(client, as_admin, db_session, {"Carne": beef}, 8)

    [cycle] = (await cmv_of(client, as_admin, 1, 8))["cycles"]

    figures = ("opening_value", "entries_value", "cost_adjustments_value", "closing_value", "total")
    assert [Decimal(cycle[name]) for name in figures] == [500, 0, -50, 450, 0]
