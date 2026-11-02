"""Constraints of the production tables (Production 01 §10, cases 05 to 07)."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from src.modules.production.database.model import ProductionOrder, ProductionOrderItem

pytestmark = pytest.mark.anyio


@pytest.fixture
def order_values(kitchen, company_a, admin_a):
    """A pending order of the Molho, 15 L."""

    def build(**overrides) -> dict:
        values = {
            "company_id": company_a.id,
            "created_by": admin_a[0].id,
            "created_by_name": "Admin A",
            "code_year": 2026,
            "code_number": 1,
            "recipe_id": kitchen["molho"].id,
            "recipe_code": "REC-001",
            "recipe_name": "Molho de Tomate Rústico",
            "recipe_normalized_name": "molho de tomate rustico",
            "category_name": "Bases, Molhos & Caldos",
            "output_item_id": kitchen["molho_item"].id,
            "unit": "l",
            "recipe_yield_quantity": Decimal(3),
            "recipe_yield_base": Decimal(3000),
            "planned_quantity": Decimal(15),
            "planned_base": Decimal(15000),
            "status": "pending",
        }
        return values | overrides

    return build


async def _refused(db_session, *rows) -> None:
    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            db_session.add_all(rows)
            await db_session.flush()


async def test_each_status_has_its_own_columns(db_session, order_values):
    """Case 05."""
    now = datetime.now(UTC)
    closed = {"closed_at": now, "closed_by_name": "Admin A"}

    await _refused(db_session, ProductionOrder(**order_values(closed_at=now)))
    await _refused(
        db_session,
        ProductionOrder(**order_values(status="completed", actual_quantity=Decimal(15), actual_base=Decimal(15000), **closed)),
    )
    await _refused(db_session, ProductionOrder(**order_values(status="cancelled", cancel_kind="unused", **closed)))


async def test_loss_columns_follow_the_cancel_kind(db_session, order_values):
    """Case 06."""
    cancelled = {"status": "cancelled", "closed_at": datetime.now(UTC), "justification": "Molho queimou no fundo"}

    await _refused(
        db_session, ProductionOrder(**order_values(cancel_kind="loss", loss_cost=Decimal("10.00"), **cancelled))
    )
    await _refused(db_session, ProductionOrder(**order_values(cancel_kind="unused", loss_category="burn", **cancelled)))


async def test_codes_and_items_are_unique(db_session, order_values, kitchen):
    """Case 07."""
    first = ProductionOrder(**order_values())
    db_session.add(first)
    await db_session.flush()

    await _refused(db_session, ProductionOrder(**order_values()))
    item = {"company_id": first.company_id, "order_id": first.id, "item_id": kitchen["tomate"].id}
    await _refused(
        db_session,
        ProductionOrderItem(**item, position=0, required_base=Decimal(45000)),
        ProductionOrderItem(**item, position=1, required_base=Decimal(1000)),
    )
