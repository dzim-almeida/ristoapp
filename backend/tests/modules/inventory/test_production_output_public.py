"""The Entrada of a completed order by the public contract (Inventory 31 §10)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.inventory.public import (
    EstimateLine,
    InventoryContractError,
    LabelUseRequest,
    LotRequest,
    PortioningKind,
    StockOrigin,
    StockReference,
    post_production_output,
    use_label,
)
from tests.modules.inventory.conftest import assert_lot_invariants
from tests.modules.inventory.label_helpers import legacy_return
from tests.modules.inventory.test_label_use_api import assert_labels_match

pytestmark = pytest.mark.anyio


@pytest.fixture
async def scene(make_item, with_cost, make_conservation_mode):
    """Tomate 50 kg at 8/kg, Cebola 8 kg at 5/kg, Molho (ml) without lines, and an order."""
    tomato = await make_item(name="Tomate")
    onion = await make_item(name="Cebola")
    await with_cost(tomato, 50000, "0.008")
    await with_cost(onion, 8000, "0.005")
    sauce = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    mode = await make_conservation_mode(name="Refrigerado OP")
    return {
        "tomato": tomato, "onion": onion, "sauce": sauce, "mode": mode,
        "reference": StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-300"),
    }  # fmt: skip


@pytest.fixture
async def base(make_item, make_lot):
    """Base (semi): 5 kg in 10 portions, expiring in 20 h, and 5 kg whole, expiring in 40 h."""
    item = await make_item(name="Base", kind="semi_prepared")
    return {
        "item": item,
        "portioned": await make_lot(item, code="OP-2026-310", quantity=5000, portions=(10, "500"), expires_in=20, cost="0.0128"),
        "whole": await make_lot(item, code="OP-2026-311", quantity=5000, expires_in=40, cost="0.0128"),
    }


def lot_request(mode, *, portions: tuple[str, int] | None = None, **fields) -> LotRequest:
    values = {
        "conservation_mode_id": mode.id, "conservation_mode_name": mode.name, "temperature_range": mode.temperature_range,
        "shelf_life_hours": 72, "produced_at": datetime.now(UTC),
        "portioning": PortioningKind.PORTIONS if portions else PortioningKind.WHOLE,
        "portion_quantity": Decimal(portions[0]) if portions else None, "portion_count": portions[1] if portions else None,
    }  # fmt: skip
    return LotRequest(**(values | fields))


def complete(session, ctx, scene, uses, quantity="15000", **fields):
    values = {
        "output_item_id": scene["sauce"].id, "output_quantity": Decimal(quantity), "lot": lot_request(scene["mode"]),
        "estimate": [EstimateLine(item_id=item.id, quantity=Decimal(amount)) for item, amount in uses],
        "reason": "Produção de Molho",
    }  # fmt: skip
    return post_production_output(session, ctx, scene["reference"], **(values | fields))


async def lines(session, item=None) -> list[StockMovement]:
    stmt = select(StockMovement).order_by(StockMovement.entry_number)
    return list(await session.scalars(stmt.where(StockMovement.item_id == item.id) if item else stmt))


async def take(session, ctx, lot, reference, number: int = 1):
    out = await use_label(session, ctx, LabelUseRequest(lot_id=lot.id, portion_number=number), reference=reference)
    return {"id": str(out.id)}


async def test_the_entry_at_the_recipe_cost(db_session, count_ctx, scene):
    """Case 01 (decision 84): 45 kg × 8 + 3 kg × 5 = 375 over 12 L; nothing leaves."""
    before = len(await lines(db_session))

    output = await complete(db_session, count_ctx, scene, [(scene["tomato"], 45000), (scene["onion"], 3000)], quantity="12000")

    assert (output.total_value, output.output_unit_cost, output.missing_cost) == (Decimal("375.00"), Decimal("0.03125000"), False)
    assert [(line.unit_cost, line.total_value) for line in output.lines] == [
        (Decimal("0.008"), Decimal("360.00")), (Decimal("0.005"), Decimal("15.00")),
    ]  # fmt: skip
    assert len(await lines(db_session)) == before + 1
    [entry] = await lines(db_session, scene["sauce"])
    assert (entry.movement_type, entry.quantity, entry.total_value, entry.average_cost_after, entry.balance_after) == (
        "production_output", Decimal(12000), Decimal("375.00"), Decimal("0.03125"), Decimal(12000),
    )  # fmt: skip
    assert (entry.lot_id, entry.reference_code, entry.reason) == (output.lot.id, "OP-2026-300", "Produção de Molho")
    await assert_lot_invariants(db_session, scene["sauce"])


async def test_without_balance_and_without_cost(db_session, count_ctx, scene, make_item, add_movement):
    """Case 02 (decisions 84 and 88)."""
    await add_movement(
        scene["tomato"], movement_type="stock_adjustment", reason="Contagem", quantity="-50000", average_cost_after=Decimal("0.008")
    )
    never = await make_item(name="Nunca comprado")

    output = await complete(db_session, count_ctx, scene, [(scene["tomato"], 8000), (never, 500)], quantity="8000")

    assert [(line.unit_cost, line.total_value) for line in output.lines] == [(Decimal("0.008"), Decimal("64.00")), (None, Decimal("0.00"))]
    assert (output.total_value, output.missing_cost) == (Decimal("64.00"), True)


async def test_no_cost_at_all(db_session, count_ctx, scene, make_item):
    """Case 02: the Entrada has a zero cost, never none."""
    never = await make_item(name="Nunca comprado")

    output = await complete(db_session, count_ctx, scene, [(never, 500)])

    [entry] = await lines(db_session, scene["sauce"])
    assert (output.output_unit_cost, entry.total_value, entry.average_cost_after) == (Decimal(0), Decimal(0), Decimal(0))


async def test_a_semi_prepared_enters_the_cost(db_session, count_ctx, scene, base):
    """Case 03."""
    output = await complete(db_session, count_ctx, scene, [(base["item"], 1000)], quantity="1000")

    assert output.total_value == Decimal("12.80")


async def test_cents_per_line(db_session, count_ctx, scene, make_item, with_cost):
    """Case 04: 0.005 rounds up, line by line."""
    pepper, salt = await make_item(name="Pimenta"), await make_item(name="Sal")
    for item in (pepper, salt):
        await with_cost(item, 1000, "0.005")

    output = await complete(db_session, count_ctx, scene, [(pepper, 1), (salt, 1)])

    assert [line.total_value for line in output.lines] == [Decimal("0.01")] * 2 and output.total_value == Decimal("0.02")


async def test_the_period_comes_from_the_labels_left(db_session, count_ctx, scene, base):
    """Case 05 (decision 91)."""
    short = await take(db_session, count_ctx, base["portioned"], scene["reference"])
    await take(db_session, count_ctx, base["whole"], scene["reference"])
    await legacy_return(db_session, short)  # the label came back before the reversal route existed

    output = await complete(db_session, count_ctx, scene, [(base["item"], 1000)])

    assert (output.lot.expires_at, output.lot.limited_by.code) == (base["whole"].expires_at, "OP-2026-311")
    assert output.lot.origin_unlotted is False


async def test_the_shortest_of_the_labels(db_session, count_ctx, scene, base):
    for lot in (base["portioned"], base["whole"]):
        await take(db_session, count_ctx, lot, scene["reference"])

    output = await complete(db_session, count_ctx, scene, [(base["item"], 1000)])

    assert (output.lot.expires_at, output.lot.limited_by.code) == (base["portioned"].expires_at, "OP-2026-310")


@pytest.mark.parametrize("case", ["raw only", "not read", "read", "returned", "other semi"])
async def test_origin_not_informed(db_session, count_ctx, scene, base, make_item, case):
    """Case 06 (decision 91, D3)."""
    estimate = [(scene["tomato"], 100)] if case == "raw only" else [(scene["tomato"], 100), (base["item"], 1000)]
    if case in ("read", "returned", "other semi"):
        use = await take(db_session, count_ctx, base["portioned"], scene["reference"])
        if case == "returned":
            await legacy_return(db_session, use)
    if case == "other semi":
        estimate.append((await make_item(name="Outro semi", kind="semi_prepared"), 10))

    output = await complete(db_session, count_ctx, scene, estimate)

    assert output.lot.origin_unlotted is (case in ("not read", "returned", "other semi"))


async def test_portions_date_and_device(db_session, count_ctx, scene):
    """Case 07 (decisions 121 and 130)."""
    produced_at = datetime.now(UTC) - timedelta(minutes=3)
    device = uuid.uuid4()
    request = lot_request(scene["mode"], portions=("2000", 7), produced_at=produced_at)

    output = await complete(db_session, count_ctx, scene, [(scene["tomato"], 100)], lot=request, device_id=device)

    [entry] = await lines(db_session, scene["sauce"])
    assert (entry.effective_at, entry.device_id) == (produced_at, str(device))
    lot = await db_session.get(StockLot, output.lot.id)
    assert (lot.balance, lot.remainder_quantity) == (Decimal(15000), Decimal(1000))
    await assert_labels_match(db_session, lot)


async def test_refusals(db_session, count_ctx, scene, make_item, make_category, company_b):
    """Case 08."""
    category_b = await make_category(company_b, name="Secos B")
    other = await make_item(name="Tomate B", company=company_b, category=category_b)
    sauce_b = await make_item(name="Molho B", kind="semi_prepared", company=company_b, category=category_b)
    tomato = scene["tomato"]
    before = len(await lines(db_session))
    cases = [
        {"estimate": []},
        {"estimate": [EstimateLine(tomato.id, Decimal(1)), EstimateLine(tomato.id, Decimal(2))]},
        {"estimate": [EstimateLine(tomato.id, Decimal(0))]},
        {"estimate": [EstimateLine(other.id, Decimal(1))]},
        {"estimate": [EstimateLine(uuid.uuid4(), Decimal(1))]},
        {"estimate": [EstimateLine(scene["sauce"].id, Decimal(1))]},
        {"output_item_id": sauce_b.id},
        {"output_item_id": scene["onion"].id},
        {"output_quantity": Decimal(0)},
        {"output_quantity": Decimal("0.5")},
        {"reason": "x" * 501},
    ]
    for case in cases:
        with pytest.raises(InventoryContractError):
            await complete(db_session, count_ctx, scene, [(tomato, 1)], **case)  # `case` wins
    assert len(await lines(db_session)) == before
    assert await db_session.scalar(select(func.count()).select_from(StockLot)) == 0


async def test_no_commit(db_session, count_ctx, scene):
    """Case 09."""
    sauce_id = scene["sauce"].id
    nested = await db_session.begin_nested()
    await complete(db_session, count_ctx, scene, [(scene["tomato"], 100)])
    await nested.rollback()

    assert await db_session.scalar(select(func.count()).where(StockMovement.item_id == sauce_id)) == 0


async def test_the_inputs_of_the_lot(client, as_admin, db_session, count_ctx, scene, base):
    """Case 10: net of what came back (a return of the old history)."""
    returned = await take(db_session, count_ctx, base["portioned"], scene["reference"], 1)
    await legacy_return(db_session, returned)
    await take(db_session, count_ctx, base["portioned"], scene["reference"], 2)
    await take(db_session, count_ctx, base["whole"], scene["reference"])
    output = await complete(db_session, count_ctx, scene, [(scene["tomato"], 100), (base["item"], 1000)])

    data = (await client.get(f"/api/v1/inventory/lots/{output.lot.id}/inputs", headers=as_admin)).json()["data"]

    assert [(row["item"]["name"], row["quantity"]) for row in data] == [("Base", "5.500")]
    assert [(entry["lot"]["code"], entry["quantity"]) for entry in data[0]["lots"]] == [("OP-2026-310", "0.500"), ("OP-2026-311", "5.000")]


async def test_everything_given_back_is_not_an_input(client, as_admin, db_session, count_ctx, scene, base):
    """Case 10."""
    use = await take(db_session, count_ctx, base["portioned"], scene["reference"])
    await legacy_return(db_session, use)
    output = await complete(db_session, count_ctx, scene, [(base["item"], 1000)])

    data = (await client.get(f"/api/v1/inventory/lots/{output.lot.id}/inputs", headers=as_admin)).json()["data"]

    assert data == []
