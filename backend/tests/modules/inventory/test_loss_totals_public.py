"""The losses by cause as the dashboard reads them (Inventory 71 §10)."""

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import (
    CountDiscard,
    DeclareLossRequest,
    InventoryContractError,
    LossCause,
    LossLine,
    LossReason,
    LotLossRequest,
    MovementType,
    StockOrigin,
    StockReference,
    discard_lot,
    get_cycle_ledger_totals,
    get_item_lineage,
    get_loss_totals,
    post_count_discards,
    post_order_loss,
    register_declared_loss,
    register_lot_loss,
)
from src.modules.inventory.schemas.lots import DiscardRequest
from tests.modules.inventory.conftest import replace_item  # noqa: F401
from tests.modules.inventory.test_count_discards import portion
from tests.modules.inventory.test_purchase_totals_public import statements_of

pytestmark = pytest.mark.anyio

B0 = datetime(2026, 11, 2, 12, tzinfo=UTC)
B1 = datetime(2026, 11, 9, 12, tzinfo=UTC)
SECOND = timedelta(seconds=1)
TEXT = "Caiu da bancada na hora do preparo"


@pytest.fixture
async def flour(make_item, with_cost):
    item = await make_item(name="Farinha")
    await with_cost(item, 100000, "0.01")  # R$ 10,00/kg
    return item


@pytest.fixture
def lose(add_movement):
    """A manual loss straight in the ledger: R$ `value`, at `at`."""

    async def factory(item, value: str, at: datetime, **fields):
        return await add_movement(
            item, **({"movement_type": "waste", "quantity": "-100", "total_value": -D(value), "effective_at": at, "reason": "Sumiu"} | fields)
        )

    return factory


@pytest.fixture
def undo(add_movement):
    async def factory(item, line, at: datetime | None = None):
        return await add_movement(
            item, movement_type="reversal", reversal_of_id=line.id, quantity=str(-line.quantity), total_value=-line.total_value,
            reason="Lançada errada", effective_at=at or line.effective_at,
        )  # fmt: skip

    return factory


def later() -> datetime:
    """After everything the use cases date now."""
    return datetime.now(UTC) + timedelta(minutes=1)


async def by_reason(session, ctx, *breaks) -> dict[LossReason, D]:
    found: dict[LossReason, D] = defaultdict(D)
    for row in await get_loss_totals(session, ctx, breaks=breaks or [later()]):
        found[row.reason] += row.value
    return dict(found)


async def test_losses_around_the_breaks(db_session, count_ctx, flour, lose):
    """Case 01: the start of a segment is out of it and the end is in."""
    for value, at in (("1.00", B0 - SECOND), ("2.00", B0), ("4.00", B0 + SECOND), ("8.00", B1), ("16.00", B1 + SECOND)):
        await lose(flour, value, at)

    rows = await get_loss_totals(db_session, count_ctx, breaks=[B0, B1])

    assert sorted((row.segment, row.item_id, row.value) for row in rows) == [(0, flour.id, 3), (1, flour.id, 12)]


@pytest.mark.parametrize("cause", list(LossCause))
async def test_a_declared_cause(db_session, count_ctx, flour, make_item, make_lot, cause):
    """Case 02: of an item and of a lot."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=1000, cost="0.01")
    body = {"item_id": flour.id, "quantity": "2", "unit": "kg", "cause": cause, "justification": TEXT}
    await register_declared_loss(db_session, count_ctx, DeclareLossRequest.model_validate(body))
    await register_lot_loss(db_session, count_ctx, lot.id, LotLossRequest(cause=cause, justification=TEXT))

    assert await by_reason(db_session, count_ctx) == {LossReason(cause.value): 30}


async def test_the_loss_of_a_cancelled_order(db_session, count_ctx, flour):
    """Case 03."""
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-400")
    await post_order_loss(
        db_session, count_ctx, reference, [LossLine(flour.id, D(500))], cause=LossCause.PREP_ERROR, justification=TEXT
    )

    assert await by_reason(db_session, count_ctx) == {LossReason.PREP_ERROR: 5}


async def test_an_expired_lot(db_session, count_ctx, make_item, make_lot):
    """Case 04."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=1000, cost="0.01", expires_in=-1)
    await discard_lot(db_session, count_ctx, lot.id, DiscardRequest(justification=TEXT))

    assert await by_reason(db_session, count_ctx) == {LossReason.EXPIRED: 10}


