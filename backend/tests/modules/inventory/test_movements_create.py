"""POST /api/v1/inventory/movements (Transactions 02 §4)."""

import uuid
from datetime import UTC, datetime, timedelta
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
        "kind": "raw",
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


async def test_a_movement_in_grams_of_an_item_shown_in_kg(move):
    """Transactions 02 · case 08."""
    response = await move("purchase", "500", "g", cost={"unit_price": "0.09"})

    data = response.json()["data"]
    assert (data["quantity"], data["quantity_unit"], data["balance_after"]) == ("500.000", "g", "46.000")


async def test_a_unit_of_another_quantity_is_refused(move):
    """Transactions 02 · case 09."""
    response = await move("purchase", "500", "ml", cost={"unit_price": "0.09"})

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("UNIT_NOT_ALLOWED", "unit")


async def test_a_purchase_may_have_no_reason(move):
    """Transactions 02 · case 11."""
    response = await move("purchase", "1", cost={"unit_price": "90.00"})

    assert response.status_code == 201
    assert response.json()["data"]["reason"] is None


@pytest.mark.parametrize("movement_type", ["initial_balance", "reversal"])
async def test_ledger_only_types_are_refused(move, movement_type):
    """Transactions 02 · case 17."""
    response = await move(movement_type, "1", reason="Tentativa")

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@pytest.mark.parametrize(("quantity", "unit"), [("0", "kg"), ("-1", "kg"), ("1.0001", "kg"), (1, "kg")])
async def test_invalid_quantities_are_refused(move, quantity, unit):
    """Transactions 02 · case 18."""
    response = await move("purchase", quantity, unit, cost={"unit_price": "90.00"})

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_grams_and_milliliters_take_whole_quantities(move):
    """Transactions 02 · case 18 (revision 1)."""
    refused = await move("purchase", "500.5", "g", cost={"unit_price": "0.09"})
    whole = await move("purchase", "500.000", "g", cost={"unit_price": "0.09"})
    half_kg = await move("purchase", "0.5", "kg", cost={"unit_price": "90.00"})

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
    body = {"movement_type": "purchase", "item_id": str(item_b.id), "quantity": "1", "unit": "g", "cost": {"unit_price": "1"}}

    response = await client.post(URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_cook_cannot_move_stock(move, as_cook):
    """Transactions 02 · case 21."""
    response = await move("purchase", "1", headers=as_cook, cost={"unit_price": "90.00"})

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_stockist_moves_stock_under_their_name(move, as_stockist):
    """Transactions 02 · case 22."""
    response = await move("purchase", "1", headers=as_stockist, cost={"unit_price": "90.00"})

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


# --- entry by package (Transactions 08) -----------------------------------------------------------


@pytest.fixture
async def box(make_package, filet):
    """"Caixa 12 kg" of the filet: 12,000 g per box."""
    return await make_package(filet, name="Caixa 12 kg", factor="12000")


async def test_purchase_by_package(client, as_admin, filet, box, move, db_session):
    """Transactions 08 · case 26."""
    response = await move("purchase", "2", unit=None, package_id=str(box.id), cost={"unit_price": "1080.00"})

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (
        data["quantity"],
        data["quantity_unit"],
        data["stock_quantity"],
        data["unit_cost"],
        data["total_value"],
        data["balance_after"],
    ) == ("2.000", "Caixa 12 kg", "24.000", "1080.0000", "2160.00", "69.500")
    line = await db_session.get(StockMovement, data["id"])
    assert (line.input_unit, line.package_id, line.applied_factor, line.quantity) == (
        None,
        box.id,
        Decimal("12000.0000"),
        Decimal("24000.0000"),
    )
    item = await _item(client, as_admin, filet)
    assert (item["average_cost"], item["last_purchase_cost"]) == ("89.9345", "90.0000")
    assert [package["in_use"] for package in item["packages"]] == [True]


async def test_purchase_by_package_and_total_value(client, as_admin, filet, box, move):
    """Transactions 08 · case 27."""
    response = await move("purchase", "2", unit=None, package_id=str(box.id), cost={"total_value": "2160.00"})

    data = response.json()["data"]
    assert (data["unit_cost"], data["total_value"], data["balance_after"]) == ("1080.0000", "2160.00", "69.500")
    item = await _item(client, as_admin, filet)
    assert (item["average_cost"], item["last_purchase_cost"]) == ("89.9345", "90.0000")


async def test_purchase_takes_a_unit_or_a_package(box, move):
    """Transactions 08 · case 28."""
    both = await move("purchase", "2", package_id=str(box.id), cost={"unit_price": "1080.00"})
    neither = await move("purchase", "2", unit=None, cost={"unit_price": "1080.00"})

    assert [(detail["field"], detail["message"]) for detail in error(both)["details"]] == [
        ("package_id", "Informe a unidade ou a embalagem, não as duas.")
    ]
    assert [(detail["field"], detail["message"]) for detail in error(neither)["details"]] == [
        ("unit", "Informe a unidade ou a embalagem.")
    ]


async def test_packages_are_counted_whole(box, move):
    """Transactions 08 · case 29."""
    half = await move("purchase", "1.5", unit=None, package_id=str(box.id), cost={"unit_price": "1080.00"})
    whole = await move("purchase", "2.000", unit=None, package_id=str(box.id), cost={"unit_price": "1080.00"})

    assert half.status_code == 422
    [detail] = error(half)["details"]
    assert (detail["field"], detail["message"]) == (
        "quantity",
        "Informe a quantidade de embalagens sem casas decimais.",
    )
    assert whole.status_code == 201


async def test_package_of_another_item_or_company_is_not_found(
    move, filet, make_item, make_package, make_category, company_b, db_session
):
    """Transactions 08 · case 30."""
    rice = await make_item(name="Arroz agulhinha", sku="SEC-0001")
    other_item = await make_package(rice, name="Fardo", factor="5000")
    other_company = await make_package(
        await make_item(company=company_b, category=await make_category(company_b, name="Carnes"), sku="B-0001"),
        name="Caixa",
        factor="12000",
    )

    for package_id in (other_item.id, other_company.id, uuid.uuid4()):
        response = await move("purchase", "1", unit=None, package_id=str(package_id), cost={"unit_price": "90.00"})
        assert (response.status_code, error(response)["code"]) == (404, "PACKAGE_NOT_FOUND")
    assert await _lines(db_session, filet) == 1


async def test_inactive_package_takes_no_entry(move, filet, make_package, db_session):
    """Transactions 08 · case 31."""
    old = await make_package(filet, name="Fardo antigo", factor="5000", is_active=False)

    response = await move("purchase", "1", unit=None, package_id=str(old.id), cost={"unit_price": "90.00"})

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        409,
        "PACKAGE_INACTIVE",
        "package_id",
    )
    assert await _lines(db_session, filet) == 1


