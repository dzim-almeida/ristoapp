"""Lines of a production order in the movement routes (Transactions 11 §10, cases 12 to 18)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.public import (
    StockOrigin,
    StockReference,
    post_production_completion,
    post_production_loss,
)
from tests.modules.inventory.conftest import ADMIN_PASSWORD, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
OUTPUT_QUANTITY = Decimal(15000)


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
async def completed(db_session, ctx, production_scenario):
    """Case 01: OP-2026-084 completed with 15 L of Molho Rústico."""
    await post_production_completion(
        db_session,
        ctx,
        production_scenario["reference"],
        output_item_id=production_scenario["molho"].id,
        output_quantity=OUTPUT_QUANTITY,
        reason="Produção OP-2026-084",
    )
    return production_scenario


@pytest.fixture
async def lost(db_session, ctx, completed, add_movement, make_reservation):
    """OP-2026-085 with the same reservations, recorded as a loss (Tomate restocked before)."""
    await add_movement(
        completed["tomate"],
        movement_type="stock_adjustment",
        quantity="40000",
        input_unit="g",
        total_value=Decimal("320.00"),
        unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"),
    )
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-085")
    await make_reservation(completed["tomate"], quantity="45000", code=reference.code, reference_id=reference.id)
    await make_reservation(completed["cebola"], quantity="3000", code=reference.code, reference_id=reference.id)
    await post_production_loss(db_session, ctx, reference, reason="Perda culposa · Queima: molho queimou no fundo")
    return completed | {"loss_reference": reference}


async def _history(client, headers, **params) -> list[dict]:
    response = await client.get(URL, params=params | {"page_size": 100}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_history_shows_the_origin_and_the_reference(client, as_admin, completed, add_movement):
    """Case 12."""
    manual = await add_movement(
        completed["tomate"],
        movement_type="purchase",
        quantity="1000",
        total_value=Decimal("8.00"),
        unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"),
    )

    rows = {row["id"]: row for row in await _history(client, as_admin)}

    reference = completed["reference"]
    production_rows = [row for row in rows.values() if row["origin"] == "production"]
    assert len(production_rows) == 3
    for row in production_rows:
        assert row["reference"] == {"id": str(reference.id), "code": "OP-2026-084"}
        assert row["is_reversible"] is False
    assert (rows[str(manual.id)]["origin"], rows[str(manual.id)]["reference"]) == (None, None)
    assert rows[str(manual.id)]["is_reversible"] is True


async def test_history_filters_by_origin_type_and_order_code(client, as_admin, completed):
    """Case 13."""
    by_origin = await _history(client, as_admin, origin="production")
    by_type = await _history(client, as_admin, movement_type="production_output")

    assert len(by_origin) == 3
    assert [row["item"]["name"] for row in by_type] == ["Molho Rústico"]
    for search in ("OP-2026-084", "2026-084", "op-2026"):
        found = await _history(client, as_admin, search=search)
        assert len(found) == 3, search
        assert {row["reference"]["code"] for row in found} == {"OP-2026-084"}


async def test_lines_of_a_production_order_are_never_reversed(client, admin_password, lost):
    """Case 14: after the password, before the other rules."""
    headers = admin_password["headers"]
    rows = await _history(client, headers, origin="production")
    outgoing = next(row for row in rows if row["movement_type"] == "production_use")
    output = next(row for row in rows if row["movement_type"] == "production_output")
    waste = next(row for row in rows if row["movement_type"] == "waste")

    wrong = await client.post(
        f"{URL}/{outgoing['id']}/reversal", json={"password": "errada", "reason": "Lançado errado"}, headers=headers
    )
    assert error(wrong)["code"] == "INVALID_PASSWORD"
    for row in (outgoing, output, waste):
        response = await client.post(
            f"{URL}/{row['id']}/reversal",
            json={"password": ADMIN_PASSWORD, "reason": "Lançado errado na OP"},
            headers=headers,
        )
        assert response.status_code == 409
        assert error(response)["code"] == "PRODUCTION_MOVEMENT_NOT_REVERSIBLE"
        assert error(response)["message"] == (
            "Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste."
        )


async def test_the_cards_leave_the_production_output_out(client, as_admin, lost):
    """Case 15."""
    now = datetime.now(UTC)
    response = await client.get(
        f"{URL}/summary",
        params={
            "created_from": (now - timedelta(days=1)).isoformat(),
            "created_to": (now + timedelta(days=1)).isoformat(),
        },
        headers=as_admin,
    )

    data = response.json()["data"]
    assert (data["production_use_value"], data["waste_value"], data["purchases_value"]) == ("375.00", "375.00", "0.00")


async def test_the_production_output_type_cannot_be_posted_by_hand(client, as_admin, production_scenario):
    """Case 16."""
    body = {
        "movement_type": "production_output",
        "item_id": str(production_scenario["molho"].id),
        "quantity": "1",
        "unit": "l",
        "reason": "Teste",
    }

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 422


async def test_the_database_checks_the_origin(db_session, production_scenario):
    """Case 17."""
    item = production_scenario["molho"]
    base = {
        "company_id": item.company_id,
        "created_by": item.created_by,
        "item_id": item.id,
        "input_quantity": Decimal(1),
        "input_unit": "ml",
        "applied_factor": Decimal(1),
        "quantity": Decimal(1),
        "actor_name": "Admin A",
        "balance_after": Decimal(1),
    }
    invalid = [
        {"movement_type": "stock_adjustment", "origin": "production", "reference_code": "OP-2026-084"},
        {"movement_type": "stock_adjustment", "origin": "kitchen", "reference_id": uuid.uuid4(), "reference_code": "X"},
        {"movement_type": "production_output"},
    ]

    for fields in invalid:
        with pytest.raises(IntegrityError):
            async with db_session.begin_nested():
                await db_session.execute(insert(StockMovement).values(**(base | fields)))


async def test_another_company_never_sees_the_lines(client, db_session, as_admin_b, completed):
    """Case 18."""
    movement_id = await db_session.scalar(
        select(StockMovement.id).where(StockMovement.reference_id == completed["reference"].id).limit(1)
    )

    listed = await _history(client, as_admin_b)
    searched = await _history(client, as_admin_b, search="OP-2026-084")
    reversal = await client.post(
        f"{URL}/{movement_id}/reversal", json={"password": ADMIN_PASSWORD, "reason": "Lançado errado"}, headers=as_admin_b
    )

    assert (listed, searched) == ([], [])
    assert (reversal.status_code, error(reversal)["code"]) == (404, "MOVEMENT_NOT_FOUND")
