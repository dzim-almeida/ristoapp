"""Stress of the reversal compensation (Transactions 25 §10, cases 24 to 26): random ledgers through the
use cases, and parallel requests with real sessions and commits."""

import asyncio
import random
import uuid
from collections import Counter
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, update

from src.main import app
from src.modules.auth.database.model import User
from src.modules.auth.security.password import hash_password
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.schemas.items import CostAdjustmentRequest
from src.modules.inventory.schemas.movements import ProductionUseRequest, PurchaseRequest
from src.modules.inventory.services import movements
from src.modules.inventory.services.cost_adjustment import adjust_cost
from src.modules.inventory.valuation import stock_value
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
REASON = "Lançado em duplicidade"
LEDGERS = 200
STEPS = 10


async def _gap(session, item) -> Decimal:
    """What the ledger lacks to add up to the stock value."""
    latest = await repository.latest_line(session, company_id=item.company_id, item_id=item.id)
    if latest is None:
        return Decimal(0)
    stmt = select(func.sum(StockMovement.total_value)).where(StockMovement.item_id == item.id)
    return stock_value(latest.balance_after, latest.average_cost_after) - Decimal(await session.scalar(stmt))


async def test_random_ledgers_never_drift_on_a_reversal_after_an_adjustment(db_session, count_ctx, make_item):
    """Case 24: purchases, exits, adjustments and reversals in any order. A reversal older than an
    adjustment leaves the difference between ledger and stock value exactly as it was."""
    rng = random.Random(20261223)
    checked = 0
    for number in range(LEDGERS):
        item = await make_item(name=f"Insumo {number}")
        open_lines: list[tuple[StockMovement, bool]] = []  # (line, adjusted after it)
        balance = 0
        for _ in range(STEPS):
            step = rng.choice(["buy", "buy", "use", "adjust", "reverse", "reverse"])
            if step == "buy" or not open_lines:
                grams = rng.choice([1, 333, 1000, rng.randint(1, 50000)])
                payload = PurchaseRequest.model_validate(
                    {"movement_type": "purchase", "item_id": str(item.id), "quantity": str(grams), "unit": "g",
                     "cost": {"total_value": str(Decimal(rng.randint(1, 900000)) / 100)}}
                )  # fmt: skip
                open_lines.append((await movements.stage_movement(db_session, count_ctx, payload), False))
                balance += grams
            elif step == "use" and balance:
                grams = rng.choice([balance, rng.randint(1, balance)])
                payload = ProductionUseRequest.model_validate(
                    {"movement_type": "production_use", "item_id": str(item.id), "quantity": str(grams), "unit": "g", "reason": "Uso"}
                )
                open_lines.append((await movements.stage_movement(db_session, count_ctx, payload), False))
                balance -= grams
            elif step == "adjust":
                lines = await db_session.scalar(
                    select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item.id)
                )
                cost = str(Decimal(rng.randint(1, 900000)) / 100)
                await adjust_cost(db_session, count_ctx, item.id, CostAdjustmentRequest(unit_cost=cost, reason=REASON))
                written = await db_session.scalar(
                    select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item.id)
                )
                if written > lines:
                    open_lines = [(line, True) for line, _ in open_lines]
            elif step == "reverse":
                fits = [each for each in open_lines if balance - each[0].quantity >= 0]
                if not fits:
                    continue
                line, adjusted = rng.choice(fits)
                gap = await _gap(db_session, item)
                await movements.stage_reversal(db_session, count_ctx, item, line, reason=REASON)
                open_lines.remove((line, adjusted))
                balance = int(balance - line.quantity)
                if adjusted:
                    checked += 1
                    assert await _gap(db_session, item) == gap, f"ledger {number}"
        latest = await repository.latest_line(db_session, company_id=item.company_id, item_id=item.id)
        assert latest is None or latest.balance_after == balance
    assert checked > 100  # the story really happens


@pytest.fixture
async def stocked(committed_company, item_payload):
    """100 kg at R$ 50/kg in a company with real commits, and an admin with a real password."""
    async with committed_company["factory"]() as session:
        await session.execute(
            update(User)
            .where(User.id == committed_company["admin_id"])
            .values(password_hash=await hash_password(ADMIN_PASSWORD))
        )
        await session.commit()
    body = item_payload(
        category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id), packages=[],
        initial_stock={"quantity": "100", "unit": "kg"}, initial_cost={"total_value": "5000.00"},
    )  # fmt: skip
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=committed_company["admin"]) as client:
        created = await client.post(ITEMS_URL, json=body)
        assert created.status_code == 201, created.text
        yield client, created.json()["data"]["id"], committed_company["factory"]


