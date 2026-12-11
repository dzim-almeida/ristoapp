"""Writing a validated count in the ledger (Inventory 28 §10, cases 13 to 32)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import InventoryItem, StockLot, StockLotAllocation, StockLotPortion, StockMovement
from src.modules.inventory.public import (
    CountBalanceNegativeError,
    CountLabelStateError,
    CountLine,
    CountLotLine,
    CountSurplusWithoutCostError,
    InventoryContractError,
    StockOrigin,
    StockReference,
    post_stock_count,
)
from tests.modules.inventory.conftest import assert_lot_invariants

pytestmark = pytest.mark.anyio

CUT = datetime.now(UTC) - timedelta(hours=3)
MARKER = CUT - timedelta(minutes=10)


def reference(**fields) -> StockReference:
    return StockReference(**({"origin": StockOrigin.STOCK_COUNT, "id": uuid.uuid4(), "code": "CT-0001"} | fields))


def line(item, quantity="0", **fields) -> CountLine:
    return CountLine(item_id=item.id, measured_at=fields.pop("measured_at", MARKER), quantity=Decimal(quantity), **fields)


async def post(session, ctx, *lines, ref: StockReference | None = None, reason="Contagem CT-0001", cut_at=CUT):
    return await post_stock_count(session, ctx, ref or reference(), list(lines), reason=reason, cut_at=cut_at)


async def lines_of(session, item) -> list[StockMovement]:
    return list(
        await session.scalars(
            select(StockMovement)
            .where(StockMovement.item_id == item.id, StockMovement.origin == "stock_count")
            .order_by(StockMovement.entry_number)
        )
    )


async def state(session, item) -> tuple[Decimal, Decimal | None]:
    row = (
        await session.execute(
            select(StockMovement.balance_after, StockMovement.average_cost_after)
            .where(StockMovement.item_id == item.id)
            .order_by(StockMovement.entry_number.desc())
            .limit(1)
        )
    ).one()
    return row[0], row[1]


async def labels(session, lot) -> dict[int, str]:
    rows = await session.execute(select(StockLotPortion.number, StockLotPortion.status).where(StockLotPortion.lot_id == lot.id))
    return dict(rows.tuples().all())


async def portion(session, lot, number: int) -> StockLotPortion:
    return await session.scalar(
        select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
    )


async def lot_balance(session, lot) -> Decimal:
    return await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id))


async def assert_labels_match(session, lot) -> None:
    """Count decision 121: the balance of a portioned lot is the sum of its labels in stock."""
    total = await session.scalar(
        select(func.coalesce(func.sum(StockLotPortion.quantity), 0)).where(
            StockLotPortion.lot_id == lot.id, StockLotPortion.status.in_(("stored", "label_pending"))
        )
    )
    assert await lot_balance(session, lot) == total


@pytest.fixture
async def rice(make_item, with_cost):
    item = await make_item(name="Arroz")
    await with_cost(item, 10000, "0.02")  # R$ 20,00/kg
    return item


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


async def test_raw_consumption(db_session, count_ctx, rice):
    """Case 13."""
    ref = reference()

    posting = await post(db_session, count_ctx, line(rice, "-3000"), ref=ref)

    [movement] = await lines_of(db_session, rice)
    assert (movement.movement_type, movement.quantity, movement.total_value) == ("count_consumption", Decimal(-3000), Decimal("-60.00"))
    assert (movement.reference_id, movement.reference_code, movement.effective_at) == (ref.id, "CT-0001", CUT)
    assert (movement.input_quantity, movement.input_unit) == (Decimal("-3.000"), "kg")
    assert await state(db_session, rice) == (Decimal(7000), Decimal("0.02"))
    assert (posting.consumption_value, posting.surplus_value) == (Decimal("60.00"), Decimal("0.00"))


async def test_raw_surplus(db_session, count_ctx, rice):
    """Case 14."""
    posting = await post(db_session, count_ctx, line(rice, "500"))

    [movement] = await lines_of(db_session, rice)
    assert (movement.movement_type, movement.total_value) == ("count_surplus", Decimal("10.00"))
    assert await state(db_session, rice) == (Decimal(10500), Decimal("0.02"))
    assert posting.surplus_value == Decimal("10.00")


async def test_no_difference(db_session, count_ctx, rice):
    """Case 15."""
    long_ago = datetime(2026, 1, 1, tzinfo=UTC)
    await db_session.execute(update(InventoryItem).where(InventoryItem.id == rice.id).values(updated_at=long_ago))

    posting = await post(db_session, count_ctx, line(rice))

    row = (await db_session.execute(select(InventoryItem.last_counted_at, InventoryItem.updated_at).where(InventoryItem.id == rice.id))).one()
    assert (posting.lines, await lines_of(db_session, rice)) == ([], [])
    assert row == (MARKER, long_ago)


async def test_all_or_nothing_on_a_negative_balance(db_session, count_ctx, rice, make_item, with_cost):
    """Case 16."""
    beans, salt = await make_item(name="Feijão"), await make_item(name="Sal")
    await with_cost(beans, 1000, "0.01")
    await with_cost(salt, 1000, "0.01")

    with pytest.raises(CountBalanceNegativeError) as raised:
        await post(db_session, count_ctx, line(rice, "-1000"), line(beans, "-1001"), line(salt, "-10"))

    [shortage] = raised.value.shortages
    assert (shortage.item_id, shortage.required, shortage.available) == (beans.id, Decimal(1001), Decimal(1000))
    assert await lines_of(db_session, rice) == await lines_of(db_session, salt) == []


async def test_a_surplus_without_cost(db_session, count_ctx, rice, make_item):
    """Case 17."""
    new = await make_item(name="Novo")

    with pytest.raises(CountSurplusWithoutCostError) as raised:
        await post(db_session, count_ctx, line(rice, "-1000"), line(new, "5"))

    assert raised.value.item_ids == [new.id]
    assert await lines_of(db_session, rice) == []


async def test_unlotted_semi_prepared(db_session, count_ctx, sauce, add_unlotted, make_lot):
    """Case 18."""
    await add_unlotted(sauce, 500, cost="0.0128")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, cost="0.0128")

    await post(db_session, count_ctx, line(sauce, "-200"))

    [movement] = await lines_of(db_session, sauce)
    allocation = await db_session.scalar(select(StockLotAllocation).where(StockLotAllocation.movement_id == movement.id))
    assert (allocation.lot_id, allocation.portion_id, allocation.quantity) == (None, None, Decimal(-200))
    with pytest.raises(CountBalanceNegativeError):
        await post(db_session, count_ctx, line(sauce, "-301"))
    assert await lot_balance(db_session, lot) == Decimal(5000)


async def test_c15_the_pot_is_weighed(db_session, count_ctx, sauce, make_lot, add_movement):
    """Case 19 (agreement C15): 5 kg, 1 kg read, 0.5 kg without reading; weighed 3.5 kg."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, cost="0.0128")
    used = await add_movement(
        sauce, movement_type="label_use", quantity="-1000", total_value=Decimal("-12.80"), unit_cost=Decimal("0.0128"),
        average_cost_after=Decimal("0.0128"),
    )  # fmt: skip
    db_session.add(StockLotAllocation(company_id=sauce.company_id, movement_id=used.id, lot_id=lot.id, quantity=Decimal(-1000)))
    lot.balance = Decimal(4000)
    await db_session.flush()

    posting = await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(-500)),)))

    assert (posting.lines[0].quantity, posting.lines[0].total_value) == (Decimal(-500), Decimal("-6.40"))
    assert (await lot_balance(db_session, lot), (await state(db_session, sauce))[0]) == (Decimal(3500), Decimal(3500))
    assert await labels(db_session, lot) == {1: "stored"}
    await assert_lot_invariants(db_session, sauce)


