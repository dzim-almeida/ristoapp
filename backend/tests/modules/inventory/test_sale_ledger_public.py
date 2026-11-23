"""Ledger lines of a sale posting through the public contract (Inventory 23 §10, cases 01 to 16)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockLot, StockLotAllocation, StockMovement, StockReservation, StockSeparation
from src.modules.inventory.public import (
    InventoryContractError,
    SaleConsumptionRequest,
    SaleShortfallReason,
    StockLevel,
    StockOrigin,
    StockReference,
    post_sale_consumption,
    preview_sale_consumption,
)

pytestmark = pytest.mark.anyio

REASON = "Vendas de 10/11/2026 a 16/11/2026"
MOVEMENTS_URL = "/api/v1/inventory/movements"


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def reference() -> StockReference:
    return StockReference(origin=StockOrigin.SALES, id=uuid.uuid4(), code="VD-2026-001")


@pytest.fixture
def no_commit(db_session, monkeypatch):
    async def refuse() -> None:
        raise AssertionError("the inventory contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


@pytest.fixture
async def scenario(make_item, with_cost):
    """§10: Tomate 50000 g at 0.008/g, Cebola 8000 g at 0.005/g, Ovo 30 un at 0.9/un and Molho
    (semi-prepared, g shown in kg) without lines."""
    tomate = await make_item(name="Tomate")
    cebola = await make_item(name="Cebola")
    ovo = await make_item(name="Ovo", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(60))
    molho = await make_item(name="Molho", kind="semi_prepared")
    await with_cost(tomate, 50000, "0.008")
    await with_cost(cebola, 8000, "0.005")
    await with_cost(ovo, 30, "0.9")
    return {"tomate": tomate, "cebola": cebola, "ovo": ovo, "molho": molho}


def _req(item, quantity) -> SaleConsumptionRequest:
    return SaleConsumptionRequest(item_id=item.id, quantity=Decimal(str(quantity)))


async def _lines(db_session, item) -> list[StockMovement]:
    result = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    )
    return list(result)


async def _sale_lines(db_session, item) -> list[StockMovement]:
    return [line for line in await _lines(db_session, item) if line.movement_type == "sale_consumption"]


async def _ledger_count(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(StockMovement))


async def _lot_balance(db_session, lot: StockLot) -> Decimal:
    await db_session.refresh(lot)
    return lot.balance


def _by_item(result) -> dict:
    return {line.item_id: line for line in result.lines}


def _figures(line) -> tuple:
    return (
        line.requested,
        line.posted,
        line.shortfall,
        line.reason,
        line.total_value,
        line.unit_cost,
        line.balance_after,
        line.level_after,
        line.below_minimum_after,
        [(a.lot_id, a.quantity) for a in line.allocations],
    )


# --- scenarios of the semi-prepared Molho -------------------------------------------------------


@pytest.fixture
def molho_separated(scenario, add_unlotted, make_separation):
    """Case 06: 10000 g outside any lot, 4000 g of them separated."""

    async def build():
        await add_unlotted(scenario["molho"], 10000)
        await make_separation(scenario["molho"], quantity=4000)
        return scenario["molho"]

    return build


@pytest.fixture
def molho_expired(scenario, make_lot):
    """Cases 07 and 08: lot A of 5000 g expired, lot B of 3000 g valid, no "Sem lote"."""

    async def build():
        lot_a = await make_lot(scenario["molho"], code="OP-2026-070", quantity=5000, expires_in=-2, produced_ago=80)
        lot_b = await make_lot(scenario["molho"], code="OP-2026-071", quantity=3000, expires_in=48)
        return scenario["molho"], lot_a, lot_b

    return build


@pytest.fixture
def molho_pvps(scenario, make_lot, add_unlotted):
    """Case 09: 2000 g "Sem lote", OP-079 (5000 g, expires first) and OP-084 (10000 g)."""

    async def build():
        op079 = await make_lot(scenario["molho"], code="OP-2026-079", quantity=5000, expires_in=24)
        op084 = await make_lot(scenario["molho"], code="OP-2026-084", quantity=10000, expires_in=72)
        await add_unlotted(scenario["molho"], 2000)
        return scenario["molho"], op079, op084

    return build


# --- cases ---------------------------------------------------------------------------------------


async def test_post_writes_one_sale_line_per_item(db_session, ctx, reference, scenario, no_commit):
    """Case 01."""
    tomate, cebola = scenario["tomate"], scenario["cebola"]

    result = await post_sale_consumption(
        db_session, ctx, reference, [_req(cebola, 300), _req(tomate, 1250)], reason=REASON
    )

    [tomate_line] = await _sale_lines(db_session, tomate)
    [cebola_line] = await _sale_lines(db_session, cebola)
    assert (tomate_line.quantity, tomate_line.input_quantity, tomate_line.input_unit) == (
        Decimal("-1250.0000"),
        Decimal("-1.250"),
        "kg",
    )
    assert (tomate_line.total_value, tomate_line.unit_cost, tomate_line.average_cost_after, tomate_line.balance_after) == (
        Decimal("-10.00"),
        Decimal("0.00800000"),
        Decimal("0.00800000"),
        Decimal("48750.0000"),
    )
    assert (cebola_line.quantity, cebola_line.total_value, cebola_line.average_cost_after, cebola_line.balance_after) == (
        Decimal("-300.0000"),
        Decimal("-1.50"),
        Decimal("0.00500000"),
        Decimal("7700.0000"),
    )
    for line in (tomate_line, cebola_line):
        assert (line.origin, line.reference_id, line.reference_code, line.reason) == (
            "sales",
            reference.id,
            "VD-2026-001",
            REASON,
        )
    assert [line.item_id for line in result.lines] == sorted([tomate.id, cebola.id])
    by_item = _by_item(result)
    assert all(line.requested == line.posted and line.shortfall == 0 and line.reason is None for line in result.lines)
    assert by_item[tomate.id].total_value == Decimal("10.00")
    assert (by_item[tomate.id].level_after, by_item[tomate.id].below_minimum_after) == (StockLevel.EXCESS, False)
    assert result.total_value == Decimal("11.50")


async def test_quantities_are_rounded_once_half_up(db_session, ctx, reference, scenario):
    """Case 02."""
    tomate, ovo = scenario["tomate"], scenario["ovo"]

    posted = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, "1250.4"), _req(ovo, "12.3456")], reason=None)
    preview = await preview_sale_consumption(db_session, ctx, [_req(tomate, "1250.5")])
    before = await _ledger_count(db_session)
    tiny = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, "0.3")], reason=None)

    by_item = _by_item(posted)
    assert (by_item[tomate.id].requested, by_item[tomate.id].posted) == (Decimal(1250), Decimal(1250))
    assert (by_item[ovo.id].requested, by_item[ovo.id].posted) == (Decimal("12.346"), Decimal("12.346"))
    [ovo_line] = await _sale_lines(db_session, ovo)
    assert (ovo_line.quantity, ovo_line.input_quantity, ovo_line.input_unit) == (
        Decimal("-12.3460"),
        Decimal("-12.346"),
        "un",
    )
    assert preview.lines[0].requested == Decimal(1251)
    [line] = tiny.lines
    assert (line.requested, line.posted, line.shortfall, line.reason) == (Decimal(0), Decimal(0), Decimal(0), None)
    assert await _ledger_count(db_session) == before


async def test_a_shortfall_posts_what_the_balance_covers(db_session, ctx, reference, make_item, with_cost):
    """Case 03."""
    tomate = await make_item(name="Tomate")
    await with_cost(tomate, 1000, "0.008")

    result = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, 1500)], reason=REASON)

    [line] = result.lines
    assert (line.requested, line.posted, line.shortfall, line.reason) == (
        Decimal(1500),
        Decimal(1000),
        Decimal(500),
        SaleShortfallReason.NO_STOCK,
    )
    assert (line.balance_after, line.level_after, line.below_minimum_after) == (Decimal(0), StockLevel.OUT_OF_STOCK, True)
    [movement] = await _sale_lines(db_session, tomate)
    assert (movement.quantity, movement.balance_after) == (Decimal("-1000.0000"), Decimal("0.0000"))


async def test_an_item_without_ledger_lines_writes_nothing(db_session, ctx, reference, make_item):
    """Case 04."""
    cebola = await make_item(name="Cebola")

    result = await post_sale_consumption(db_session, ctx, reference, [_req(cebola, 300)], reason=REASON)

    [line] = result.lines
    assert (line.posted, line.shortfall, line.reason, line.unit_cost, line.total_value) == (
        Decimal(0),
        Decimal(300),
        SaleShortfallReason.NO_STOCK,
        None,
        Decimal("0.00"),
    )
    assert await _lines(db_session, cebola) == []
    assert result.total_value == Decimal("0.00")


async def test_reservations_are_ignored(db_session, ctx, reference, scenario, make_reservation):
    """Case 05 (decision 13)."""
    tomate = scenario["tomate"]
    reservation = await make_reservation(tomate, quantity="45000")

    result = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, 50000)], reason=REASON)

    assert (result.lines[0].posted, result.lines[0].shortfall) == (Decimal(50000), Decimal(0))
    await db_session.refresh(reservation)
    assert reservation.status == "active"


async def test_the_separated_stock_is_never_taken(db_session, ctx, reference, molho_separated):
    """Case 06."""
    molho = await molho_separated()

    result = await post_sale_consumption(db_session, ctx, reference, [_req(molho, 8000)], reason=REASON)

    [line] = result.lines
    assert (line.posted, line.shortfall, line.reason) == (Decimal(6000), Decimal(2000), SaleShortfallReason.NO_STOCK)
    assert [(a.lot_id, a.quantity) for a in line.allocations] == [(None, Decimal(6000))]
    separation = await db_session.scalar(select(StockSeparation).where(StockSeparation.item_id == molho.id))
    assert (separation.status, separation.remaining) == ("active", Decimal(4000))


async def test_a_shortfall_covered_by_an_expired_lot_alone_is_only_expired(db_session, ctx, reference, molho_expired):
    """Case 07."""
    molho, lot_a, lot_b = await molho_expired()

    result = await post_sale_consumption(db_session, ctx, reference, [_req(molho, 4000)], reason=REASON)

    [line] = result.lines
    assert (line.posted, line.shortfall, line.reason) == (Decimal(3000), Decimal(1000), SaleShortfallReason.ONLY_EXPIRED)
    assert [(a.lot_id, a.quantity) for a in line.allocations] == [(lot_b.id, Decimal(3000))]
    assert await _lot_balance(db_session, lot_a) == Decimal(5000)
    assert await _lot_balance(db_session, lot_b) == Decimal(0)


async def test_a_shortfall_beyond_the_expired_lots_is_no_stock(db_session, ctx, reference, molho_expired):
    """Case 08."""
    molho, _, _ = await molho_expired()

    result = await post_sale_consumption(db_session, ctx, reference, [_req(molho, 9000)], reason=REASON)

    [line] = result.lines
    assert (line.posted, line.shortfall, line.reason) == (Decimal(3000), Decimal(6000), SaleShortfallReason.NO_STOCK)


async def test_a_semi_prepared_item_leaves_by_pvps(db_session, ctx, reference, molho_pvps):
    """Case 09."""
    molho, op079, op084 = await molho_pvps()

    result = await post_sale_consumption(db_session, ctx, reference, [_req(molho, 9000)], reason=REASON)

    [line] = result.lines
    assert [(a.lot_id, a.code, a.quantity) for a in line.allocations] == [
        (None, None, Decimal(2000)),
        (op079.id, "OP-2026-079", Decimal(5000)),
        (op084.id, "OP-2026-084", Decimal(2000)),
    ]
    assert await _lot_balance(db_session, op079) == Decimal(0)
    assert await _lot_balance(db_session, op084) == Decimal(8000)
    [movement] = await _sale_lines(db_session, molho)
    rows = (
        await db_session.execute(
            select(StockLotAllocation.lot_id, StockLotAllocation.quantity).where(StockLotAllocation.movement_id == movement.id)
        )
    ).all()
    assert sorted((str(lot_id), quantity) for lot_id, quantity in rows) == sorted(
        [("None", Decimal(-2000)), (str(op079.id), Decimal(-5000)), (str(op084.id), Decimal(-2000))]
    )


@pytest.mark.parametrize("case", ["03", "06", "07", "09"])
async def test_the_coverage_is_the_largest_manual_saida(
    case, db_session, ctx, client, as_admin, make_item, with_cost, molho_separated, molho_expired, molho_pvps
):
    """Case 10: parity with the manual Saída (no reservations)."""
    if case == "03":
        item = await make_item(name="Tomate 03")
        await with_cost(item, 1000, "0.008")
    elif case == "06":
        item = await molho_separated()
    elif case == "07":
        item, _, _ = await molho_expired()
    else:
        item, _, _ = await molho_pvps()

    [line] = (await preview_sale_consumption(db_session, ctx, [_req(item, 100000)])).lines

    def saida(grams: Decimal):
        body = {"movement_type": "production_use", "item_id": str(item.id), "quantity": str(grams), "unit": "g", "reason": "Paridade"}
        return client.post(MOVEMENTS_URL, json=body, headers=as_admin)

    assert line.posted > 0
    refused = await saida(line.posted + 1)
    assert refused.status_code in (409, 422), refused.text
    accepted = await saida(line.posted)
    assert accepted.status_code == 201, accepted.text


async def test_an_inactive_item_is_posted(db_session, ctx, reference, scenario):
    """Case 11 (D6)."""
    tomate = scenario["tomate"]
    tomate.is_active = False
    await db_session.flush()

    result = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, 1000)], reason=REASON)

    assert result.lines[0].posted == Decimal(1000)
    assert len(await _sale_lines(db_session, tomate)) == 1


@pytest.fixture
def lock_spy(monkeypatch):
    calls: list[bool] = []
    original = repository.lots_with_balance

    async def spy(*args, **kwargs):
        calls.append(kwargs.get("for_update", False))
        return await original(*args, **kwargs)

    monkeypatch.setattr(repository, "lots_with_balance", spy)
    return calls


@pytest.mark.parametrize("case", ["01", "03", "07", "09"])
async def test_the_preview_gives_the_numbers_of_the_posting_and_writes_nothing(
    case, db_session, ctx, reference, scenario, make_item, with_cost, molho_expired, molho_pvps, lock_spy
):
    """Case 12."""
    lots: list[StockLot] = []
    if case == "01":
        requests = [_req(scenario["tomate"], 1250), _req(scenario["cebola"], 300)]
    elif case == "03":
        tomate = await make_item(name="Tomate 03")
        await with_cost(tomate, 1000, "0.008")
        requests = [_req(tomate, 1500)]
    elif case == "07":
        molho, *lots = await molho_expired()
        requests = [_req(molho, 4000)]
    else:
        molho, *lots = await molho_pvps()
        requests = [_req(molho, 9000)]
    lines_before = await _ledger_count(db_session)
    lot_balances = [await _lot_balance(db_session, lot) for lot in lots]
    allocations_before = await db_session.scalar(select(func.count()).select_from(StockLotAllocation))

    preview = await preview_sale_consumption(db_session, ctx, requests)

    assert await _ledger_count(db_session) == lines_before
    assert [await _lot_balance(db_session, lot) for lot in lots] == lot_balances
    assert await db_session.scalar(select(func.count()).select_from(StockLotAllocation)) == allocations_before
    preview_locks = list(lock_spy)
    if case in ("07", "09"):  # only a semi-prepared item reads its lots
        assert preview_locks and not any(preview_locks)

    posted = await post_sale_consumption(db_session, ctx, reference, requests, reason=REASON)

    assert [_figures(line) for line in preview.lines] == [_figures(line) for line in posted.lines]
    assert preview.total_value == posted.total_value
    if case in ("07", "09"):
        assert all(lock_spy[len(preview_locks):])


async def test_the_line_takes_the_average_cost_of_the_moment(db_session, ctx, reference, scenario, add_movement):
    """Case 13."""
    tomate = scenario["tomate"]
    await add_movement(
        tomate,
        movement_type="purchase",
        quantity="50000",
        input_unit="g",
        total_value=Decimal("500.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.009"),
    )

    result = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, 1000)], reason=REASON)

    [line] = result.lines
    assert (line.unit_cost, line.total_value) == (Decimal("0.00900000"), Decimal("9.00"))
    [movement] = await _sale_lines(db_session, tomate)
    assert movement.average_cost_after == Decimal("0.00900000")


@pytest.mark.parametrize(
    ("quantity", "balance", "level"),
    [(46000, Decimal(4000), StockLevel.LOW), (49000, Decimal(1000), StockLevel.CRITICAL)],
)
async def test_below_minimum_after_the_posting(db_session, ctx, reference, scenario, quantity, balance, level):
    """Case 14."""
    result = await preview_sale_consumption(db_session, ctx, [_req(scenario["tomate"], quantity)])

    [line] = result.lines
    assert (line.balance_after, line.level_after, line.below_minimum_after) == (balance, level, True)


@pytest.mark.parametrize(
    "violation",
    ["empty", "repeated", "zero", "negative", "company_b", "unknown", "production", "empty_code", "long_code", "long_reason"],
)
async def test_contract_violations_write_nothing(db_session, ctx, reference, scenario, make_item, company_b, violation):
    """Case 15."""
    tomate = scenario["tomate"]
    requests = [_req(tomate, 1000)]
    ref, reason = reference, REASON
    if violation == "empty":
        requests = []
    elif violation == "repeated":
        requests = [_req(tomate, 1000), _req(tomate, 500)]
    elif violation == "zero":
        requests = [_req(tomate, 0)]
    elif violation == "negative":
        requests = [_req(tomate, -1)]
    elif violation == "company_b":
        other = await make_item(company_b, name="Tomate B")
        requests = [_req(tomate, 1000), _req(other, 100)]
    elif violation == "unknown":
        requests = [SaleConsumptionRequest(item_id=uuid.uuid4(), quantity=Decimal(100))]
    elif violation == "production":
        ref = StockReference(origin=StockOrigin.PRODUCTION, id=reference.id, code=reference.code)
    elif violation == "empty_code":
        ref = StockReference(origin=StockOrigin.SALES, id=reference.id, code="")
    elif violation == "long_code":
        ref = StockReference(origin=StockOrigin.SALES, id=reference.id, code="V" * 31)
    else:
        reason = "x" * 501
    before = await _ledger_count(db_session)

    with pytest.raises(InventoryContractError):
        await post_sale_consumption(db_session, ctx, ref, requests, reason=reason)
    if violation in ("empty", "repeated", "zero", "negative", "company_b", "unknown"):
        with pytest.raises(InventoryContractError):
            await preview_sale_consumption(db_session, ctx, requests)

    assert await _ledger_count(db_session) == before


async def test_the_same_reference_may_post_again(db_session, ctx, reference, make_item, with_cost, add_movement):
    """Case 16 (D7): the shortfall resolution posts the rest with the reference of the posting."""
    tomate = await make_item(name="Tomate")
    await with_cost(tomate, 1000, "0.008")
    first = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, 1500)], reason=REASON)
    await add_movement(
        tomate,
        movement_type="purchase",
        quantity="2000",
        input_unit="g",
        total_value=Decimal("16.00"),
        unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"),
    )

    second = await post_sale_consumption(db_session, ctx, reference, [_req(tomate, first.lines[0].shortfall)], reason=REASON)

    assert second.lines[0].posted == Decimal(500)
    lines = await _sale_lines(db_session, tomate)
    assert [line.reference_id for line in lines] == [reference.id, reference.id]
    assert sum((line.quantity for line in lines), Decimal(0)) == Decimal(-1500)


async def test_reservations_table_is_untouched(db_session, ctx, reference, scenario):
    """Case 05 complement: the sale never writes a reservation."""
    await post_sale_consumption(db_session, ctx, reference, [_req(scenario["tomate"], 1000)], reason=REASON)

    assert await db_session.scalar(select(func.count()).select_from(StockReservation)) == 0