async def test_labels_discarded_by_a_count(db_session, count_ctx, make_item, make_lot):
    """Case 05: the count writes the cause in the reason of the line."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=1500, portions=(3, "500"), cost="0.01")
    reference = StockReference(origin=StockOrigin.STOCK_COUNT, id=uuid.uuid4(), code="CT-0001")
    causes = ("Queda ou quebra", "Vencida", "Causa de outro tempo")
    discards = [CountDiscard((await portion(db_session, lot, n)).id, cause, TEXT) for n, cause in enumerate(causes, start=1)]
    await post_count_discards(db_session, count_ctx, reference, discards, cut_at=datetime.now(UTC) - timedelta(minutes=5))

    assert await by_reason(db_session, count_ctx) == {LossReason.DROPPED: 5, LossReason.EXPIRED: 5, LossReason.UNKNOWN: 5}


async def test_a_manual_loss_has_no_cause(db_session, count_ctx, flour, lose):
    """Case 06: a typed text is not a cause, even when it looks like one."""
    await lose(flour, "3.00", B0, reason="Estragou: caiu no chão")

    assert await by_reason(db_session, count_ctx, B0) == {LossReason.UNKNOWN: 3}


async def test_an_undone_loss(db_session, count_ctx, flour, lose, undo):
    """Case 07: on its date it leaves nothing; dated later it is negative there, with the original cause."""
    await undo(flour, await lose(flour, "3.00", B0))
    await undo(flour, await lose(flour, "7.00", B0, reason="Validade vencida"), B1)

    rows = await get_loss_totals(db_session, count_ctx, breaks=[B0, B1])

    assert sorted((row.segment, row.reason, row.value) for row in rows) == [
        (0, LossReason.EXPIRED, 7), (0, LossReason.UNKNOWN, 0), (1, LossReason.EXPIRED, -7),
    ]  # fmt: skip


async def test_the_same_total_as_the_cmv(db_session, count_ctx, flour, make_item, lose, undo, add_movement):
    """Cases 08 and 09: every other exit is out, and the sums are the ones of the `waste` type."""
    rice = await make_item(name="Arroz")
    count = {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-0001"}
    await lose(flour, "3.00", B0)
    await undo(flour, await lose(flour, "5.00", B0, reason="Validade vencida"), B1)
    await lose(rice, "2.00", B1, balance_after=0)
    await lose(flour, "9.00", B1, movement_type="production_use")
    await lose(flour, "9.00", B1, movement_type="stock_adjustment")
    await lose(flour, "9.00", B1, movement_type="count_consumption", **count)
    await add_movement(flour, movement_type="count_surplus", quantity="100", total_value=D(9), effective_at=B1, **count)

    expected: dict[tuple, D] = defaultdict(D)
    for row in await get_cycle_ledger_totals(db_session, count_ctx, breaks=[B0, B1]):
        if row.movement_type is MovementType.WASTE:
            expected[row.segment, row.item_id] -= row.value
    found: dict[tuple, D] = defaultdict(D)
    for row in await get_loss_totals(db_session, count_ctx, breaks=[B0, B1]):
        found[row.segment, row.item_id] += row.value

    assert found == expected == {(0, flour.id): 8, (1, flour.id): -5, (1, rice.id): 2}


async def test_an_item_that_changed_its_unit(db_session, count_ctx, flour, lose, replace_item):  # noqa: F811
    """Case 10: the losses of the two items are one row, by the new id."""
    await lose(flour, "3.00", B0)
    new = await replace_item(flour, "un", "99900", "50")
    await lose(new, "4.00", B0, quantity="-1", input_unit="un")

    [row] = await get_loss_totals(db_session, count_ctx, breaks=[B0])

    assert (row.item_id, row.value) == (new.id, 7)
    assert (await get_item_lineage(db_session, count_ctx)).newest(flour.id) == new.id


async def test_another_company_is_out(db_session, count_ctx, admin_b, company_b, flour, lose):
    """Case 11."""
    await lose(flour, "3.00", B0)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert len(await get_loss_totals(db_session, count_ctx, breaks=[B0])) == 1
    assert await get_loss_totals(db_session, other, breaks=[B0]) == []


@pytest.mark.parametrize("breaks", [[], [B0.replace(tzinfo=None)], [B1, B0], [B0, B0]], ids=["empty", "naive", "backwards", "equal"])
async def test_invalid_breaks(db_session, count_ctx, breaks):
    """Case 12."""
    with pytest.raises(InventoryContractError):
        await get_loss_totals(db_session, count_ctx, breaks=breaks)


async def test_the_number_of_queries_is_fixed(db_session, count_ctx, make_item, lose):
    """Case 13: 3 and 40 items, none with a lock."""

    async def cost(total: int) -> int:
        for n in range(total):
            await lose(await make_item(name=f"Insumo {total}-{n}"), "1.00", B0, balance_after=0)
        with statements_of(db_session) as statements:
            await get_loss_totals(db_session, count_ctx, breaks=[B0, B1])
        assert not any("FOR UPDATE" in statement or "FOR SHARE" in statement for statement in statements)
        return len(statements)

    assert (await cost(3), await cost(40)) == (2, 2)