async def test_inactive_item_comes_before_the_package(move, filet, box, db_session):
    """Transactions 08 · case 32."""
    filet.is_active = False
    await db_session.flush()

    response = await move("purchase", "1", unit=None, package_id=str(box.id), cost={"unit_price": "90.00"})

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_INACTIVE")


async def test_a_package_quantity_must_be_exact_in_the_base_unit(
    move, filet, make_item, make_package, client, as_admin
):
    """Transactions 08 · case 33."""
    jar = await make_package(filet, name="Pote", factor="333.3333")
    eggs = await make_item(name="Ovos", sku="OVO-0001", base_unit="un", unit="un")
    bundle = await make_package(eggs, name="Fardo", factor="2.5005")

    jars = await move("purchase", "3", unit=None, package_id=str(jar.id), cost={"unit_price": "30.00"})
    one = await client.post(
        URL,
        json={
            "movement_type": "purchase",
            "item_id": str(eggs.id),
            "quantity": "1",
            "package_id": str(bundle.id),
            "cost": {"unit_price": "10.00"},
        },
        headers=as_admin,
    )
    two = await client.post(
        URL,
        json={
            "movement_type": "purchase",
            "item_id": str(eggs.id),
            "quantity": "2",
            "package_id": str(bundle.id),
            "cost": {"unit_price": "10.00"},
        },
        headers=as_admin,
    )

    for refused in (jars, one):
        assert (refused.status_code, error(refused)["code"], error(refused)["field"]) == (
            422,
            "PACKAGE_QUANTITY_NOT_EXACT",
            "quantity",
        )
    assert two.status_code == 201, two.text
    assert two.json()["data"]["stock_quantity"] == "5.001"


async def test_a_new_factor_applies_to_later_entries_only(client, as_admin, filet, box, move, db_session):
    """Transactions 08 · case 35."""
    first = await move("purchase", "2", unit=None, package_id=str(box.id), cost={"unit_price": "1080.00"})
    changed = await client.patch(
        f"{ITEMS_URL}/{filet.id}/packages/{box.id}", json={"factor": {"quantity": "10", "unit": "kg"}}, headers=as_admin
    )
    second = await move("purchase", "1", unit=None, package_id=str(box.id), cost={"unit_price": "900.00"})

    assert changed.status_code == 200, changed.text
    lines = [await db_session.get(StockMovement, response.json()["data"]["id"]) for response in (first, second)]
    assert [line.applied_factor for line in lines] == [Decimal("12000.0000"), Decimal("10000.0000")]
    assert second.json()["data"]["balance_after"] == "79.500"


async def test_stock_quantity_is_in_the_display_unit(move):
    """Transactions 08 · case 36 (revision 1)."""
    response = await move("purchase", "500", "g", cost={"unit_price": "0.09"})

    assert response.json()["data"]["stock_quantity"] == "0.500"


