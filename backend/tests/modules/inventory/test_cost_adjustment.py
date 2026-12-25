"""POST /api/v1/inventory/items/{item_id}/cost-adjustment (Inventory 60 §10, cases 1 to 15)."""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.main import app
from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, error

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"
REASON = "Preço da nota digitado errado"


def _url(item) -> str:
    return f"{ITEMS_URL}/{item.id if not isinstance(item, str) else item}/cost-adjustment"


@pytest.fixture
async def beans(make_item, with_cost):
    """10 kg at R$ 50.00/kg (R$ 500.00)."""
    item = await make_item(name="Feijão")
    await with_cost(item, 10000, "0.05")
    return item


@pytest.fixture
def adjust(client, as_admin):
    async def post(item, unit_cost: str, *, reason: str = REASON, headers=None):
        return await client.post(_url(item), json={"unit_cost": unit_cost, "reason": reason}, headers=headers or as_admin)

    return post


async def _lines(db_session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


async def _ledger_sum(db_session, item) -> Decimal:
    stmt = select(func.coalesce(func.sum(StockMovement.total_value), 0)).where(StockMovement.item_id == item.id)
    return Decimal(await db_session.scalar(stmt))


async def test_adjusting_down_changes_cost_and_value_not_the_balance(adjust, db_session, beans):
    """Case 1: R$ 50 -> R$ 40/kg; line 0 / -100.00; stock worth R$ 400.00."""
    response = await adjust(beans, "40.00")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["stock"], data["average_cost"], data["stock_value"]) == ("10.000", "40.0000", "400.00")
    *_, line = await _lines(db_session, beans)
    assert (line.movement_type, line.quantity, line.input_quantity, line.total_value) == (
        "cost_adjustment", 0, 0, Decimal("-100.00")
    )
    assert (line.unit_cost, line.average_cost_after, line.balance_after) == (Decimal("0.04"), Decimal("0.04"), 10000)
    assert (line.input_unit, line.applied_factor, line.reason) == ("kg", Decimal(1000), REASON)
    assert await _ledger_sum(db_session, beans) == Decimal("400.00")


async def test_adjusting_up_writes_a_positive_difference(adjust, db_session, beans):
    """Case 2."""
    response = await adjust(beans, "55.50")

    assert response.status_code == 200, response.text
    assert response.json()["data"]["stock_value"] == "555.00"
    *_, line = await _lines(db_session, beans)
    assert line.total_value == Decimal("55.00")


async def test_an_item_counted_in_units(adjust, db_session, make_item, with_cost):
    """Case 3: factor 1."""
    eggs = await make_item(name="Ovo", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(100))
    await with_cost(eggs, 30, "0.80")

    response = await adjust(eggs, "0.95")

    assert response.status_code == 200, response.text
    assert (response.json()["data"]["average_cost"], response.json()["data"]["stock_value"]) == ("0.9500", "28.50")
    *_, line = await _lines(db_session, eggs)
    assert (line.applied_factor, line.unit_cost, line.total_value) == (1, Decimal("0.95"), Decimal("4.50"))


async def test_the_cost_per_another_unit_of_the_same_quantity(client, as_admin, db_session, beans):
    """Inventory 60, revision 2: R$ 0.04/g is R$ 40/kg; the line keeps the unit it was typed in."""
    body = {"unit_cost": "0.04", "unit": "g", "reason": REASON}
    response = await client.post(_url(beans), json=body, headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["average_cost"], data["stock_value"]) == ("40.0000", "400.00")
    *_, line = await _lines(db_session, beans)
    assert (line.input_unit, line.applied_factor, line.unit_cost) == ("g", 1, Decimal("0.04"))
    assert await _ledger_sum(db_session, beans) == Decimal("400.00")