async def test_an_empty_pot(db_session, count_ctx, sauce, make_lot):
    """Case 20."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000)

    await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(-5000)),)))

    assert (await lot_balance(db_session, lot), await labels(db_session, lot)) == (Decimal(0), {1: "used"})


async def test_a_pot_that_comes_back(db_session, count_ctx, sauce, make_lot):
    """Case 21."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000)
    await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(-5000)),)))

    await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(1000)),)), ref=reference(code="CT-0002"))

    assert (await lot_balance(db_session, lot), await labels(db_session, lot)) == (Decimal(1000), {1: "stored"})
    assert (await lines_of(db_session, sauce))[-1].movement_type == "count_surplus"


async def test_missing_labels(db_session, count_ctx, sauce, make_lot):
    """Case 22: one line per label, whatever the lot."""
    first = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    second = await make_lot(sauce, code="OP-2026-002", quantity=1200, portions=(2, "500"))  # "Restante" of 200
    gone = [await portion(db_session, first, 3), await portion(db_session, second, 3)]

    posting = await post(db_session, count_ctx, line(sauce, missing_portions=tuple(p.id for p in gone)))

    assert [(p.portion_id, p.quantity) for p in posting.lines] == [(gone[0].id, Decimal(-500)), (gone[1].id, Decimal(-200))]
    rows = await db_session.scalars(
        select(StockLotAllocation.portion_id).where(StockLotAllocation.movement_id.in_([p.movement_id for p in posting.lines]))
    )
    assert set(rows) == {p.id for p in gone}
    assert ((await labels(db_session, first))[3], (await labels(db_session, second))[3]) == ("used", "used")
    for lot in (first, second):
        await assert_labels_match(db_session, lot)
    await assert_lot_invariants(db_session, sauce)


