"""Ledger lines of a production order through the public contract (Transactions 11 §10, cases 01 to 11)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockMovement, StockReservation
from src.modules.inventory.public import (
    InsufficientStockError,
    InventoryContractError,
    PostedLine,
    StockOrigin,
    StockReference,
    StockShortage,
    post_production_completion,
    post_production_loss,
)

pytestmark = pytest.mark.anyio

REASON = "Produção OP-2026-084"


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def no_commit(db_session, monkeypatch):
    async def refuse() -> None:
        raise AssertionError("the inventory contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


async def _lines(db_session, item) -> list[StockMovement]:
    result = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    )
    return list(result)


async def _statuses(db_session, reference_id) -> set[str]:
    result = await db_session.scalars(
        select(StockReservation.status).where(StockReservation.reference_id == reference_id)
    )
    return set(result)


async def _ledger_count(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(StockMovement))


def _complete(db_session, ctx, production_scenario, **fields):
    values = {"output_item_id": production_scenario["molho"].id, "output_quantity": Decimal(15000), "reason": REASON}
    return post_production_completion(db_session, ctx, production_scenario["reference"], **(values | fields))


async def test_completion_posts_the_outgoing_lines_and_the_production_output(db_session, ctx, production_scenario, no_commit):
    """Case 01."""
    tomate, cebola, molho, reference = production_scenario["tomate"], production_scenario["cebola"], production_scenario["molho"], production_scenario["reference"]

    posting = await _complete(db_session, ctx, production_scenario)

    [_, tomate_out] = await _lines(db_session, tomate)
    [_, cebola_out] = await _lines(db_session, cebola)
    [output] = await _lines(db_session, molho)
    assert (tomate_out.movement_type, tomate_out.quantity, tomate_out.input_quantity, tomate_out.input_unit) == (
        "production_use",
        Decimal("-45000.0000"),
        Decimal("-45.000"),
        "kg",
    )
    assert (tomate_out.total_value, tomate_out.unit_cost, tomate_out.balance_after) == (
        Decimal("-360.00"),
        Decimal("0.00800000"),
        Decimal("5000.0000"),
    )
    assert (cebola_out.quantity, cebola_out.total_value, cebola_out.balance_after) == (
        Decimal("-3000.0000"),
        Decimal("-15.00"),
        Decimal("5000.0000"),
    )
    assert (output.movement_type, output.quantity, output.input_quantity, output.input_unit) == (
        "production_output",
        Decimal("15000.0000"),
        Decimal("15.000"),
        "l",
    )
    assert (output.total_value, output.unit_cost, output.average_cost_after, output.balance_after) == (
        Decimal("375.00"),
        Decimal("0.02500000"),
        Decimal("0.02500000"),
        Decimal("15000.0000"),
    )
    for line in (tomate_out, cebola_out, output):
        assert (line.origin, line.reference_id, line.reference_code, line.reason) == (
            "production",
            reference.id,
            "OP-2026-084",
            REASON,
        )
    assert await _statuses(db_session, reference.id) == {"consumed"}
    assert sorted(posting.lines, key=lambda line: line.item_id) == sorted(
        [
            PostedLine(item_id=tomate.id, quantity=Decimal(45000), total_value=Decimal("360.00"), unit_cost=Decimal("0.008")),
            PostedLine(item_id=cebola.id, quantity=Decimal(3000), total_value=Decimal("15.00"), unit_cost=Decimal("0.005")),
        ],
        key=lambda line: line.item_id,
    )
    assert [line.item_id for line in posting.lines] == sorted(line.item_id for line in posting.lines)
    assert (posting.total_value, posting.output_unit_cost) == (Decimal("375.00"), Decimal("0.025"))


async def test_the_output_average_follows_the_moving_average(db_session, ctx, production_scenario, with_cost):
    """Case 02."""
    await with_cost(production_scenario["molho"], 5000, "0.03")

    await _complete(db_session, ctx, production_scenario)

    output = (await _lines(db_session, production_scenario["molho"]))[-1]
    assert output.average_cost_after == Decimal("0.02625000")


async def test_a_physical_shortage_refuses_the_completion(db_session, ctx, production_scenario, add_movement):
    """Case 03."""
    await add_movement(production_scenario["tomate"], movement_type="waste", quantity="-10000")
    before = await _ledger_count(db_session)

    with pytest.raises(InsufficientStockError) as caught:
        await _complete(db_session, ctx, production_scenario)

    assert caught.value.shortages == [
        StockShortage(item_id=production_scenario["tomate"].id, required=Decimal(45000), available=Decimal("40000.0000"))
    ]
    assert await _ledger_count(db_session) == before
    assert await _statuses(db_session, production_scenario["reference"].id) == {"active"}


async def test_every_shortage_is_listed_by_item_id(db_session, ctx, production_scenario, add_movement):
    """Case 04."""
    await add_movement(production_scenario["tomate"], movement_type="waste", quantity="-10000")
    await add_movement(production_scenario["cebola"], movement_type="waste", quantity="-6000")

    with pytest.raises(InsufficientStockError) as caught:
        await _complete(db_session, ctx, production_scenario)

    assert [shortage.item_id for shortage in caught.value.shortages] == sorted(
        [production_scenario["tomate"].id, production_scenario["cebola"].id]
    )


async def test_a_semi_prepared_input_leaves_at_its_own_average(
    db_session, ctx, production_scenario, make_item, with_cost, make_reservation
):
    """Case 05 (production decision 6)."""
    caldo = await make_item(name="Caldo Base", kind="semi_prepared", base_unit="ml", unit="l")
    await with_cost(caldo, 5000, "0.02")
    reference = production_scenario["reference"]
    await make_reservation(caldo, quantity="2000", code=reference.code, reference_id=reference.id)

    posting = await _complete(db_session, ctx, production_scenario)

    caldo_out = (await _lines(db_session, caldo))[-1]
    assert caldo_out.total_value == Decimal("-40.00")
    assert posting.total_value == Decimal("415.00")


async def test_an_inactive_item_is_posted(db_session, ctx, production_scenario):
    """Case 06 (production decision 20)."""
    production_scenario["tomate"].is_active = False
    await db_session.flush()

    await _complete(db_session, ctx, production_scenario)

    assert (await _lines(db_session, production_scenario["tomate"]))[-1].movement_type == "production_use"


async def test_a_misuse_of_the_contract_is_refused(
    db_session, ctx, production_scenario, company_b, make_item, make_category, make_reservation
):
    """Case 07."""
    tomate, molho, reference = production_scenario["tomate"], production_scenario["molho"], production_scenario["reference"]
    released = await make_reservation(tomate, quantity="1", code="OP-2026-090", status="released")
    consumed = await make_reservation(tomate, quantity="1", code="OP-2026-091", status="consumed")
    other_category = await make_category(company_b, name="Secos")
    other_item = await make_item(company_b, category=other_category, name="Tomate")
    other_reservation = await make_reservation(other_item, quantity="1", code="OP-2026-001")
    other_output = await make_item(
        company_b, category=other_category, name="Molho", kind="semi_prepared", base_unit="ml", unit="l"
    )
    raw = await make_item(name="Farinha")

    def ref(reservation) -> StockReference:
        return StockReference(origin=StockOrigin.PRODUCTION, id=reservation.reference_id, code=reservation.reference_code)

    calls = [
        post_production_completion(db_session, ctx, ref(released), output_item_id=molho.id, output_quantity=Decimal(1), reason=None),
        post_production_completion(db_session, ctx, ref(consumed), output_item_id=molho.id, output_quantity=Decimal(1), reason=None),
        post_production_completion(
            db_session,
            ctx,
            StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-099"),
            output_item_id=molho.id,
            output_quantity=Decimal(1),
            reason=None,
        ),
        post_production_completion(
            db_session, ctx, ref(other_reservation), output_item_id=molho.id, output_quantity=Decimal(1), reason=None
        ),
        post_production_completion(
            db_session,
            ctx,
            StockReference(origin=StockOrigin.PRODUCTION, id=reference.id, code="OP-2026-085"),
            output_item_id=molho.id,
            output_quantity=Decimal(1),
            reason=None,
        ),
        _complete(db_session, ctx, production_scenario, output_item_id=raw.id),
        _complete(db_session, ctx, production_scenario, output_item_id=other_output.id),
        _complete(db_session, ctx, production_scenario, output_item_id=tomate.id),
        _complete(db_session, ctx, production_scenario, output_quantity=Decimal(0)),
        _complete(db_session, ctx, production_scenario, output_quantity=Decimal("1.5")),
        _complete(db_session, ctx, production_scenario, reason="x" * 501),
    ]
    before = await _ledger_count(db_session)

    for call in calls:
        with pytest.raises(InventoryContractError):
            await call

    assert await _ledger_count(db_session) == before
    assert await _statuses(db_session, reference.id) == {"active"}


async def test_a_second_completion_has_no_reservation_left(db_session, ctx, production_scenario):
    """Case 08."""
    await _complete(db_session, ctx, production_scenario)

    with pytest.raises(InventoryContractError):
        await _complete(db_session, ctx, production_scenario)


async def test_a_loss_posts_one_waste_line_per_reservation(db_session, ctx, production_scenario, no_commit):
    """Case 09."""
    reason = "Perda culposa · Queima: molho queimou no fundo"

    posting = await post_production_loss(db_session, ctx, production_scenario["reference"], reason=reason)

    [_, tomate_loss] = await _lines(db_session, production_scenario["tomate"])
    [_, cebola_loss] = await _lines(db_session, production_scenario["cebola"])
    assert (tomate_loss.movement_type, tomate_loss.total_value) == ("waste", Decimal("-360.00"))
    assert (cebola_loss.movement_type, cebola_loss.total_value) == ("waste", Decimal("-15.00"))
    for line in (tomate_loss, cebola_loss):
        assert (line.origin, line.reference_id, line.reference_code, line.reason) == (
            "production",
            production_scenario["reference"].id,
            "OP-2026-084",
            reason,
        )
    assert await _lines(db_session, production_scenario["molho"]) == []
    assert await _statuses(db_session, production_scenario["reference"].id) == {"consumed"}
    assert (posting.total_value, posting.output_unit_cost) == (Decimal("375.00"), None)


async def test_a_loss_with_a_shortage_or_without_a_reason_is_refused(db_session, ctx, production_scenario, add_movement):
    """Case 10."""
    with pytest.raises(InventoryContractError):
        await post_production_loss(db_session, ctx, production_scenario["reference"], reason="")
    await add_movement(production_scenario["tomate"], movement_type="waste", quantity="-10000")

    with pytest.raises(InsufficientStockError):
        await post_production_loss(db_session, ctx, production_scenario["reference"], reason="Perda culposa · Outro: caiu")


async def test_quantities_in_units(db_session, ctx, production_scenario, make_item, with_cost, make_reservation):
    """Case 11."""
    ovo = await make_item(name="Ovo", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(60))
    await with_cost(ovo, 30, "0.9")
    reference = production_scenario["reference"]
    await make_reservation(ovo, quantity="12.5", code=reference.code, reference_id=reference.id)

    await _complete(db_session, ctx, production_scenario)

    ovo_out = (await _lines(db_session, ovo))[-1]
    assert (ovo_out.input_quantity, ovo_out.input_unit, ovo_out.total_value) == (
        Decimal("-12.500"),
        "un",
        Decimal("-11.25"),
    )