async def test_a_cost_per_kg_keeps_its_cents_on_an_item_kept_in_g(client, as_admin, db_session, make_item, with_cost):
    """Inventory 60, revision 2: R$ 10.85/kg is 0.01085/g, more places than a cost per g accepts."""
    salt = await make_item(name="Sal", unit="g")
    await with_cost(salt, 10000, "0.05")
    body = {"unit_cost": "10.85", "unit": "kg", "reason": REASON}
    response = await client.post(_url(salt), json=body, headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["stock_value"] == "108.50"
    *_, line = await _lines(db_session, salt)
    assert (line.input_unit, line.unit_cost) == ("kg", Decimal("0.01085"))


async def test_a_unit_of_another_quantity_is_refused(client, as_admin, db_session, beans):
    """Inventory 60, revision 2."""
    body = {"unit_cost": "10.00", "unit": "ml", "reason": REASON}
    response = await client.post(_url(beans), json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "UNIT_NOT_ALLOWED")
    assert len(await _lines(db_session, beans)) == 1


async def test_no_stock_but_history(adjust, db_session, beans, add_movement):
    """Case 4: the line is worth zero; the item gets the new cost."""
    await add_movement(
        beans, movement_type="production_use", quantity="-10000", reason="Requisição",
        total_value=Decimal("-500.00"), unit_cost=Decimal("0.05"), average_cost_after=Decimal("0.05"),
    )  # fmt: skip

    response = await adjust(beans, "42.00")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["stock"], data["average_cost"], data["stock_value"]) == ("0.000", "42.0000", "0.00")
    *_, line = await _lines(db_session, beans)
    assert (line.movement_type, line.total_value, line.balance_after) == ("cost_adjustment", Decimal("0.00"), 0)


async def test_an_item_without_any_line(adjust, db_session, make_item):
    """Case 5: it stops being newly created (D4)."""
    item = await make_item(name="Lentilha")

    response = await adjust(item, "12.00")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["average_cost"], data["stock_value"], data["is_newly_created"]) == ("12.0000", "0.00", False)
    [line] = await _lines(db_session, item)
    assert (line.total_value, line.unit_cost) == (Decimal("0.00"), Decimal("0.012"))


async def test_the_same_cost_writes_nothing(adjust, db_session, beans):
    """Case 6."""
    response = await adjust(beans, "50.00")

    assert response.status_code == 200, response.text
    assert response.json()["data"]["average_cost"] == "50.0000"
    assert len(await _lines(db_session, beans)) == 1


async def test_a_purchase_after_weighs_from_the_adjusted_cost(client, as_admin, adjust, beans):
    """Case 7: 10 kg at R$ 40 + 10 kg at R$ 60 = R$ 50/kg."""
    await adjust(beans, "40.00")
    body = {"movement_type": "purchase", "item_id": str(beans.id), "quantity": "10", "unit": "kg", "cost": {"total_value": "600.00"}}
    assert (await client.post(MOVEMENTS_URL, json=body, headers=as_admin)).status_code == 201

    data = (await client.get(f"{ITEMS_URL}/{beans.id}", headers=as_admin)).json()["data"]
    assert (data["average_cost"], data["stock_value"]) == ("50.0000", "1000.00")


async def test_an_outgoing_line_after_leaves_at_the_adjusted_cost(client, as_admin, adjust, beans):
    """Case 8."""
    await adjust(beans, "40.00")
    body = {"movement_type": "production_use", "item_id": str(beans.id), "quantity": "2", "unit": "kg", "reason": "Requisição"}
    response = await client.post(MOVEMENTS_URL, json=body, headers=as_admin)

    assert response.status_code == 201, response.text
    assert response.json()["data"]["total_value"] == "-80.00"


@pytest.fixture
def purchase(client, admin_password, beans):
    async def post(kg: str, total: str) -> dict:
        body = {"movement_type": "purchase", "item_id": str(beans.id), "quantity": kg, "unit": "kg", "cost": {"total_value": total}}
        response = await client.post(MOVEMENTS_URL, json=body, headers=admin_password["headers"])
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return post