async def test_c16_a_found_label(db_session, count_ctx, sauce, make_lot):
    """Case 23 (agreement C16)."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"), cost="0.0128")
    label = await portion(db_session, lot, 4)
    await post(db_session, count_ctx, line(sauce, missing_portions=(label.id,)))

    posting = await post(db_session, count_ctx, line(sauce, found_portions=(label.id,)), ref=reference(code="CT-0002"))

    assert (posting.lines[0].quantity, posting.surplus_value) == (Decimal(500), Decimal("6.40"))
    assert (await labels(db_session, lot))[4] == "stored"
    await assert_labels_match(db_session, lot)


async def test_labels_that_changed(db_session, count_ctx, sauce, make_lot):
    """Case 24."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    used, stored, replaced = [await portion(db_session, lot, n) for n in (1, 2, 3)]
    used.status, replaced.status = "used", "replaced"
    await db_session.flush()

    with pytest.raises(CountLabelStateError) as raised:
        await post(db_session, count_ctx, line(sauce, missing_portions=(used.id, replaced.id), found_portions=(stored.id,)))

    assert set(raised.value.portion_ids) == {used.id, stored.id, replaced.id}
    assert await lines_of(db_session, sauce) == []


async def test_a_label_not_printed_yet(db_session, count_ctx, sauce, make_lot):
    """Case 25."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label = await portion(db_session, lot, 1)
    label.status = "label_pending"
    await db_session.flush()

    posting = await post(db_session, count_ctx, line(sauce, missing_portions=(label.id,)))

    assert posting.lines[0].quantity == Decimal(-500)


@pytest.mark.parametrize("case", ["portioned_lot", "whole_label", "raw_with_lots", "other_item_lot", "other_item_label"])
async def test_wrong_targets(db_session, count_ctx, rice, sauce, make_item, make_lot, case):
    """Case 26."""
    other = await make_item(name="Base", kind="semi_prepared")
    portioned = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    whole = await make_lot(sauce, code="OP-2026-002", quantity=1000)
    other_lot = await make_lot(other, code="OP-2026-003", quantity=1000)
    other_portioned = await make_lot(other, code="OP-2026-004", quantity=1000, portions=(2, "500"))
    bad = {
        "portioned_lot": line(sauce, lots=(CountLotLine(portioned.id, Decimal(-500)),)),
        "whole_label": line(sauce, missing_portions=((await portion(db_session, whole, 1)).id,)),
        "raw_with_lots": line(rice, lots=(CountLotLine(whole.id, Decimal(-500)),)),
        "other_item_lot": line(sauce, lots=(CountLotLine(other_lot.id, Decimal(-500)),)),
        "other_item_label": line(sauce, missing_portions=((await portion(db_session, other_portioned, 1)).id,)),
    }[case]

    with pytest.raises(InventoryContractError):
        await post(db_session, count_ctx, bad)

    assert await db_session.scalar(select(func.count()).where(StockMovement.origin == "stock_count")) == 0


@pytest.mark.parametrize("case", ["item_twice", "lot_twice", "label_twice", "no_lines", "half_gram", "origin", "future_cut", "future_marker", "naive"])
async def test_wrong_requests(db_session, count_ctx, rice, sauce, make_lot, case):
    """Case 27."""
    whole = await make_lot(sauce, code="OP-2026-001", quantity=1000)
    portioned = await make_lot(sauce, code="OP-2026-002", quantity=1000, portions=(2, "500"))
    label = await portion(db_session, portioned, 1)
    later = datetime.now(UTC) + timedelta(minutes=5)
    args, kwargs = {
        "item_twice": ((line(rice, "-1"), line(rice, "-1")), {}),
        "lot_twice": ((line(sauce, lots=(CountLotLine(whole.id, Decimal(-1)), CountLotLine(whole.id, Decimal(-1)))),), {}),
        "label_twice": ((line(sauce, missing_portions=(label.id, label.id)),), {}),
        "no_lines": ((), {}),
        "half_gram": ((line(rice, "-0.5"),), {}),
        "origin": ((line(rice, "-1"),), {"ref": reference(origin=StockOrigin.PRODUCTION)}),
        "future_cut": ((line(rice, "-1"),), {"cut_at": later}),
        "future_marker": ((line(rice, "-1", measured_at=later),), {}),
        "naive": ((line(rice, "-1"),), {"cut_at": CUT.replace(tzinfo=None)}),
    }[case]

    with pytest.raises(InventoryContractError):
        await post(db_session, count_ctx, *args, **kwargs)

    assert await lines_of(db_session, rice) == []


async def test_a_count_is_posted_once(db_session, count_ctx, rice):
    """Case 28."""
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-1000"), ref=ref)

    with pytest.raises(InventoryContractError):
        await post(db_session, count_ctx, line(rice, "-1000"), ref=ref)


async def test_inactive_and_resale_items(db_session, count_ctx, make_item, with_cost):
    """Case 29."""
    soda = await make_item(
        name="Refrigerante", base_unit="un", unit="un", min_stock=Decimal(1), max_stock=Decimal(99), is_resale=True, is_active=False
    )
    await with_cost(soda, 48, "3.00")

    posting = await post(db_session, count_ctx, line(soda, "-20"))

    assert posting.consumption_value == Decimal("60.00")


async def test_another_company(db_session, count_ctx, company_b, make_category, make_item, with_cost, make_lot):
    """Case 30."""
    category = await make_category(company_b, name="Secos B")
    theirs = await make_item(company_b, category, name="Arroz B")
    await with_cost(theirs, 1000, "0.02")
    semi = await make_item(company_b, category, name="Molho B", kind="semi_prepared")
    lot = await make_lot(semi, code="OP-2026-001", quantity=1000)
    portioned = await make_lot(semi, code="OP-2026-002", quantity=1000, portions=(2, "500"))
    label = await portion(db_session, portioned, 1)
    mine = await make_item(name="Molho", kind="semi_prepared")

    for bad in (
        line(theirs, "-1"),
        line(mine, lots=(CountLotLine(lot.id, Decimal(-1)),)),
        line(mine, missing_portions=(label.id,)),
    ):
        with pytest.raises(InventoryContractError):
            await post(db_session, count_ctx, bad)
    assert await db_session.scalar(select(func.count()).where(StockMovement.origin == "stock_count")) == 0


async def test_an_older_marker_does_not_move_the_last_count_back(db_session, count_ctx, rice):
    """Case 31."""
    await post(db_session, count_ctx, line(rice))

    await post(db_session, count_ctx, line(rice, "-1", measured_at=MARKER - timedelta(days=1)), ref=reference(code="CT-0002"))

    assert await db_session.scalar(select(InventoryItem.last_counted_at).where(InventoryItem.id == rice.id)) == MARKER


async def test_c29_the_lines_belong_to_the_month_of_the_cut(db_session, count_ctx, rice):
    """Case 32 (agreement C29): sent on the last day, validated in the next month."""
    cut = datetime(2026, 10, 31, 23, 0, tzinfo=UTC)
    await post(db_session, count_ctx, line(rice, "-3000", measured_at=cut), cut_at=cut)
    month = (datetime(2026, 10, 1, tzinfo=UTC), datetime(2026, 11, 1, tzinfo=UTC))

    async def value_in(column) -> Decimal:
        return await db_session.scalar(
            select(func.coalesce(func.sum(StockMovement.total_value), 0)).where(
                StockMovement.origin == "stock_count", column >= month[0], column < month[1]
            )
        )

    assert await value_in(StockMovement.effective_at) == Decimal("-60.00")
    assert await value_in(StockMovement.created_at) == 0
