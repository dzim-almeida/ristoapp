"""The compensation of a reversal made after a cost adjustment (Transactions 25 §10, cases 1 to 21)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from scripts.reversal_compensation import apply_missing, find_missing
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement, StockOrigin
from src.modules.inventory.public import (
    StockReference,
    post_purchase_entry,
    reverse_purchase_entry,
    reverse_stock_count,
)
from src.modules.inventory.schemas.items import CostAdjustmentRequest
from src.modules.inventory.schemas.movements import PurchaseRequest
from src.modules.inventory.services import compensation, movements
from src.modules.inventory.services.cost_adjustment import adjust_cost
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, error
from tests.modules.inventory.test_count_ledger_public import CUT, line, post, reference

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
REASON = "Lançado em duplicidade"


@pytest.fixture
async def beans(make_item, with_cost):
    """10 kg at R$ 50.00/kg (R$ 500.00)."""
    item = await make_item(name="Feijão")
    await with_cost(item, 10000, "0.05")
    return item


@pytest.fixture
def act(client, admin_password):
    """The writes of a story, through the API."""
    headers = admin_password["headers"]

    class Act:
        async def _move(self, body: dict) -> dict:
            response = await client.post(URL, json=body, headers=headers)
            assert response.status_code == 201, response.text
            return response.json()["data"]

        async def buy(self, item, kg: str, total: str) -> dict:
            return await self._move(
                {"movement_type": "purchase", "item_id": str(item.id), "quantity": kg, "unit": "kg", "cost": {"total_value": total}}
            )

        async def use(self, item, kg: str) -> dict:
            return await self._move(
                {"movement_type": "production_use", "item_id": str(item.id), "quantity": kg, "unit": "kg", "reason": "Requisição"}
            )

        async def adjust(self, item, cost: str) -> None:
            body = {"unit_cost": cost, "reason": "Preço da nota digitado errado"}
            response = await client.post(f"{ITEMS_URL}/{item.id}/cost-adjustment", json=body, headers=headers)
            assert response.status_code == 200, response.text

        async def preview(self, movement_id):
            return await client.get(f"{URL}/{movement_id}/reversal/preview", headers=headers)

        async def reverse(self, movement_id):
            body = {"password": ADMIN_PASSWORD, "reason": REASON}
            return await client.post(f"{URL}/{movement_id}/reversal", json=body, headers=headers)

        async def reversed(self, movement_id) -> dict:
            response = await self.reverse(movement_id)
            assert response.status_code == 201, response.text
            return response.json()["data"]

        async def item(self, item) -> dict:
            return (await client.get(f"{ITEMS_URL}/{item.id}", headers=headers)).json()["data"]

        async def history(self, item) -> list[dict]:
            response = await client.get(URL, params={"item_id": str(item.id), "page_size": 50}, headers=headers)
            assert response.status_code == 200, response.text
            return response.json()["data"]

    return Act()


async def lines_of(session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    return list(await session.scalars(stmt.execution_options(populate_existing=True)))


async def compensations(session, item) -> list[StockMovement]:
    return [movement for movement in await lines_of(session, item) if movement.compensates_id is not None]


async def ledger_sum(session, item) -> Decimal:
    stmt = select(func.coalesce(func.sum(StockMovement.total_value), 0)).where(StockMovement.item_id == item.id)
    return Decimal(await session.scalar(stmt))


async def test_a_purchase_before_the_adjustment(act, db_session, beans):
    """Case 1: the stock is worth R$ 450.00 and so is the ledger."""
    bought = await act.buy(beans, "10", "700.00")
    await act.adjust(beans, "45.00")

    reversal = await act.reversed(bought["id"])

    data = await act.item(beans)
    assert (data["stock"], data["average_cost"], data["stock_value"]) == ("10.000", "45.0000", "450.00")
    assert await ledger_sum(db_session, beans) == Decimal("450.00")
    [found] = await compensations(db_session, beans)
    assert (found.movement_type, found.quantity, found.total_value) == ("cost_adjustment", 0, Decimal("250.00"))
    assert (str(found.compensates_id), found.unit_cost, found.average_cost_after, found.balance_after) == (
        reversal["id"], Decimal("0.045"), Decimal("0.045"), 10000
    )
    assert found.reason == f"Compensação do estorno {reversal['code']}"


async def test_a_purchase_typed_wrong(act, db_session, beans):
    """Case 2: R$ 5,000 instead of R$ 500."""
    bought = await act.buy(beans, "10", "5000.00")
    await act.adjust(beans, "50.00")

    await act.reversed(bought["id"])

    assert (await act.item(beans))["stock_value"] == "500.00"
    assert [each.total_value for each in await compensations(db_session, beans)] == [Decimal("4500.00")]
    assert await ledger_sum(db_session, beans) == Decimal("500.00")


async def test_an_exit_before_the_adjustment(act, db_session, beans):
    """Case 3."""
    used = await act.use(beans, "4")
    await act.adjust(beans, "40.00")

    await act.reversed(used["id"])

    assert (await act.item(beans))["stock_value"] == "400.00"
    assert [each.total_value for each in await compensations(db_session, beans)] == [Decimal("-40.00")]
    assert await ledger_sum(db_session, beans) == Decimal("400.00")


async def test_a_purchase_after_the_adjustment_needs_nothing(act, db_session, beans):
    """Case 4."""
    await act.adjust(beans, "40.00")
    bought = await act.buy(beans, "10", "600.00")

    await act.reversed(bought["id"])

    assert await compensations(db_session, beans) == []
    assert await ledger_sum(db_session, beans) == Decimal("400.00")


async def test_without_an_adjustment_the_accepted_difference_stays(act, db_session, beans):
    """Case 5: an exit between the purchase and its reversal (Transactions decision 13)."""
    bought = await act.buy(beans, "10", "700.00")  # R$ 60/kg
    await act.use(beans, "5")

    await act.reversed(bought["id"])

    assert await compensations(db_session, beans) == []
    assert await ledger_sum(db_session, beans) == Decimal("200.00")
    assert (await act.item(beans))["stock_value"] == "250.00"


async def test_nothing_missing_writes_no_line(act, db_session, beans):
    """Case 6: the purchase cost exactly what the person set later."""
    bought = await act.buy(beans, "10", "450.00")
    await act.adjust(beans, "45.00")

    await act.reversed(bought["id"])

    assert await compensations(db_session, beans) == []
    assert await ledger_sum(db_session, beans) == Decimal("450.00")


async def test_the_reversal_leaves_no_balance_and_no_cost(act, db_session, make_item):
    """Case 7: a purchase after the adjustment replaced its cost, so the replay ends without any."""
    item = await make_item(name="Grão-de-bico")
    first = await act.buy(item, "10", "500.00")
    await act.adjust(item, "45.00")
    second = await act.buy(item, "10", "700.00")
    await act.reversed(second["id"])
    await act.use(item, "10")
    third = await act.buy(item, "10", "300.00")
    await act.use(item, "10")

    preview = await act.preview(third["id"])
    refused = await act.reverse(first["id"])
    assert preview.status_code == refused.status_code == 409  # nothing left to take out

    # 10 kg back in the stock: exactly what the reversal of the first purchase takes out
    await act.buy(item, "10", "100.00")
    response = await act.reverse(first["id"])

    assert response.status_code == 201, response.text
    [found] = await compensations(db_session, item)
    assert (found.unit_cost, found.average_cost_after, found.balance_after) == (None, None, 0)
    assert (await act.item(item))["stock_value"] == "0.00"
    [shown] = [each for each in await act.history(item) if each["compensates"]]
    assert (shown["unit_cost"], shown["quantity"], shown["is_reversible"]) == (None, "0.000", False)


async def test_two_lines_before_the_same_adjustment(act, db_session, beans):
    """Case 8: one compensation per reversal."""
    first = await act.buy(beans, "10", "700.00")
    second = await act.buy(beans, "5", "100.00")
    await act.adjust(beans, "45.00")

    ids = [(await act.reversed(each["id"]))["id"] for each in (first, second)]

    assert [str(each.compensates_id) for each in await compensations(db_session, beans)] == ids
    assert await ledger_sum(db_session, beans) == Decimal((await act.item(beans))["stock_value"]) == Decimal("450.00")


async def test_a_compensation_never_sets_the_average_of_a_later_replay(act, beans):
    """Case 9: the average after reversing a later purchase is the one the person set, not the one of
    the moment of the compensation."""
    old = await act.buy(beans, "10", "700.00")
    await act.adjust(beans, "45.00")
    newer = await act.buy(beans, "10", "900.00")  # 30 kg: (900 + 900) / 30 = R$ 60
    await act.reversed(old["id"])  # 20 kg: (450 + 900) / 20 = R$ 67.50

    await act.reversed(newer["id"])

    data = await act.item(beans)
    assert (data["stock"], data["average_cost"]) == ("10.000", "45.0000")


async def test_a_purchase_received_and_cancelled(db_session, count_ctx, beans):
    """Case 10: the path of the purchasing module."""
    order = StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="PD-0001")
    body = {"movement_type": "purchase", "item_id": str(beans.id), "quantity": "10", "unit": "kg", "cost": {"total_value": "700.00"}}
    posted = await post_purchase_entry(db_session, count_ctx, PurchaseRequest.model_validate(body), reference=order)
    await adjust_cost(db_session, count_ctx, beans.id, CostAdjustmentRequest(unit_cost="45.00", reason=REASON))

    reversed_ = await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    [found] = await compensations(db_session, beans)
    assert (found.compensates_id, found.total_value, found.origin) == (reversed_.reversal_id, Decimal("250.00"), None)
    assert await ledger_sum(db_session, beans) == Decimal("450.00")


async def test_a_count_reversed_after_an_adjustment(db_session, count_ctx, beans, make_item, with_cost):
    """Case 11: one line per item, dated by the adjustment and not by the count (D4)."""
    rice = await make_item(name="Arroz")
    await with_cost(rice, 5000, "0.01")
    ref = reference()
    await post(db_session, count_ctx, line(beans, -4000), line(rice, -1000), ref=ref)
    before = datetime.now(UTC)
    await adjust_cost(db_session, count_ctx, beans.id, CostAdjustmentRequest(unit_cost="40.00", reason=REASON))

    await reverse_stock_count(
        db_session, count_ctx, ref, reason=REASON, previous_counted_at={beans.id: None, rice.id: None}
    )

    [found] = await compensations(db_session, beans)
    assert found.total_value == Decimal("-40.00")  # 4 kg left at R$ 50 and come back worth R$ 40
    assert found.effective_at >= before > CUT
    assert await compensations(db_session, rice) == []
    assert await ledger_sum(db_session, beans) == Decimal("400.00")


async def test_the_compensation_alone_asks_for_no_recount(act, db_session, company_a, beans):
    """Case 12: the marker of an open count stops at the reversal."""
    bought = await act.buy(beans, "10", "700.00")
    await act.adjust(beans, "45.00")
    reversal = await act.reversed(bought["id"])

    [entry] = [each.entry_number for each in await lines_of(db_session, beans) if str(each.id) == reversal["id"]]
    found = await repository.lines_after(db_session, company_id=company_a.id, markers={beans.id: entry})

    assert not found


async def test_a_produced_item_still_refuses_the_adjustment(client, as_admin, make_item):
    """Case 14: labels have no compensation because of this refusal (D5)."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    response = await client.post(
        f"{ITEMS_URL}/{sauce.id}/cost-adjustment", json={"unit_cost": "1.00", "reason": REASON}, headers=as_admin
    )
    assert (response.status_code, error(response)["code"]) == (409, "SEMI_PREPARED_MANAGED_BY_RECIPE")