async def _reverse(client, admin_password, movement_id):
    return await client.post(
        f"{MOVEMENTS_URL}/{movement_id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Compra lançada em duplicidade"},
        headers=admin_password["headers"],
    )


async def test_reversing_a_purchase_before_the_adjustment_keeps_the_adjusted_cost(
    client, admin_password, adjust, purchase, beans
):
    """Case 9."""
    bought = await purchase("10", "700.00")  # 20 kg at R$ 60/kg
    await adjust(beans, "45.00", headers=admin_password["headers"])

    response = await _reverse(client, admin_password, bought["id"])

    assert response.status_code == 201, response.text
    data = (await client.get(f"{ITEMS_URL}/{beans.id}", headers=admin_password["headers"])).json()["data"]
    assert (data["stock"], data["average_cost"]) == ("10.000", "45.0000")


async def test_reversing_a_purchase_after_the_adjustment_goes_back_to_it(
    client, admin_password, adjust, purchase, beans
):
    """Case 10."""
    await adjust(beans, "40.00", headers=admin_password["headers"])
    bought = await purchase("10", "600.00")  # R$ 50/kg on average

    response = await _reverse(client, admin_password, bought["id"])

    assert response.status_code == 201, response.text
    data = (await client.get(f"{ITEMS_URL}/{beans.id}", headers=admin_password["headers"])).json()["data"]
    assert (data["stock"], data["average_cost"], data["stock_value"]) == ("10.000", "40.0000", "400.00")


async def test_reversing_the_first_purchase_after_an_adjustment_without_stock(
    client, admin_password, adjust, make_item
):
    """Decision 7: without stock the purchase sets the cost; reversing it gives the adjusted cost back."""
    item = await make_item(name="Grão-de-bico")
    await adjust(item, "30.00", headers=admin_password["headers"])
    body = {"movement_type": "purchase", "item_id": str(item.id), "quantity": "5", "unit": "kg", "cost": {"total_value": "200.00"}}
    bought = (await client.post(MOVEMENTS_URL, json=body, headers=admin_password["headers"])).json()["data"]

    response = await _reverse(client, admin_password, bought["id"])

    assert response.status_code == 201, response.text
    data = (await client.get(f"{ITEMS_URL}/{item.id}", headers=admin_password["headers"])).json()["data"]
    assert (data["stock"], data["average_cost"]) == ("0.000", "30.0000")


async def test_a_stockist_adjusts_and_a_cook_cannot(adjust, as_stockist, as_cook, beans):
    """Case 11."""
    assert (await adjust(beans, "41.00", headers=as_stockist)).status_code == 200
    response = await adjust(beans, "42.00", headers=as_cook)
    assert response.status_code == 403


async def test_refusals(adjust, make_item, with_cost, company_b, beans):
    """Case 12: inactive, produced, another company."""
    inactive = await make_item(name="Arroz velho", is_active=False)
    produced = await make_item(name="Molho base", kind="semi_prepared")
    other = await make_item(company_b, name="Feijão B")

    for item, status, code in (
        (inactive, 409, "ITEM_INACTIVE"),
        (produced, 409, "SEMI_PREPARED_MANAGED_BY_RECIPE"),
        (other, 404, "ITEM_NOT_FOUND"),
        (str(uuid.uuid4()), 404, "ITEM_NOT_FOUND"),
    ):
        response = await adjust(item, "10.00")
        assert (response.status_code, error(response)["code"]) == (status, code)


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"unit_cost": "0", "reason": REASON}, "unit_cost"),
        ({"unit_cost": "-1.00", "reason": REASON}, "unit_cost"),
        ({"unit_cost": "1.00001", "reason": REASON}, "unit_cost"),
        ({"unit_cost": 40.0, "reason": REASON}, "unit_cost"),
        ({"unit_cost": "40.00"}, "reason"),
        ({"unit_cost": "40.00", "reason": "  ab  "}, "reason"),
        ({"unit_cost": "40.00", "reason": "x" * 201}, "reason"),
        ({"unit_cost": "40.00", "reason": REASON, "quantity": "1"}, "quantity"),
    ],
)
async def test_invalid_fields(client, as_admin, db_session, beans, body, field):
    """Case 13."""
    response = await client.post(_url(beans), json=body, headers=as_admin)

    assert response.status_code == 422, response.text
    assert field in [detail["field"] for detail in error(response)["details"]]
    assert len(await _lines(db_session, beans)) == 1


