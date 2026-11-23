"""The whole sale posting reversed through the public contract (Transactions 18 §10, cases 01 to 12)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLot, StockLotAllocation, StockMovement, StockSeparation
from src.modules.inventory.public import (
    InventoryContractError,
    SaleConsumptionRequest,
    SaleReversalConflictError,
    StockOrigin,
    StockReference,
    post_sale_consumption,
    reverse_sale_posting,
)

pytestmark = pytest.mark.anyio

REASON = "Arquivo do período errado"
URL = "/api/v1/inventory/movements"


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def no_commit(db_session, monkeypatch):
    async def refuse() -> None:
        raise AssertionError("the inventory contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


def _ref(code: str = "VD-2026-001", reference_id: uuid.UUID | None = None) -> StockReference:
    return StockReference(origin=StockOrigin.SALES, id=reference_id or uuid.uuid4(), code=code)


def _req(item, quantity) -> SaleConsumptionRequest:
    return SaleConsumptionRequest(item_id=item.id, quantity=Decimal(str(quantity)))


@pytest.fixture
async def scenario(make_item, with_cost):
    """§10: Tomate 10000 g at 0.010/g and Cebola 3000 g at 0.005/g."""
    tomate = await make_item(name="Tomate")
    cebola = await make_item(name="Cebola")
    await with_cost(tomate, 10000, "0.010")
    await with_cost(cebola, 3000, "0.005")
    return {"tomate": tomate, "cebola": cebola}


@pytest.fixture
def post(db_session, ctx):
    async def run(reference: StockReference, *requests: SaleConsumptionRequest):
        return await post_sale_consumption(db_session, ctx, reference, list(requests), reason="Vendas")

    return run


async def _lines(db_session, item) -> list[StockMovement]:
    result = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    )
    return list(result)


async def _reversals(db_session, item) -> list[StockMovement]:
    return [line for line in await _lines(db_session, item) if line.movement_type == "reversal"]


async def _last(db_session, item) -> StockMovement:
    return (await _lines(db_session, item))[-1]


async def _ledger_count(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(StockMovement))


async def _purchase(add_movement, item, grams: int, total: str, average: str):
    return await add_movement(
        item,
        movement_type="purchase",
        quantity=str(grams),
        input_unit="g",
        total_value=Decimal(total),
        unit_cost=(Decimal(total) / grams).quantize(Decimal("0.00000001")),
        average_cost_after=Decimal(average),
    )


async def test_reversal_writes_one_line_per_original_line(db_session, ctx, scenario, post, no_commit):
    """Case 01."""
    tomate, cebola = scenario["tomate"], scenario["cebola"]
    reference = _ref()
    await post(reference, _req(tomate, 4000), _req(cebola, 500))
    [tomate_sale] = [line for line in await _lines(db_session, tomate) if line.movement_type == "sale_consumption"]

    result = await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    [tomate_back] = await _reversals(db_session, tomate)
    [cebola_back] = await _reversals(db_session, cebola)
    assert (tomate_back.reversal_of_id, tomate_back.quantity, tomate_back.total_value, tomate_back.unit_cost) == (
        tomate_sale.id,
        Decimal("4000.0000"),
        Decimal("40.00"),
        tomate_sale.unit_cost,
    )
    assert (tomate_back.input_quantity, tomate_back.input_unit, tomate_back.applied_factor) == (
        Decimal("4.000"),
        "kg",
        tomate_sale.applied_factor,
    )
    assert (cebola_back.quantity, cebola_back.total_value) == (Decimal("500.0000"), Decimal("2.50"))
    for line in (tomate_back, cebola_back):
        assert (line.origin, line.reference_id, line.reference_code, line.reason) == (
            "sales",
            reference.id,
            "VD-2026-001",
            REASON,
        )
    assert (tomate_back.balance_after, tomate_back.average_cost_after) == (Decimal("10000.0000"), Decimal("0.01000000"))
    assert (cebola_back.balance_after, cebola_back.average_cost_after) == (Decimal("3000.0000"), Decimal("0.00500000"))
    assert [line.item_id for line in result.lines] == sorted([tomate.id, cebola.id])
    assert (result.total_value, result.reversed_lines) == (Decimal("42.50"), 2)
    by_item = {line.item_id: line for line in result.lines}
    assert (by_item[tomate.id].quantity, by_item[tomate.id].total_value, by_item[tomate.id].lines) == (
        Decimal(4000),
        Decimal("40.00"),
        1,
    )


async def test_the_average_is_replayed_without_the_posting(db_session, ctx, scenario, post, add_movement):
    """Case 02: an Entrada after the sale; the average is the replay without the sale."""
    tomate = scenario["tomate"]
    reference = _ref()
    await post(reference, _req(tomate, 4000))
    await _purchase(add_movement, tomate, 6000, "120.00", "0.015")

    result = await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    last = await _last(db_session, tomate)
    assert (last.balance_after, last.average_cost_after) == (Decimal("16000.0000"), Decimal("0.01375000"))
    assert result.lines[0].average_cost_after == Decimal("0.01375000")


async def test_only_the_lines_of_the_reference_are_reversed(db_session, ctx, scenario, post):
    """Case 03."""
    tomate = scenario["tomate"]
    first, second = _ref("VD-2026-001"), _ref("VD-2026-002")
    await post(first, _req(tomate, 4000))
    await post(second, _req(tomate, 1000))

    await reverse_sale_posting(db_session, ctx, first, reason=REASON)

    lines = await _lines(db_session, tomate)
    [back] = [line for line in lines if line.movement_type == "reversal"]
    reversed_ids = {back.reversal_of_id}
    sales = [line for line in lines if line.movement_type == "sale_consumption"]
    assert [line.reference_id for line in sales if line.id in reversed_ids] == [first.id]
    assert (lines[-1].balance_after, lines[-1].average_cost_after) == (Decimal("9000.0000"), Decimal("0.01000000"))


async def test_the_lines_of_a_shortfall_resolution_are_reversed_too(db_session, ctx, make_item, with_cost, add_movement, post):
    """Case 04."""
    tomate = await make_item(name="Tomate")
    await with_cost(tomate, 3000, "0.010")
    reference = _ref()
    confirmation = await post(reference, _req(tomate, 5000))
    assert confirmation.lines[0].posted == Decimal(3000)
    await _purchase(add_movement, tomate, 4000, "40.00", "0.010")
    await post(reference, _req(tomate, 2000))

    result = await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    assert [line.quantity for line in await _reversals(db_session, tomate)] == [Decimal(3000), Decimal(2000)]
    [line] = result.lines
    assert (line.lines, line.quantity) == (2, Decimal(5000))
    assert (await _last(db_session, tomate)).balance_after == Decimal(7000)


async def _allocations(db_session, movement: StockMovement) -> list[tuple]:
    rows = (
        await db_session.execute(
            select(StockLotAllocation.lot_id, StockLotAllocation.quantity).where(StockLotAllocation.movement_id == movement.id)
        )
    ).all()
    return sorted(((str(lot_id), quantity) for lot_id, quantity in rows))


async def test_a_semi_prepared_item_goes_back_to_the_same_lots(db_session, ctx, make_item, make_lot, add_unlotted, post):
    """Case 05."""
    molho = await make_item(name="Molho", kind="semi_prepared")
    op079 = await make_lot(molho, code="OP-2026-079", quantity=5000, expires_in=24)
    await add_unlotted(molho, 2000)
    reference = _ref()
    await post(reference, _req(molho, 5000))
    await db_session.refresh(op079)
    assert op079.balance == Decimal(2000)

    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    await db_session.refresh(op079)
    assert op079.balance == Decimal(5000)
    [back] = await _reversals(db_session, molho)
    assert await _allocations(db_session, back) == sorted([("None", Decimal(2000)), (str(op079.id), Decimal(3000))])
    assert (await _last(db_session, molho)).balance_after == Decimal(7000)


async def test_an_expired_lot_takes_its_part_back(db_session, ctx, make_item, make_lot, post):
    """Case 06."""
    molho = await make_item(name="Molho", kind="semi_prepared")
    op079 = await make_lot(molho, code="OP-2026-079", quantity=5000, expires_in=24, produced_ago=10)
    other = await make_lot(molho, code="OP-2026-080", quantity=5000, expires_in=72)
    reference = _ref()
    await post(reference, _req(molho, 3000))
    op079.expires_at = datetime.now(UTC) - timedelta(hours=1)
    await db_session.flush()

    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    await db_session.refresh(op079)
    await db_session.refresh(other)
    assert (op079.balance, other.balance) == (Decimal(5000), Decimal(5000))
    assert op079.expires_at <= datetime.now(UTC)


async def test_a_depleted_lot_takes_its_part_back(db_session, ctx, make_item, make_lot, post):
    """Case 07."""
    molho = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(molho, code="OP-2026-079", quantity=3000)
    reference = _ref()
    await post(reference, _req(molho, 3000))
    await db_session.refresh(lot)
    assert lot.balance == 0

    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    await db_session.refresh(lot)
    assert lot.balance == Decimal(3000)


async def test_an_inactive_item_is_reversed(db_session, ctx, scenario, post):
    """Case 08 (D2)."""
    tomate = scenario["tomate"]
    reference = _ref()
    await post(reference, _req(tomate, 4000))
    tomate.is_active = False
    await db_session.flush()

    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    assert (await _last(db_session, tomate)).balance_after == Decimal(10000)


async def test_an_active_separation_is_untouched(db_session, ctx, make_item, add_unlotted, make_separation, post):
    """Case 09."""
    molho = await make_item(name="Molho", kind="semi_prepared")
    await add_unlotted(molho, 5000)
    reference = _ref()
    await post(reference, _req(molho, 2000))
    separation = await make_separation(molho, quantity=1000)

    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    await db_session.refresh(separation)
    assert (separation.status, separation.remaining) == ("active", Decimal(1000))
    assert (await _last(db_session, molho)).balance_after == Decimal(5000)


async def test_a_second_reversal_is_a_conflict(db_session, ctx, scenario, post):
    """Case 10."""
    reference = _ref()
    await post(reference, _req(scenario["tomate"], 4000), _req(scenario["cebola"], 500))
    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)
    before = await _ledger_count(db_session)

    with pytest.raises(SaleReversalConflictError):
        await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    assert await _ledger_count(db_session) == before


@pytest.mark.parametrize(
    "violation", ["unknown", "company_b", "production_lines", "other_code", "production_origin", "empty_reason", "long_reason"]
)
async def test_contract_violations_write_nothing(
    violation, db_session, ctx, scenario, post, make_item, with_cost, add_movement, admin_b, company_b
):
    """Case 11."""
    reference = _ref()
    await post(reference, _req(scenario["tomate"], 4000))
    target, reason = reference, REASON
    if violation == "unknown":
        target = _ref()
    elif violation == "company_b":
        other = await make_item(company_b, name="Tomate B")
        await with_cost(other, 10000, "0.010")
        ctx_b = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
        target = _ref("VD-2026-001")
        await post_sale_consumption(db_session, ctx_b, target, [_req(other, 1000)], reason=None)
    elif violation == "production_lines":
        production_id = uuid.uuid4()
        await add_movement(
            scenario["cebola"],
            movement_type="production_use",
            quantity="-100",
            total_value=Decimal("-0.50"),
            unit_cost=Decimal("0.005"),
            average_cost_after=Decimal("0.005"),
            origin="production",
            reference_id=production_id,
            reference_code="OP-2026-001",
        )
        target = _ref("OP-2026-001", production_id)
    elif violation == "other_code":
        target = _ref("VD-2026-999", reference.id)
    elif violation == "production_origin":
        target = StockReference(origin=StockOrigin.PRODUCTION, id=reference.id, code=reference.code)
    elif violation == "empty_reason":
        reason = ""
    else:
        reason = "x" * 501
    before = await _ledger_count(db_session)

    with pytest.raises(InventoryContractError) as raised:
        await reverse_sale_posting(db_session, ctx, target, reason=reason)

    assert not isinstance(raised.value, SaleReversalConflictError)
    assert await _ledger_count(db_session) == before


async def test_the_movement_routes_show_the_reversed_posting(db_session, ctx, client, as_admin, scenario, post):
    """Case 12."""
    reference = _ref()
    await post(reference, _req(scenario["tomate"], 4000), _req(scenario["cebola"], 500))
    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)
    now = datetime.now(UTC)
    period = {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}

    rows = (await client.get(URL, params={"page_size": 100}, headers=as_admin)).json()["data"]
    summary = (await client.get(f"{URL}/summary", params=period, headers=as_admin)).json()["data"]

    sales = [row for row in rows if row["movement_type"] == "sale_consumption"]
    reversals = [row for row in rows if row["movement_type"] == "reversal"]
    assert len(sales) == len(reversals) == 2
    assert all(row["reversed_by"] is not None and row["is_reversible"] is False for row in sales)
    for row in reversals:
        assert (row["origin"], row["reference"]["code"]) == ("sales", "VD-2026-001")
        assert row["reversal_of"] is not None
    assert (summary["production_use_value"], summary["reversals_count"]) == ("0.00", 0)


async def test_the_lots_hold_their_invariants_after_the_reversal(db_session, ctx, make_item, make_lot, add_unlotted, post):
    """Case 05 complement: every lot balance is still the sum of its allocations."""
    from tests.modules.inventory.conftest import assert_lot_invariants

    molho = await make_item(name="Molho", kind="semi_prepared")
    await make_lot(molho, code="OP-2026-079", quantity=5000, expires_in=24)
    await add_unlotted(molho, 2000)
    reference = _ref()
    await post(reference, _req(molho, 6000))

    await reverse_sale_posting(db_session, ctx, reference, reason=REASON)

    await assert_lot_invariants(db_session, molho)
    assert await db_session.scalar(select(func.count()).select_from(StockSeparation)) == 0
    assert await db_session.scalar(select(func.sum(StockLot.balance)).where(StockLot.item_id == molho.id)) == Decimal(5000)
