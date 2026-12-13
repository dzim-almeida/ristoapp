"""The date of a reversal (Inventory 37 §10, cases 01 to 06; count decision 148)."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from src.modules.auth.database.model import User
from src.modules.auth.security.password import hash_password
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.inventory.public import reverse_stock_count
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL
from tests.modules.inventory.test_count_ledger_public import (  # noqa: F401
    CUT,
    line,
    post,
    reference,
    rice,
)

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
BODY = {"password": ADMIN_PASSWORD, "reason": "Lançado no insumo errado"}
ENTRY_VALUE = Decimal("12.00")


async def _entry(db_session, make_item, with_cost, add_movement, *, marker: datetime | None):
    """Stock of 5 kg at R$ 0.008, and an Entrada of 1 kg received 7 days ago at R$ 0.012. The count
    marker is set as given (None = never counted)."""
    item = await make_item(name="Tomate")
    await with_cost(item, 5000, "0.008")
    received = datetime.now(UTC) - timedelta(days=7)
    purchase = await add_movement(
        item, movement_type="purchase", quantity="1000", total_value=ENTRY_VALUE, unit_cost=Decimal("0.012"),
        average_cost_after=Decimal("0.0088"), effective_at=received,
    )  # fmt: skip
    if marker is not None:
        await repository.set_last_counted(db_session, company_id=item.company_id, values={item.id: marker})
    return item, purchase, received


async def _reversal_of(db_session, purchase) -> StockMovement:
    return await db_session.scalar(select(StockMovement).where(StockMovement.reversal_of_id == purchase.id))


async def test_a_count_before_the_entry_keeps_its_date(client, admin_password, db_session, make_item, with_cost, add_movement):
    """Case 01: the last validated count is before the line, so nothing after it moves the date."""
    _, purchase, received = await _entry(
        db_session, make_item, with_cost, add_movement, marker=datetime.now(UTC) - timedelta(days=8)
    )

    response = await client.post(f"{URL}/{purchase.id}/reversal", json=BODY, headers=admin_password["headers"])

    assert response.status_code == 201, response.text
    reversal = await _reversal_of(db_session, purchase)
    assert (reversal.effective_at, reversal.balance_after, reversal.average_cost_after) == (
        received, Decimal(5000), Decimal("0.008"),
    )  # fmt: skip


async def test_a_count_after_the_entry_dates_the_reversal_now(client, admin_password, db_session, make_item, with_cost, add_movement):
    """Case 02: the count measured the item after the Entrada (received 7 days ago, count 2 days ago).
    The reversal falls in the open cycle; balance and average are the ones of case 01."""
    _, purchase, received = await _entry(
        db_session, make_item, with_cost, add_movement, marker=datetime.now(UTC) - timedelta(days=2)
    )
    before = datetime.now(UTC)

    response = await client.post(f"{URL}/{purchase.id}/reversal", json=BODY, headers=admin_password["headers"])

    assert response.status_code == 201, response.text
    reversal = await _reversal_of(db_session, purchase)
    assert before <= reversal.effective_at <= datetime.now(UTC)
    assert reversal.effective_at != received
    assert (reversal.balance_after, reversal.average_cost_after) == (Decimal(5000), Decimal("0.008"))


async def test_a_count_at_the_same_instant_keeps_the_date(client, admin_password, db_session, make_item, with_cost, add_movement):
    """Case 03: the rule is strict (the count must be after the line). A marker before the line
    is in case 01; this is the boundary, marker equal to the date of the line."""
    _, purchase, received = await _entry(db_session, make_item, with_cost, add_movement, marker=None)
    await repository.set_last_counted(
        db_session, company_id=purchase.company_id, values={purchase.item_id: received}
    )

    response = await client.post(f"{URL}/{purchase.id}/reversal", json=BODY, headers=admin_password["headers"])

    assert response.status_code == 201, response.text
    assert (await _reversal_of(db_session, purchase)).effective_at == received


async def test_an_item_never_counted_keeps_the_date(client, admin_password, db_session, make_item, with_cost, add_movement):
    """Case 04: last_counted_at is null."""
    item, purchase, received = await _entry(db_session, make_item, with_cost, add_movement, marker=None)
    assert await db_session.scalar(select(InventoryItem.last_counted_at).where(InventoryItem.id == item.id)) is None

    response = await client.post(f"{URL}/{purchase.id}/reversal", json=BODY, headers=admin_password["headers"])

    assert response.status_code == 201, response.text
    assert (await _reversal_of(db_session, purchase)).effective_at == received


async def test_a_whole_count_reversal_keeps_the_date_of_the_cut(db_session, count_ctx, rice):  # noqa: F811
    """Case 05 (regression, Stock-Count 17 and count decision 114): the reversal of a count takes
    the date of its cut, whatever the marker says."""
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-3000"), ref=ref)

    await reverse_stock_count(
        db_session, count_ctx, ref, reason="Contagem errada, refazer", previous_counted_at={rice.id: None}
    )

    [reversal] = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == rice.id, StockMovement.movement_type == "reversal")
    )
    assert reversal.effective_at == CUT


async def test_a_count_and_a_reversal_at_once(committed_company, make_item_over_api):
    """Case 06: the item lock serializes a validation and a reversal. Here the validation holds the
    item first and commits its marker; the reversal waits and then sees it, so it is dated now."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    item_id, purchase_id, received = make_item_over_api
    factory = committed_company["factory"]

    async def validate():
        async with factory() as session:
            item = await repository.get_item(session, company_id=committed_company["company"].id, item_id=item_id, for_update=True)
            await asyncio.sleep(0.3)  # the reversal request arrives while the lock is held
            await repository.set_last_counted(
                session, company_id=committed_company["company"].id, values={item.id: datetime.now(UTC)}
            )
            await session.commit()

    async def reverse():
        await asyncio.sleep(0.1)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.post(f"{URL}/{purchase_id}/reversal", json=BODY, headers=committed_company["admin"])

    _, response = await asyncio.gather(validate(), reverse())

    assert response.status_code == 201, response.text
    async with factory() as session:
        reversal = await session.scalar(select(StockMovement).where(StockMovement.reversal_of_id == purchase_id))
        assert reversal.effective_at > received
        assert reversal.balance_after == Decimal(10000)


@pytest.fixture
async def make_item_over_api(committed_company, item_payload):
    """An item with 10 kg and a purchase of 2 kg received 7 days ago, both through the API, and the
    admin with a real password (committed, so the concurrent requests see them)."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    received = datetime.now(UTC) - timedelta(days=7)
    async with committed_company["factory"]() as session:
        await session.execute(
            update(User).where(User.id == committed_company["admin_id"]).values(password_hash=await hash_password(ADMIN_PASSWORD))
        )
        await session.commit()
    body = item_payload(
        category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id), packages=[],
        initial_stock={"quantity": "10", "unit": "kg"}, initial_cost={"total_value": "100.00"},
    )  # fmt: skip
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        item = await client.post(ITEMS_URL, json=body, headers=committed_company["admin"])
        assert item.status_code == 201, item.text
        item_id = item.json()["data"]["id"]
        purchase = await client.post(
            URL,
            json={
                "movement_type": "purchase", "item_id": item_id, "quantity": "2", "unit": "kg",
                "cost": {"total_value": "20.00"}, "received_at": received.isoformat(),
            },
            headers=committed_company["admin"],
        )
        assert purchase.status_code == 201, purchase.text
    return uuid.UUID(item_id), uuid.UUID(purchase.json()["data"]["id"]), received
