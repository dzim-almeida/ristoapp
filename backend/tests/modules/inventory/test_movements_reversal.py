"""POST /api/v1/inventory/movements/{movement_id}/reversal (Transactions 04 §4)."""

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.auth.database.model import User
from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
REASON = "Preço digitado errado: era R$ 89,90 o kg."


@pytest.fixture
async def filet(make_item, add_balance):
    """Filé mignon: 45,500 g at R$ 0.0899/g."""
    item = await make_item(name="Filé mignon", sku="PROD-0012")
    await add_balance(item, 45500, Decimal("0.0899"))
    return item


@pytest.fixture
def headers(admin_password) -> dict[str, str]:
    return admin_password["headers"]


@pytest.fixture
def move(client, headers, filet):
    async def post(movement_type: str, quantity: str, **fields) -> dict:
        body = {"movement_type": movement_type, "item_id": str(filet.id), "quantity": quantity, "unit": "kg"}
        response = await client.post(URL, json=body | fields, headers=headers)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return post


@pytest.fixture
def leave(filet, add_movement):
    """A line of the old manual actions (until Inventory 29), straight into the ledger: −`grams`
    at R$ 0.0899/g (or `cost`), the average unchanged."""

    async def factory(grams: int, movement_type: str = "production_use", cost: str = "0.0899"):
        average = Decimal(cost)
        return await add_movement(
            filet, movement_type=movement_type, quantity=str(-grams), input_unit="g", reason="Requisição",
            total_value=-(grams * average).quantize(Decimal("0.01")), unit_cost=average, average_cost_after=average,
        )  # fmt: skip

    return factory


@pytest.fixture
def reverse(client, headers):
    async def post(movement_id, *, password: str = ADMIN_PASSWORD, reason: str = REASON, as_headers=None):
        return await client.post(
            f"{URL}/{movement_id}/reversal",
            json={"password": password, "reason": reason},
            headers=as_headers or headers,
        )

    return post


async def _item(client, headers, item) -> dict:
    return (await client.get(f"{ITEMS_URL}/{item.id}", headers=headers)).json()["data"]


async def _count_lines(db_session, item) -> int:
    stmt = select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item.id)
    return await db_session.scalar(stmt)


async def test_reversal_of_a_purchase_brings_the_costs_back(client, headers, filet, move, reverse):
    """Transactions 04 · case 02."""
    purchase = await move("purchase", "15", cost={"unit_price": "100.00"})

    await reverse(purchase["id"])

    item = await _item(client, headers, filet)
    assert (item["stock"], item["average_cost"], item["last_purchase_cost"]) == ("45.500", "89.9000", "89.9000")


async def test_the_typing_error_example(client, headers, filet, move, leave, reverse, db_session):
    """Transactions 04 · case 03: R$ 899,00 instead of R$ 89,90, 10 kg out, then the reversal."""
    purchase = await move("purchase", "15", cost={"unit_price": "899.00"})
    assert (await _item(client, headers, filet))["average_cost"] == "290.5033"
    outgoing = await leave(10000, cost="0.29050331")
    assert outgoing.total_value == Decimal("-2905.03")

    response = await reverse(purchase["id"])

    assert response.status_code == 201
    item = await _item(client, headers, filet)
    assert (item["stock"], item["average_cost"], item["stock_value"]) == ("35.500", "89.9000", "3191.45")
    ledger_sum = await db_session.scalar(
        select(func.sum(StockMovement.total_value)).where(StockMovement.item_id == filet.id)
    )
    assert ledger_sum == Decimal("1185.42")  # accepted difference of R$ 2,006.03 (D5)


async def test_a_second_reversal_is_refused(filet, move, reverse):
    """Transactions 04 · case 07."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})
    await reverse(purchase["id"])

    response = await reverse(purchase["id"])

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_ALREADY_REVERSED")


async def test_a_reversal_is_not_reversible(filet, move, reverse):
    """Transactions 04 · case 08."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})
    reversal = (await reverse(purchase["id"])).json()["data"]

    response = await reverse(reversal["id"])

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_NOT_REVERSIBLE")


async def test_an_initial_balance_is_not_reversible(filet, reverse, db_session):
    """Transactions 04 · case 09."""
    initial = await db_session.scalar(select(StockMovement.id).where(StockMovement.item_id == filet.id))

    response = await reverse(initial)

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_NOT_REVERSIBLE")


async def test_a_wrong_password_records_nothing(filet, move, reverse, db_session, caplog):
    """Transactions 04 · case 10."""
    caplog.set_level(logging.INFO)
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})
    before = await _count_lines(db_session, filet)

    response = await reverse(purchase["id"], password="Errada@2026")

    assert response.status_code == 422
    body = error(response)
    assert (body["code"], body["field"], body["message"]) == ("INVALID_PASSWORD", "password", "Senha incorreta.")
    assert await _count_lines(db_session, filet) == before
    assert "inventory_reversal_password_rejected" in caplog.text
    assert "Errada@2026" not in caplog.text
    assert ADMIN_PASSWORD not in caplog.text


