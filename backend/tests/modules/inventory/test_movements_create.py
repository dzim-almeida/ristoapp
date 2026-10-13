"""POST /api/v1/inventory/movements (Transactions 02 §4)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ITEMS_URL, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def filet(make_item, add_balance):
    """Filé mignon (base g, shown in kg): 45,500 g at R$ 0.0899/g (R$ 4,090.45)."""
    item = await make_item(name="Filé mignon", sku="PROD-0012")
    await add_balance(item, 45500, Decimal("0.0899"))
    return item


@pytest.fixture
def move(client, as_admin, filet):
    """POST a movement of the filet; body fields override the defaults."""

    async def post(movement_type: str, quantity: str = "10", unit: str = "kg", headers=None, **fields):
        body = {"movement_type": movement_type, "item_id": str(filet.id), "quantity": quantity, "unit": unit}
        return await client.post(URL, json=body | fields, headers=headers or as_admin)

    return post


async def _item(client, headers, item) -> dict:
    return (await client.get(f"{ITEMS_URL}/{item.id}", headers=headers)).json()["data"]


async def _lines(db_session, item) -> int:
    return await db_session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item.id))


async def test_purchase_by_unit_price(client, as_admin, filet, move):
    """Transactions 02 · case 01."""
    response = await move(
        "purchase",
        "15",
        cost={"unit_price": "100.00"},
        reason="Recebimento fornecedor JB",
        notes="Pedido #PO-3419",
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["quantity"], data["quantity_unit"], data["unit_cost"], data["total_value"], data["balance_after"]) == (
        "15.000",
        "kg",
        "100.0000",
        "1500.00",
        "60.500",
    )
    assert (data["movement_type"], data["actor_name"], data["reason"], data["notes"]) == (
        "purchase",
        "Admin A",
        "Recebimento fornecedor JB",
        "Pedido #PO-3419",
    )
    assert data["item"] == {
        "id": str(filet.id),
        "name": "Filé mignon",
        "sku": "PROD-0012",
        "category_name": "Secos",
        "unit": "kg",
    }
    item = await _item(client, as_admin, filet)
    assert (item["average_cost"], item["last_purchase_cost"]) == ("92.4041", "100.0000")


async def test_purchase_by_total_value(client, as_admin, filet, move):
    """Transactions 02 · case 02."""
    response = await move("purchase", "15", cost={"total_value": "1500.00"})

    data = response.json()["data"]
    assert (data["unit_cost"], data["total_value"], data["balance_after"]) == ("100.0000", "1500.00", "60.500")
    item = await _item(client, as_admin, filet)
    assert (item["average_cost"], item["last_purchase_cost"]) == ("92.4041", "100.0000")


@pytest.mark.parametrize("cost", [None, {"total_value": "1500.00", "unit_price": "100.00"}])
async def test_purchase_needs_exactly_one_cost(move, cost):
    """Transactions 02 · case 03."""
    fields = {} if cost is None else {"cost": cost}

    response = await move("purchase", "15", **fields)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_production_use_leaves_by_the_average_cost(client, as_admin, filet, move):
    """Transactions 02 · case 04."""
    response = await move("production_use", "10", reason="Requisição cozinha principal")

    data = response.json()["data"]
    assert (data["quantity"], data["total_value"], data["unit_cost"], data["balance_after"]) == (
        "-10.000",
        "-899.00",
        "89.9000",
        "35.500",
    )
    assert (await _item(client, as_admin, filet))["average_cost"] == "89.9000"


async def test_waste(move):
    """Transactions 02 · case 05."""
    response = await move("waste", "2.45", reason="Validade vencida")

    data = response.json()["data"]
    assert (data["movement_type"], data["balance_after"], data["reason"]) == ("waste", "43.050", "Validade vencida")


async def test_taking_the_whole_balance_empties_the_item(client, as_admin, filet, move):
    """Transactions 02 · case 06."""
    response = await move("production_use", "45.5", reason="Evento fechado")

    assert response.status_code == 201
    assert response.json()["data"]["balance_after"] == "0.000"
    assert (await _item(client, as_admin, filet))["stock_level"] == "out_of_stock"


async def test_more_than_the_balance_is_refused(move, db_session, filet):
    """Transactions 02 · case 07."""
    response = await move("production_use", "50", reason="Requisição")

    assert response.status_code == 409
    body = error(response)
    assert (body["code"], body["message"], body["field"]) == (
        "INSUFFICIENT_STOCK",
        "Saldo insuficiente. Disponível: 45,5 kg.",
        "quantity",
    )
    assert await _lines(db_session, filet) == 1


async def test_a_movement_in_grams_of_an_item_shown_in_kg(move):
    """Transactions 02 · case 08."""
    response = await move("production_use", "500", "g", reason="Requisição")

    data = response.json()["data"]
    assert (data["quantity"], data["quantity_unit"], data["balance_after"]) == ("-500.000", "g", "45.000")


async def test_a_unit_of_another_quantity_is_refused(move):
    """Transactions 02 · case 09."""
    response = await move("production_use", "500", "ml", reason="Requisição")

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("UNIT_NOT_ALLOWED", "unit")


@pytest.mark.parametrize("reason", [None, "  ab  ", "x" * 201])
async def test_outgoing_movements_need_a_reason(move, reason):
    """Transactions 02 · case 10."""
    fields = {} if reason is None else {"reason": reason}

    response = await move("production_use", "1", **fields)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_purchase_may_have_no_reason(move):
    """Transactions 02 · case 11."""
    response = await move("purchase", "1", cost={"unit_price": "90.00"})

    assert response.status_code == 201
    assert response.json()["data"]["reason"] is None


async def test_increase_adjustment_enters_the_average_but_not_the_last_purchase(client, as_admin, filet, move):
    """Transactions 02 · case 12."""
    response = await move(
        "stock_adjustment", "2", direction="increase", unit_price="95.00", reason="Sobra encontrada na contagem"
    )

    data = response.json()["data"]
    assert (data["quantity"], data["total_value"]) == ("2.000", "190.00")
    item = await _item(client, as_admin, filet)
    assert (item["average_cost"], item["last_purchase_cost"]) == ("90.1147", "89.9000")


async def test_increase_adjustment_needs_a_price(move):
    """Transactions 02 · case 13."""
    response = await move("stock_adjustment", "2", direction="increase", reason="Sobra na contagem")

    assert response.status_code == 422
    assert error(response)["details"][0]["field"] == "unit_price"


async def test_decrease_adjustment_leaves_by_the_average_cost(client, as_admin, filet, move):
    """Transactions 02 · case 14."""
    response = await move("stock_adjustment", "1", direction="decrease", reason="Falta na contagem")

    data = response.json()["data"]
    assert (data["quantity"], data["total_value"], data["unit_cost"]) == ("-1.000", "-89.90", "89.9000")
    assert (await _item(client, as_admin, filet))["average_cost"] == "89.9000"


async def test_decrease_adjustment_refuses_a_price(move):
    """Transactions 02 · case 15."""
    response = await move("stock_adjustment", "1", direction="decrease", unit_price="95.00", reason="Falta")

    assert response.status_code == 422
    assert error(response)["details"][0]["field"] == "unit_price"


async def test_decrease_adjustment_beyond_the_balance_is_refused(move):
    """Transactions 02 · case 16."""
    response = await move("stock_adjustment", "46", direction="decrease", reason="Falta na contagem")

    assert (response.status_code, error(response)["code"]) == (409, "INSUFFICIENT_STOCK")


@pytest.mark.parametrize("movement_type", ["initial_balance", "reversal"])
async def test_ledger_only_types_are_refused(move, movement_type):
    """Transactions 02 · case 17."""
    response = await move(movement_type, "1", reason="Tentativa")

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@pytest.mark.parametrize(("quantity", "unit"), [("0", "kg"), ("-1", "kg"), ("1.0001", "kg"), (1, "kg")])
async def test_invalid_quantities_are_refused(move, quantity, unit):
    """Transactions 02 · case 18."""
    response = await move("production_use", quantity, unit, reason="Requisição")

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_grams_and_milliliters_take_whole_quantities(move):
    """Transactions 02 · case 18 (revision 1)."""
    refused = await move("production_use", "500.5", "g", reason="Requisição")
    whole = await move("production_use", "500.000", "g", reason="Requisição")
    half_kg = await move("production_use", "0.5", "kg", reason="Requisição")

    assert refused.status_code == 422
    [detail] = error(refused)["details"]
    assert (detail["field"], detail["message"]) == ("quantity", "Em g e ml, informe a quantidade sem casas decimais.")
    assert (whole.status_code, half_kg.status_code) == (201, 201)


async def test_inactive_item_takes_no_movement(move, filet, db_session):
    """Transactions 02 · case 19."""
    filet.is_active = False
    await db_session.flush()

    response = await move("purchase", "1", cost={"unit_price": "90.00"})

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_INACTIVE")


async def test_item_of_another_company_is_not_found(client, as_admin, make_item, make_category, add_balance, company_b):
    """Transactions 02 · case 20."""
    item_b = await make_item(company_b, await make_category(company_b, name="Carnes"))
    await add_balance(item_b, 1000)
    body = {"movement_type": "production_use", "item_id": str(item_b.id), "quantity": "1", "unit": "g", "reason": "Uso"}

    response = await client.post(URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_cook_cannot_move_stock(move, as_cook):
    """Transactions 02 · case 21."""
    response = await move("production_use", "1", headers=as_cook, reason="Uso")

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_stockist_moves_stock_under_their_name(move, as_stockist):
    """Transactions 02 · case 22."""
    response = await move("production_use", "1", headers=as_stockist, reason="Requisição")

    assert response.status_code == 201
    assert response.json()["data"]["actor_name"] == "Estoquista A"


async def test_response_carries_the_code_and_no_reversal(move):
    """Transactions 02 · case 23."""
    data = (await move("purchase", "1", cost={"unit_price": "90.00"})).json()["data"]

    assert data["code"] == "MV-" + data["id"].replace("-", "")[:8].upper()
    assert (data["reversal_of"], data["reversed_by"], data["is_reversible"]) == (None, None, True)


async def test_blank_notes_become_null_and_long_notes_are_refused(move):
    """Transactions 02 · case 24."""
    blank = await move("purchase", "1", cost={"unit_price": "90.00"}, notes="   ")
    long = await move("purchase", "1", cost={"unit_price": "90.00"}, notes="x" * 1001)

    assert blank.json()["data"]["notes"] is None
    assert (long.status_code, error(long)["code"]) == (422, "VALIDATION_ERROR")