async def test_two_adjustments_at_once(committed_company, item_payload):
    """Case 14: both written in order; the ledger still sums to the stock value."""
    admin, factory = committed_company["admin"], committed_company["factory"]
    body = item_payload(
        category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id),
        packages=[], initial_stock={"quantity": "10", "unit": "kg"}, initial_cost={"total_value": "500.00"},
    )  # fmt: skip
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post(ITEMS_URL, json=body, headers=admin)
        assert created.status_code == 201, created.text
        item_id = created.json()["data"]["id"]
        responses = await asyncio.gather(
            *(
                client.post(_url(item_id), json={"unit_cost": cost, "reason": REASON}, headers=admin)
                for cost in ("40.00", "60.00")
            )
        )
        final = (await client.get(f"{ITEMS_URL}/{item_id}", headers=admin)).json()["data"]

    assert [response.status_code for response in responses] == [200, 200]
    async with factory() as session:
        lines = list(
            await session.scalars(
                select(StockMovement).where(StockMovement.item_id == uuid.UUID(item_id)).order_by(StockMovement.entry_number)
            )
        )
    initial, first, second = lines
    assert {first.unit_cost, second.unit_cost} == {Decimal("0.04"), Decimal("0.06")}
    # The second line weighs from the first: one difference of +/-100.00 and one of +/-200.00
    assert sorted(abs(line.total_value) for line in (first, second)) == [Decimal("100.00"), Decimal("200.00")]
    assert sum(line.total_value for line in lines) == Decimal(final["stock_value"])
    assert Decimal(final["average_cost"]) == second.unit_cost * 1000


@pytest.mark.parametrize(
    "fields",
    [
        {"quantity": "1000", "input_quantity": Decimal(0)},
        {"input_quantity": Decimal(1)},
        {"total_value": None},
        {"unit_cost": Decimal("0.05")},  # differs from average_cost_after
        {"reason": None},
        {"origin": "production", "reference_id": uuid.uuid4(), "reference_code": "OP-1"},
    ],
)
async def test_the_shape_of_the_line_is_enforced(db_session, add_movement, beans, fields):
    """Case 15: a direct INSERT outside §6.1 is a CheckViolation."""
    values = {
        "movement_type": "cost_adjustment", "quantity": "0", "input_quantity": Decimal(0), "input_unit": "kg",
        "applied_factor": Decimal(1000), "total_value": Decimal("-100.00"), "unit_cost": Decimal("0.04"),
        "average_cost_after": Decimal("0.04"), "reason": REASON,
    }  # fmt: skip
    with pytest.raises(IntegrityError) as raised:
        async with db_session.begin_nested():
            await add_movement(beans, **(values | fields))
    assert "ck_stock_movements_" in str(raised.value)


async def test_a_well_formed_line_is_accepted_and_zero_stays_refused_for_other_types(db_session, add_movement, beans):
    """Case 15, the other side: the shape lets the line in; quantity zero is still refused elsewhere."""
    await add_movement(
        beans, movement_type="cost_adjustment", quantity="0", input_quantity=Decimal(0), input_unit="kg",
        applied_factor=Decimal(1000), total_value=Decimal("-100.00"), unit_cost=Decimal("0.04"),
        average_cost_after=Decimal("0.04"), reason=REASON,
    )  # fmt: skip
    with pytest.raises(IntegrityError, match="ck_stock_movements_quantity_not_zero"):
        async with db_session.begin_nested():
            await add_movement(beans, movement_type="purchase", quantity="0", input_quantity=Decimal(0))
