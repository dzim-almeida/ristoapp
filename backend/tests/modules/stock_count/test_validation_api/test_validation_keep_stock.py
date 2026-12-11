"""Keep the current stock for a surplus (Stock-Count 16, Revision 5, D3; decisions 172 and 178)."""

import uuid
from decimal import Decimal

import pytest

from src.modules.stock_count.database.model import StockCountItem
from tests.modules.stock_count.conftest import counted, error, unit
from tests.modules.stock_count.test_validation_api.helpers import (  # noqa: F401
    EXECUTIONS_URL,
    accept_cheese,
    pantry,
    submitted,
    validate,
)
from tests.modules.stock_count.test_validation_api.test_validation_result import trail


pytestmark = pytest.mark.anyio


def keep_cheese(submitted) -> dict:
    return {"kept_surpluses": [submitted["items"][1]["id"]]}


async def ledger_of(client, headers, execution) -> dict[str, dict]:
    rows = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=headers)).json()["data"]
    return {row["item"]["name"]: row for row in rows}


async def test_sc16_keep_the_current_stock_writes_no_surplus_and_no_reason(client, as_admin, submitted, db_session):
    """D3: the validator keeps the stock; nothing is written for the difference and no reason is kept."""
    response = await validate(client, as_admin, submitted["execution"], **keep_cheese(submitted))

    assert (response.status_code, response.json()["data"]["status"]) == (200, "completed")
    rows = await ledger_of(client, as_admin, submitted["execution"])
    assert Decimal(rows["Queijo"]["written_quantity"] or 0) == 0
    assert rows["Queijo"]["surplus_status"] is None
    types = [event["event_type"] for event in await trail(client, as_admin, submitted["execution"])]
    assert "surplus_accepted" not in types
    item = await db_session.get(StockCountItem, uuid.UUID(submitted["items"][1]["id"]))
    assert item.surplus_reason is None


async def test_sc16_accepting_still_writes_the_surplus(client, as_admin, submitted):
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    rows = await ledger_of(client, as_admin, submitted["execution"])

    assert Decimal(rows["Queijo"]["written_quantity"]) == Decimal("1.000")


async def test_sc16_a_surplus_with_no_choice_still_blocks(client, as_admin, submitted):
    response = await validate(client, as_admin, submitted["execution"])

    assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")


async def test_sc16_a_shortage_is_never_a_pendency(client, as_admin, pantry):
    """D3: only a positive difference becomes a pendency."""
    execution, _ = await counted(client, as_admin, [(pantry["meat"], [unit("7", "kg")]), (pantry["rice"], [unit("5", "kg")])])

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200


async def test_sc16_keep_and_accept_the_same_item_is_refused(client, as_admin, submitted):
    response = await validate(client, as_admin, submitted["execution"], **keep_cheese(submitted), **accept_cheese(submitted))

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_sc16_keep_for_an_item_of_another_count(client, as_admin, submitted, pantry):
    response = await validate(client, as_admin, submitted["execution"], kept_surpluses=[str(uuid.uuid4())], **accept_cheese(submitted))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "PENDING_ITEM_INVALID", "kept_surpluses",
    )  # fmt: skip


async def test_sc16_keep_for_an_item_without_a_pendency_is_ignored(client, as_admin, submitted):
    """A pendency that went away is ignored, as for the accepted surpluses."""
    meat = submitted["items"][0]["id"]

    response = await validate(client, as_admin, submitted["execution"], kept_surpluses=[meat], **accept_cheese(submitted))

    assert response.status_code == 200


def test_sc16_keep_drops_the_unlotted_and_the_pots_but_not_the_labels():
    from datetime import UTC, datetime
    from decimal import Decimal as D
    from types import SimpleNamespace

    from src.modules.stock_count.database.model import LabelOutcome
    from src.modules.stock_count.services.write_off import ItemPlan, LabelPlan

    portion, lot = uuid.uuid4(), uuid.uuid4()
    plan = ItemPlan(
        item=SimpleNamespace(item_id=uuid.uuid4()), round=SimpleNamespace(marked_at=datetime.now(UTC)),
        quantity=D(100), lots={lot: D(50)},
        labels=[LabelPlan(row=SimpleNamespace(portion_id=portion), outcome=LabelOutcome.MISSING, quantity=D(-30))],
    )  # fmt: skip

    kept, normal = plan.line(set(), keep=True), plan.line(set())

    assert (kept.quantity, kept.lots, kept.missing_portions) == (0, (), (portion,))
    assert (normal.quantity, len(normal.lots)) == (100, 1)