def _buy(client, item_id: str, kg: int, total: int):
    return client.post(
        URL,
        json={"movement_type": "purchase", "item_id": item_id, "quantity": str(kg), "unit": "kg", "cost": {"total_value": f"{total}.00"}},
    )


def _use(client, item_id: str, kg: int):
    return client.post(
        URL, json={"movement_type": "production_use", "item_id": item_id, "quantity": str(kg), "unit": "kg", "reason": "Uso"}
    )


def _adjust(client, item_id: str, cost: int):
    return client.post(f"{ITEMS_URL}/{item_id}/cost-adjustment", json={"unit_cost": f"{cost}.00", "reason": REASON})


def _reverse(client, movement_id: str):
    return client.post(f"{URL}/{movement_id}/reversal", json={"password": ADMIN_PASSWORD, "reason": REASON})


async def _ledger(factory, item_id: str) -> list[StockMovement]:
    async with factory() as session:
        stmt = select(StockMovement).where(StockMovement.item_id == uuid.UUID(item_id)).order_by(StockMovement.entry_number)
        return list(await session.scalars(stmt))


async def test_many_reversals_of_the_same_line(stocked):
    """Case 25: one of twenty wins, with one compensation."""
    client, item_id, factory = stocked
    bought = (await _buy(client, item_id, 10, 700)).json()["data"]["id"]
    assert (await _adjust(client, item_id, 45)).status_code == 200

    responses = await asyncio.gather(*(_reverse(client, bought) for _ in range(20)))

    assert Counter(each.status_code for each in responses) == {201: 1, 409: 19}
    lines = await _ledger(factory, item_id)
    assert [line.movement_type for line in lines].count("reversal") == 1
    assert len([line for line in lines if line.compensates_id]) == 1
    assert sum(line.total_value for line in lines) == Decimal("4500.00")


async def test_reversals_purchases_exits_and_adjustments_at_once(stocked):
    """Case 26: thirty requests on one item, in ten waves."""
    client, item_id, factory = stocked
    rng = random.Random(7)
    codes: Counter = Counter()
    pending = [(await _buy(client, item_id, n + 1, 100 * (n + 3))).json()["data"]["id"] for n in range(10)]
    for _ in range(10):
        olds, pending = pending[:10], pending[10:]
        calls = (
            [_reverse(client, old) for old in olds]
            + [_buy(client, item_id, rng.randint(1, 9), rng.randint(50, 900)) for _ in range(10)]
            + [_use(client, item_id, rng.randint(1, 5)) for _ in range(5)]
            + [_adjust(client, item_id, rng.randint(30, 80)) for _ in range(5)]
        )
        rng.shuffle(calls)
        responses = await asyncio.gather(*calls)
        codes.update(each.status_code for each in responses)
        pending += [
            each.json()["data"]["id"]
            for each in responses
            if each.status_code == 201 and each.json()["data"]["movement_type"] == "purchase"
        ]

    assert set(codes) <= {200, 201, 409}, codes  # 409: no stock left for an exit or a reversal
    lines = await _ledger(factory, item_id)
    balance, by_id = Decimal(0), {line.id: line for line in lines}
    adjusted = 0
    for index, line in enumerate(lines):
        balance += line.quantity
        assert line.balance_after == balance
        if line.movement_type != "reversal":
            continue
        original = by_id[line.reversal_of_id]
        between = [
            each for each in lines
            if original.entry_number < each.entry_number < line.entry_number
            and each.movement_type == "cost_adjustment" and each.compensates_id is None
        ]  # fmt: skip
        extra = [each for each in lines if each.compensates_id == line.id]
        before, last = lines[index - 1], (extra or [line])[-1]
        if between:
            adjusted += 1
            change = stock_value(line.balance_after, line.average_cost_after) - stock_value(
                before.balance_after, before.average_cost_after
            )
            assert change == line.total_value + sum(each.total_value for each in extra)
            assert last.entry_number - line.entry_number == len(extra)  # right after its reversal
        else:
            assert extra == []
    assert adjusted > 20
