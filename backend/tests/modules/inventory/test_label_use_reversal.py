"""POST /inventory/label-uses/{id}/reversal (Inventory 38 §10, cases 09 to 20)."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update

from src.main import app
from src.modules.auth.database.model import User
from src.modules.inventory.database.model import (
    InventoryItem,
    StockLabelReturn,
    StockLabelUse,
    StockLot,
    StockMovement,
)
from src.modules.inventory.public import LabelUseRequest, StockOrigin, StockReference, reverse_label_reading, use_label
from tests.modules.inventory.conftest import ADMIN_PASSWORD, assert_lot_invariants, error, seed_committed_lot
from tests.modules.inventory.label_helpers import read_in_order
from tests.modules.inventory.test_count_ledger_concurrency import slow_balance_read  # noqa: F401
from tests.modules.inventory.test_label_use_api import (
    URL,
    assert_labels_match,
    balances,
    label_lines,
    portioned,  # noqa: F401
    read,
    sauce,  # noqa: F401
    status_of,
    whole,  # noqa: F401
)

pytestmark = pytest.mark.anyio

REASON = "Lida por engano ontem"
BODY = {"password": ADMIN_PASSWORD, "reason": REASON}


async def used(client, headers, lot, number: int = 1) -> dict:
    response = await read(client, headers, lot, number)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def reverse(client, headers, use: dict, **body):
    return client.post(f"{URL}/{use['id']}/reversal", json=BODY | body, headers=headers)


async def reversal_of(session, use: dict) -> StockMovement | None:
    stored = await session.get(StockLabelUse, uuid.UUID(use["id"]))
    return await session.scalar(select(StockMovement).where(StockMovement.reversal_of_id == stored.movement_id))


async def test_a_portion_reading_is_reversed(client, admin_password, db_session, sauce, portioned):  # noqa: F811
    """Case 09."""
    use = await used(client, admin_password["headers"], portioned)

    response = await reverse(client, admin_password["headers"], use)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (data["id"], data["reversed"], data["can_reverse"], data["reversal_refusal"]) == (
        use["id"], True, False, "LABEL_USE_ALREADY_REVERSED",
    )  # fmt: skip
    back = await reversal_of(db_session, use)
    assert (back.movement_type, back.quantity, back.total_value, back.reason) == ("reversal", Decimal(500), Decimal("6.40"), REASON)
    assert await status_of(db_session, portioned) == "stored"
    assert await balances(db_session, sauce, portioned) == (Decimal(5000), Decimal(5000))
    await assert_labels_match(db_session, portioned)
    await assert_lot_invariants(db_session, sauce)


async def test_a_pot_reading_is_reversed(client, admin_password, db_session, sauce, make_lot):  # noqa: F811
    """Case 10."""
    pot = await make_lot(sauce, code="OP-2026-087", quantity=3200, cost="0.0128")
    use = await used(client, admin_password["headers"], pot)

    response = await reverse(client, admin_password["headers"], use)

    assert response.status_code == 201, response.text
    assert await balances(db_session, sauce, pot) == (Decimal(3200), Decimal(3200))
    assert await status_of(db_session, pot) == "stored"
    assert (await read(client, admin_password["headers"], pot)).status_code == 201  # it can be read again
    await assert_lot_invariants(db_session, sauce)


async def test_a_wrong_password(client, admin_password, db_session, sauce, portioned):  # noqa: F811
    """Case 11."""
    use = await used(client, admin_password["headers"], portioned)

    response = await reverse(client, admin_password["headers"], use, password="Errada@123")

    assert (response.status_code, error(response)["code"]) == (422, "INVALID_PASSWORD")
    assert await reversal_of(db_session, use) is None
    assert await status_of(db_session, portioned) == "used"


@pytest.mark.parametrize("reason", ["curto", "", "         "])
async def test_a_short_reason(client, admin_password, portioned, reason):  # noqa: F811
    """Case 12."""
    use = await used(client, admin_password["headers"], portioned)

    response = await reverse(client, admin_password["headers"], use, reason=reason)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin_reverses(client, admin_password, headers_of, db_session, portioned, role):  # noqa: F811
    """Case 13."""
    use = await used(client, admin_password["headers"], portioned)

    response = await reverse(client, headers_of[role], use)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert await reversal_of(db_session, use) is None


async def test_a_second_reversal_is_refused(client, admin_password, db_session, sauce, portioned):  # noqa: F811
    """Case 14 (in sequence)."""
    use = await used(client, admin_password["headers"], portioned)
    await reverse(client, admin_password["headers"], use)

    again = await reverse(client, admin_password["headers"], use)

    assert (again.status_code, error(again)["code"]) == (409, "LABEL_USE_ALREADY_REVERSED")
    assert error(again)["message"] == "Esta leitura já foi estornada."
    lines = [line for line in await label_lines(db_session, sauce)]
    assert len(lines) == 1


async def test_two_reversals_at_once(committed_company, slow_balance_read):  # noqa: F811
    """Case 14 (in parallel): one reversal line only."""
    from src.modules.auth.security.password import hash_password

    company = committed_company
    item, lot = await seed_committed_lot(company, quantity=2000, portions=(4, 500))
    async with company["factory"]() as session:
        await session.execute(
            update(User).where(User.id == company["admin_id"]).values(password_hash=await hash_password(ADMIN_PASSWORD))
        )
        await session.commit()
    headers = company["admin"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        made = await http.post(URL, json={"lot_id": str(lot.id), "portion_number": 1}, headers=headers)
        use_id = made.json()["data"]["id"]
        responses = await asyncio.wait_for(
            asyncio.gather(*(http.post(f"{URL}/{use_id}/reversal", json=BODY, headers=headers) for _ in range(2))), timeout=30
        )
    assert sorted(r.status_code for r in responses) == [201, 409], [r.text for r in responses]
    assert next(r for r in responses if r.status_code == 409).json()["error"]["code"] == "LABEL_USE_ALREADY_REVERSED"
    async with company["factory"]() as session:
        reversals = list(
            await session.scalars(
                select(StockMovement.id).where(StockMovement.item_id == item.id, StockMovement.movement_type == "reversal")
            )
        )
        balance = await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id))
    assert (len(reversals), balance) == (1, Decimal(2000))


async def test_a_reading_superseded_by_a_later_one(client, admin_password, db_session, portioned):  # noqa: F811
    """Case 15: reversed, read again; the first reading is not reversible any more."""
    headers = admin_password["headers"]
    first = await used(client, headers, portioned)
    await reverse(client, headers, first)
    second = await used(client, headers, portioned)

    old = await reverse(client, headers, first)
    current = await reverse(client, headers, second)

    assert (old.status_code, error(old)["code"]) == (409, "LABEL_REVERSAL_NOT_ALLOWED")
    assert current.status_code == 201


async def test_a_reading_with_an_old_return(client, admin_password, db_session, portioned):  # noqa: F811
    """Case 16: the history of the old returns blocks the reversal."""
    use = await used(client, admin_password["headers"], portioned)
    stored = await db_session.get(StockLabelUse, uuid.UUID(use["id"]))
    db_session.add(
        StockLabelReturn(
            company_id=stored.company_id, created_by=stored.created_by, use_id=stored.id, movement_id=stored.movement_id,
            kind="return", quantity=Decimal(100), actor_name="Antigo",
        )
    )  # fmt: skip
    await db_session.flush()

    response = await reverse(client, admin_password["headers"], use)

    assert (response.status_code, error(response)["code"]) == (409, "LABEL_REVERSAL_NOT_ALLOWED")


async def test_a_reading_before_a_count_is_dated_now(client, admin_password, db_session, sauce, portioned):  # noqa: F811
    """Case 17 (decision 148)."""
    use = await used(client, admin_password["headers"], portioned)
    await db_session.execute(
        update(InventoryItem).where(InventoryItem.id == sauce.id).values(last_counted_at=datetime.now(UTC))
    )  # a count measured the item after the reading
    await db_session.flush()
    before = datetime.now(UTC)

    response = await reverse(client, admin_password["headers"], use)

    assert response.status_code == 201, response.text
    back = await reversal_of(db_session, use)
    assert before <= back.effective_at <= datetime.now(UTC)


async def test_a_reading_inside_an_order(client, admin_password, db_session, count_ctx, make_item, make_lot, portioned):  # noqa: F811
    """Case 18: reversed here; the movement route keeps refusing it."""
    base = await make_item(name="Base", kind="semi_prepared")
    made = await make_lot(base, code="OP-2026-100", quantity=4000, expires_in=48)
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=made.reference_id, code=made.code)
    use = await read_in_order(db_session, count_ctx, portioned, 1, reference)  # an old reading inside an order
    stored = await db_session.get(StockLabelUse, uuid.UUID(use["id"]))

    refused = await client.post(f"/api/v1/inventory/movements/{stored.movement_id}/reversal", json=BODY, headers=admin_password["headers"])
    response = await reverse(client, admin_password["headers"], use)

    assert (refused.status_code, error(refused)["code"]) == (409, "PRODUCTION_MOVEMENT_NOT_REVERSIBLE")
    assert response.status_code == 201, response.text
    assert (await reversal_of(db_session, use)).origin is None
    assert await status_of(db_session, portioned) == "stored"


async def test_an_expired_lot_is_accepted(client, admin_password, db_session, sauce, portioned):  # noqa: F811
    """Case 19."""
    use = await used(client, admin_password["headers"], portioned)
    lot = await db_session.get(StockLot, portioned.id)
    lot.expires_at = datetime.now(UTC) - timedelta(hours=1)
    await db_session.flush()

    response = await reverse(client, admin_password["headers"], use)

    assert response.status_code == 201, response.text
    assert await balances(db_session, sauce, portioned) == (Decimal(5000), Decimal(5000))
    assert (await read(client, admin_password["headers"], portioned)).status_code == 409  # still expired


async def test_another_company_gets_not_found(client, admin_password, as_admin_b, portioned):  # noqa: F811
    """Case 20."""
    use = await used(client, admin_password["headers"], portioned)

    other = await reverse(client, as_admin_b, use)
    unknown = await client.post(f"{URL}/{uuid.uuid4()}/reversal", json=BODY, headers=admin_password["headers"])

    assert (other.status_code, error(other)["code"]) == (404, "LABEL_USE_NOT_FOUND")
    assert unknown.status_code == 404


async def test_the_reading_reversal_of_the_contract_never_commits(db_session, sauce, portioned, count_ctx):  # noqa: F811
    """Stock-Count 16, Revision 8 (D5): the contract reverses a reading inside the caller's transaction,
    with no password (the caller checks it once) and without a commit."""
    out = await use_label(db_session, count_ctx, LabelUseRequest(lot_id=portioned.id, portion_number=1))
    use = {"id": str(out.id)}

    done = await reverse_label_reading(db_session, count_ctx, out.id, reason="Contagem CONT-1")
    await db_session.flush()

    assert (done.id, done.reversed) == (out.id, True)
    back = await reversal_of(db_session, use)
    assert (back.movement_type, back.quantity, back.reason) == ("reversal", Decimal(500), "Contagem CONT-1")
    assert await status_of(db_session, portioned) == "stored"
    await assert_labels_match(db_session, portioned)
    await assert_lot_invariants(db_session, sauce)


async def test_the_reading_reversal_of_the_contract_keeps_the_rules(db_session, sauce, portioned, count_ctx):  # noqa: F811
    """Not found and already reversed answer as the route does."""
    from src.core.errors import AppError

    out = await use_label(db_session, count_ctx, LabelUseRequest(lot_id=portioned.id, portion_number=1))
    await reverse_label_reading(db_session, count_ctx, out.id, reason="Contagem CONT-1")

    with pytest.raises(AppError) as again:
        await reverse_label_reading(db_session, count_ctx, out.id, reason="Contagem CONT-1")
    with pytest.raises(AppError) as missing:
        await reverse_label_reading(db_session, count_ctx, uuid.uuid4(), reason="Contagem CONT-1")

    assert again.value.code == "LABEL_USE_ALREADY_REVERSED"
    assert missing.value.code == "LABEL_USE_NOT_FOUND"