@pytest.mark.parametrize("reason", ["123456789", "          ", "x" * 501])
async def test_the_justification_length(filet, move, reverse, reason):
    """Transactions 04 · case 11."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})

    response = await reverse(purchase["id"], reason=reason)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@pytest.mark.parametrize("password", ["", "x" * 129])
async def test_the_password_length(filet, move, reverse, password):
    """Transactions 04 · case 12."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})

    response = await reverse(purchase["id"], password=password)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_reversal_never_leaves_a_negative_balance(filet, move, leave, reverse):
    """Transactions 04 · case 13: 45.5 + 10 − 50 = 5.5 kg; reversing the 10 kg is refused."""
    purchase = await move("purchase", "10", cost={"unit_price": "90.00"})
    await leave(50000)

    response = await reverse(purchase["id"])

    assert response.status_code == 409
    body = error(response)
    assert (body["code"], body["message"], body["field"]) == (
        "INSUFFICIENT_STOCK",
        "Saldo insuficiente. Disponível: 5,5 kg.",
        None,
    )


async def test_an_inactive_item_must_be_reactivated(filet, move, reverse, db_session):
    """Transactions 04 · case 14."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})
    filet.is_active = False
    await db_session.flush()

    response = await reverse(purchase["id"])

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_INACTIVE")


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_admins_reverse(filet, move, reverse, headers_of, role):
    """Transactions 04 · case 15."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})

    response = await reverse(purchase["id"], as_headers=headers_of[role])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_line_of_another_company_or_unknown_is_not_found(
    reverse, make_item, make_category, add_balance, company_b
):
    """Transactions 04 · case 16."""
    item_b = await make_item(company_b, await make_category(company_b, name="Carnes"))
    line_b = await add_balance(item_b, 1000)

    for movement_id in (line_b.id, uuid.uuid4()):
        response = await reverse(movement_id)
        assert (response.status_code, error(response)["code"]) == (404, "MOVEMENT_NOT_FOUND")


async def test_a_deactivated_admin_cannot_reverse(filet, move, reverse, admin_password, db_session):
    """Transactions 04 · case 17: the token is still valid, the password is right."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})
    await db_session.execute(update(User).where(User.id == admin_password["user"].id).values(is_active=False))

    response = await reverse(purchase["id"])

    assert (response.status_code, error(response)["code"]) == (422, "INVALID_PASSWORD")


async def test_the_history_links_the_original_to_its_reversal(client, headers, filet, move, reverse):
    """Transactions 04 · case 18."""
    purchase = await move("purchase", "1", cost={"unit_price": "90.00"})
    reversal = (await reverse(purchase["id"])).json()["data"]

    lines = {line["id"]: line for line in (await client.get(URL, headers=headers)).json()["data"]}

    assert lines[purchase["id"]]["reversed_by"] == {"id": reversal["id"], "code": reversal["code"]}
    assert lines[purchase["id"]]["is_reversible"] is False


async def test_an_old_purchase_with_later_lines(client, headers, filet, move, leave, reverse):
    """Transactions 04 · case 19: as if the 10 kg at R$ 100 never existed.

    45.5 kg at 89.90; [10 kg at 100]; −5 kg; +8 kg at 95; −3 kg. Without the purchase:
    (40,500 g × 0.0899 + 760.00) ÷ 48,500 g = R$ 90.7412/kg."""
    purchase = await move("purchase", "10", cost={"unit_price": "100.00"})
    await leave(5000)
    await move("purchase", "8", cost={"unit_price": "95.00"})
    await leave(3000)

    response = await reverse(purchase["id"])

    assert response.status_code == 201
    item = await _item(client, headers, filet)
    assert (item["stock"], item["average_cost"]) == ("45.500", "90.7412")


async def test_no_time_limit(filet, reverse, add_movement):
    """Transactions 04 · case 20."""
    old = await add_movement(
        filet,
        movement_type="purchase",
        quantity="1000",
        total_value=Decimal("90.00"),
        unit_cost=Decimal("0.09"),
        average_cost_after=Decimal("0.0899"),
        created_at=datetime(2025, 3, 1, tzinfo=UTC),
    )

    response = await reverse(old.id)

    assert response.status_code == 201


async def test_reversal_of_an_entry_by_package(client, headers, filet, make_package, reverse):
    """Transactions 08 · case 21 (reversal)."""
    box = await make_package(filet, name="Caixa 12 kg", factor="12000")
    entry = await client.post(
        URL,
        json={
            "movement_type": "purchase",
            "item_id": str(filet.id),
            "quantity": "2",
            "package_id": str(box.id),
            "cost": {"unit_price": "1080.00"},
        },
        headers=headers,
    )

    response = await reverse(entry.json()["data"]["id"])

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (data["quantity"], data["quantity_unit"], data["stock_quantity"]) == ("-2.000", "Caixa 12 kg", "-24.000")
    item = (await client.get(f"{ITEMS_URL}/{filet.id}", headers=headers)).json()["data"]
    assert (item["stock"], item["average_cost"], item["last_purchase_cost"]) == ("45.500", "89.9000", "89.9000")


# "waste" became reversible with Inventory 39 (count decision 160); Inventory 40 brings back the other two
@pytest.mark.parametrize("movement_type", ["production_use", "stock_adjustment"])
async def test_the_old_manual_lines_are_not_reversible(client, headers, filet, leave, reverse, db_session, movement_type):
    """Inventory 29 · case 06 (decision 102, D4)."""
    line = await leave(1000, movement_type)
    before = await _count_lines(db_session, filet)

    response = await reverse(line.id)

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_NOT_REVERSIBLE")
    assert await _count_lines(db_session, filet) == before
    listed = (await client.get(URL, headers=headers)).json()["data"]
    assert next(row for row in listed if row["id"] == str(line.id))["is_reversible"] is False