@pytest.mark.parametrize("adjusted", [True, False])
async def test_the_preview_says_what_the_reversal_leaves(act, db_session, beans, adjusted):
    """Case 15."""
    bought = await act.buy(beans, "10", "700.00")
    if adjusted:
        await act.adjust(beans, "45.00")
    lines = len(await lines_of(db_session, beans))

    response = await act.preview(bought["id"])

    assert response.status_code == 200, response.text
    preview = response.json()["data"]
    assert len(await lines_of(db_session, beans)) == lines
    await act.reversed(bought["id"])
    after = await act.item(beans)
    assert preview == {
        "cost_adjusted": adjusted, "unit": "kg", "stock_after": after["stock"],
        "average_cost_after": after["average_cost"], "stock_value_after": after["stock_value"],
    }  # fmt: skip
    again = await act.preview(bought["id"])
    assert (again.status_code, error(again)["code"]) == (409, "MOVEMENT_ALREADY_REVERSED")


async def test_another_company_sees_nothing(client, act, as_admin_b, beans):
    """Case 16."""
    bought = await act.buy(beans, "10", "700.00")
    responses = [
        await client.get(f"{URL}/{bought['id']}/reversal/preview", headers=as_admin_b),
        await client.get(f"{URL}/{uuid.uuid4()}/reversal/preview", headers=as_admin_b),
    ]
    assert [(each.status_code, error(each)["code"]) for each in responses] == [(404, "MOVEMENT_NOT_FOUND")] * 2


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin_previews(client, act, headers_of, beans, role):
    """Case 17."""
    bought = await act.buy(beans, "10", "700.00")
    response = await client.get(f"{URL}/{bought['id']}/reversal/preview", headers=headers_of[role])
    assert response.status_code == 403


