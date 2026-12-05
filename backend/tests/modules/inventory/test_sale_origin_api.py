"""Sale lines in the movement routes (Transactions 16 §10, cases 01 to 07)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import ADMIN_PASSWORD, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
REFERENCE_ID = uuid.uuid4()
CODE = "VD-2026-001"


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 50000, "0.008")
    return item


@pytest.fixture
def sale_line(add_movement, tomato):
    """A sale consumption line, as the contract writes it (Inventory 23)."""

    async def add(quantity: str = "-1000", total: str = "-8.00", **fields):
        return await add_movement(
            tomato,
            movement_type="sale_consumption",
            quantity=quantity,
            input_quantity=Decimal(quantity),
            total_value=Decimal(total),
            unit_cost=Decimal("0.008"),
            average_cost_after=Decimal("0.008"),
            origin="sales",
            reference_id=REFERENCE_ID,
            reference_code=CODE,
            **fields,
        )

    return add


async def _history(client, headers, **params) -> list[dict]:
    response = await client.get(URL, params=params | {"page_size": 100}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_history_shows_a_sale_line(client, as_admin, tomato, sale_line, add_movement):
    """Case 01."""
    sale = await sale_line()
    manual = await add_movement(tomato, movement_type="purchase", quantity="1000", total_value=Decimal("8.00"))

    rows = {row["id"]: row for row in await _history(client, as_admin)}

    row = rows[str(sale.id)]
    assert (row["movement_type"], row["origin"]) == ("sale_consumption", "sales")
    assert row["reference"] == {"id": str(REFERENCE_ID), "code": CODE}
    assert row["is_reversible"] is False
    assert (rows[str(manual.id)]["origin"], rows[str(manual.id)]["reference"]) == (None, None)
    assert rows[str(manual.id)]["is_reversible"] is True


async def test_history_filters_a_sale_line(client, as_admin, sale_line):
    """Case 02."""
    await sale_line()

    by_origin = await _history(client, as_admin, origin="sales")
    by_type = await _history(client, as_admin, movement_type="sale_consumption")
    by_production = await _history(client, as_admin, origin="production")

    assert len(by_origin) == len(by_type) == 1
    assert by_production == []
    for search in ("VD-2026-001", "2026-001", "vd-2026"):
        found = await _history(client, as_admin, search=search)
        assert [row["reference"]["code"] for row in found] == [CODE], search


async def test_a_sale_line_is_never_reversed_alone(client, admin_password, sale_line, add_movement, tomato):
    """Case 03: after the password, before the other rules."""
    headers = admin_password["headers"]
    sale = await sale_line()
    reversal = await add_movement(
        tomato,
        movement_type="reversal",
        reversal_of_id=sale.id,
        quantity="1000",
        total_value=Decimal("8.00"),
        unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"),
        origin="sales",
        reference_id=REFERENCE_ID,
        reference_code=CODE,
    )
    production = await add_movement(
        tomato,
        movement_type="production_use",
        quantity="-100",
        total_value=Decimal("-0.80"),
        unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"),
        origin="production",
        reference_id=uuid.uuid4(),
        reference_code="OP-2026-001",
    )
    body = {"password": ADMIN_PASSWORD, "reason": "Lançado errado na venda"}

    wrong = await client.post(
        f"{URL}/{sale.id}/reversal", json={"password": "errada", "reason": "Lançado errado"}, headers=headers
    )
    assert error(wrong)["code"] == "INVALID_PASSWORD"
    for line in (sale, reversal):
        response = await client.post(f"{URL}/{line.id}/reversal", json=body, headers=headers)
        assert response.status_code == 409
        assert error(response)["code"] == "SALE_MOVEMENT_NOT_REVERSIBLE"
        assert error(response)["message"] == (
            "Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas."
        )
    other = await client.post(f"{URL}/{production.id}/reversal", json=body, headers=headers)
    assert error(other)["code"] == "PRODUCTION_MOVEMENT_NOT_REVERSIBLE"


def _period() -> dict:
    now = datetime.now(UTC)
    return {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}


async def test_the_exits_card_adds_the_sales(client, as_admin, sale_line, add_movement, tomato):
    """Case 04."""
    await sale_line(quantity="-10000", total="-100.00")
    await add_movement(
        tomato,
        movement_type="production_use",
        quantity="-5000",
        total_value=Decimal("-50.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.008"),
    )

    response = await client.get(f"{URL}/summary", params=_period(), headers=as_admin)

    assert response.json()["data"]["production_use_value"] == "150.00"


async def test_the_exits_card_nets_a_posting_reversal(client, as_admin, sale_line, add_movement, tomato):
    """Case 05: a document reversal nets the card. Revised by F18 (2026-12-04): it counts once,
    as the manual one does."""
    sale = await sale_line(quantity="-10000", total="-100.00")
    manual = await add_movement(
        tomato,
        movement_type="production_use",
        quantity="-5000",
        total_value=Decimal("-50.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.008"),
    )
    await add_movement(
        tomato,
        movement_type="reversal",
        reversal_of_id=sale.id,
        quantity="10000",
        total_value=Decimal("100.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.008"),
        origin="sales",
        reference_id=REFERENCE_ID,
        reference_code=CODE,
    )
    await add_movement(
        tomato,
        movement_type="reversal",
        reversal_of_id=manual.id,
        quantity="5000",
        total_value=Decimal("50.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.008"),
    )

    response = await client.get(f"{URL}/summary", params=_period(), headers=as_admin)

    data = response.json()["data"]
    assert data["production_use_value"] == "0.00"
    assert data["reversals_count"] == 2


async def test_the_body_never_creates_a_sale_line(client, as_admin, tomato):
    """Case 06."""
    body = {"movement_type": "sale_consumption", "item_id": str(tomato.id), "quantity": "1", "unit": "g"}

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 422


async def test_another_company_never_sees_a_sale_line(client, as_admin_b, admin_password, sale_line):
    """Case 07."""
    sale = await sale_line()

    listed = await _history(client, as_admin_b)
    searched = await _history(client, as_admin_b, search=CODE)
    reversal = await client.post(
        f"{URL}/{sale.id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Lançado errado na venda"},
        headers=as_admin_b,
    )

    assert listed == [] and searched == []
    assert reversal.status_code == 404
    assert error(reversal)["code"] == "MOVEMENT_NOT_FOUND"