# --- Saída, Perda and Ajuste are back (Inventory 40 §10, cases 01 to 08; count decisions 149 and 164) ---


@pytest.fixture
async def tomato(make_item, with_cost):
    """10 kg at R$ 8,00/kg."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    return item


def manual(client, headers, item, movement_type: str, quantity: str = "1", unit: str = "kg", **fields):
    body = {"movement_type": movement_type, "item_id": str(item.id), "quantity": quantity, "unit": unit}
    return client.post(URL, json=body | fields, headers=headers)


async def written(db_session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    return list(await db_session.scalars(stmt))


async def test_an_exit_takes_the_average_cost_now(client, as_admin, db_session, tomato):
    """Inventory 40 · case 01."""
    response = await manual(client, as_admin, tomato, "production_use", "2", reason="Requisição da cozinha")

    assert response.status_code == 201, response.text
    [_, line] = await written(db_session, tomato)
    assert (line.movement_type, line.quantity, line.total_value, line.average_cost_after) == (
        "production_use", Decimal(-2000), Decimal("-16.00"), Decimal("0.008"),
    )  # fmt: skip
    assert abs(line.effective_at - datetime.now(UTC)) < timedelta(minutes=1)


async def test_a_loss_takes_the_average_cost(client, as_admin, db_session, tomato):
    """Inventory 40 · case 02."""
    response = await manual(client, as_admin, tomato, "waste", "1", reason="Estragou na câmara")

    assert response.status_code == 201, response.text
    [_, line] = await written(db_session, tomato)
    assert (line.movement_type, line.quantity, line.total_value) == ("waste", Decimal(-1000), Decimal("-8.00"))


async def test_a_negative_adjustment_has_no_price(client, as_admin, db_session, tomato):
    """Inventory 40 · case 03."""
    ok = await manual(client, as_admin, tomato, "stock_adjustment", "0.5", direction="decrease", reason="Conferência")
    priced = await manual(client, as_admin, tomato, "stock_adjustment", "0.5", direction="decrease", unit_price="9.00", reason="Conferência")

    assert ok.status_code == 201, ok.text
    [_, line] = await written(db_session, tomato)
    assert (line.movement_type, line.quantity, line.total_value) == ("stock_adjustment", Decimal(-500), Decimal("-4.00"))
    assert (priced.status_code, error(priced)["code"]) == (422, "VALIDATION_ERROR")
    assert len(await written(db_session, tomato)) == 2


async def test_a_positive_adjustment_recalculates_the_average(client, as_admin, db_session, tomato):
    """Inventory 40 · case 04."""
    response = await manual(client, as_admin, tomato, "stock_adjustment", "1", direction="increase", unit_price="9.00", reason="Sobra na contagem")

    assert response.status_code == 201, response.text
    [_, line] = await written(db_session, tomato)
    assert (line.quantity, line.total_value, line.unit_cost) == (Decimal(1000), Decimal("9.00"), Decimal("0.009"))
    assert line.average_cost_after == Decimal("0.00809091")  # (80.00 + 9.00) / 11 000 g


async def test_a_positive_adjustment_needs_the_price(client, as_admin, tomato):
    """Inventory 40 · case 05."""
    response = await manual(client, as_admin, tomato, "stock_adjustment", "1", direction="increase", reason="Sobra na contagem")

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert "unit_price" in [detail["field"] for detail in error(response)["details"]]


async def test_an_exit_larger_than_the_balance_shows_it(client, as_admin, db_session, tomato):
    """Inventory 40 · case 06."""
    response = await manual(client, as_admin, tomato, "production_use", "10.001", reason="Requisição da cozinha")

    assert (response.status_code, error(response)["code"]) == (409, "INSUFFICIENT_STOCK")
    assert "10" in error(response)["message"]
    assert len(await written(db_session, tomato)) == 1


@pytest.mark.parametrize("movement_type", ["production_use", "waste", "stock_adjustment"])
async def test_the_receipt_date_is_only_the_purchases(client, as_admin, tomato, movement_type):
    """Inventory 40 · case 07: the other three are dated now."""
    fields = {"direction": "decrease"} if movement_type == "stock_adjustment" else {}

    response = await manual(
        client, as_admin, tomato, movement_type, reason="Motivo digitado", received_at=datetime.now(UTC).isoformat(), **fields
    )

    assert response.status_code == 422, response.text


async def test_the_stockist_moves_and_the_cook_does_not(client, as_stockist, as_cook, tomato):
    """Inventory 40 · case 08."""
    stockist = await manual(client, as_stockist, tomato, "waste", "1", reason="Estragou na câmara")
    cook = await manual(client, as_cook, tomato, "waste", "1", reason="Estragou na câmara")

    assert (stockist.status_code, stockist.json()["data"]["actor_name"]) == (201, "Estoquista A")
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