async def test_a_compensation_is_not_reversible(act, db_session, beans):
    """Case 18, and the link in the history."""
    bought = await act.buy(beans, "10", "700.00")
    await act.adjust(beans, "45.00")
    reversal = await act.reversed(bought["id"])
    [found] = await compensations(db_session, beans)

    response = await act.reverse(found.id)

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_NOT_REVERSIBLE")
    [shown] = [each for each in await act.history(beans) if each["id"] == str(found.id)]
    assert shown["compensates"] == {"id": reversal["id"], "code": reversal["code"]}
    assert (shown["movement_type"], shown["total_value"], shown["unit_cost"]) == ("cost_adjustment", "250.00", "45.0000")


async def test_reversal_and_compensation_go_together(act, db_session, count_ctx, beans, monkeypatch):
    """Case 19: a failure after the reversal line leaves neither."""
    bought = await act.buy(beans, "10", "700.00")
    await act.adjust(beans, "45.00")
    count = len(await lines_of(db_session, beans))

    async def broken(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(movements, "stage_compensation", broken)
    original = await db_session.get(StockMovement, uuid.UUID(bought["id"]))
    item = await repository.get_item(db_session, company_id=count_ctx.company_id, item_id=beans.id)
    with pytest.raises(RuntimeError):
        await movements.stage_reversal(db_session, count_ctx, item, original, reason=REASON)

    assert len(await lines_of(db_session, beans)) == count


@pytest.fixture
def without_compensation(monkeypatch):
    """Reversals as they were written before the Transactions 25."""

    async def none(*args, **kwargs):
        return None

    monkeypatch.setattr(movements, "stage_compensation", none)


async def test_the_report_and_the_repair(act, db_session, company_a, company_b, beans, without_compensation):
    """Cases 20 and 21."""
    old = await act.buy(beans, "10", "700.00")
    await act.adjust(beans, "45.00")
    newer = await act.buy(beans, "10", "900.00")
    reversal = await act.reversed(old["id"])
    await act.reversed(newer["id"])  # after the adjustment: not affected
    lines = len(await lines_of(db_session, beans))

    found = [each for each in await find_missing(db_session) if each.company_id == company_a.id]

    assert [(str(each.reversal_id), each.item_id) for each in found] == [(reversal["id"], beans.id)]
    assert await find_missing(db_session, company_b.id) == []
    assert len(await lines_of(db_session, beans)) == lines
    gap = Decimal((await act.item(beans))["stock_value"]) - await ledger_sum(db_session, beans)
    assert gap == found[0].difference != 0

    start = datetime.now(UTC) - timedelta(seconds=1)
    assert await apply_missing(db_session, company_b.id) == 0
    assert (await apply_missing(db_session, company_a.id), await apply_missing(db_session, company_a.id)) == (1, 0)

    [written] = await compensations(db_session, beans)
    assert (written.actor_name, written.average_cost_after) == ("Sistema", Decimal("0.045"))
    assert written.effective_at >= start
    assert await ledger_sum(db_session, beans) == Decimal((await act.item(beans))["stock_value"])


def test_the_reason_names_the_reversal():
    assert compensation.compensation_reason(uuid.UUID(int=0xABCDEF12 << 96)) == "Compensação do estorno MV-ABCDEF12"
