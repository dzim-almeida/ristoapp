"""Reversal of a whole posting (Sales 08 §10, cases 19 to 36)."""

import asyncio
import hashlib
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, update

from src.main import app
from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.sales.database.model import SalePostingLine
from src.modules.sales.services import reversing
from tests.modules.inventory.conftest import ADMIN_PASSWORD
from tests.modules.inventory.test_sale_ledger_concurrency import _raw_item, slow_balance_read  # noqa: F401
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, sold
from tests.modules.sales.test_sales_confirm_concurrency import _recipe

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
REASON = "Arquivo do período errado"


def error(response) -> dict:
    return response.json()["error"]


@pytest.fixture
def gerente(admin_password) -> dict:
    """An admin with a real password (Gerente A)."""
    return admin_password["headers"]


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def reverse(client, headers, posting_id, password: str = ADMIN_PASSWORD, reason: str = REASON):
    return client.post(f"{URL}/{posting_id}/reversal", json={"password": password, "reason": reason}, headers=headers)


async def balances(db_session, *items) -> list[Decimal]:
    result = []
    for item in items:
        result.append(
            await db_session.scalar(
                select(StockMovement.balance_after).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number.desc()).limit(1)
            )
        )
    return result


@pytest.fixture
async def pizza_posting(client, gerente, kitchen, link_recipe):
    await link_recipe("1577", kitchen["pizza"])
    return await confirm(client, gerente, file_body(sold("001577", "PIZZA GRANDE", "10")))


async def test_reverse_the_posting(client, gerente, db_session, kitchen, link_recipe):
    """Case 19."""
    await link_recipe("1577", kitchen["pizza"])
    before = await balances(db_session, kitchen["farinha"], kitchen["queijo"], kitchen["molho"])
    posting = await confirm(client, gerente, file_body(sold("001577", "PIZZA GRANDE", "10")))

    response = await reverse(client, gerente, posting["id"])

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["reversal"]["reason"], data["reversal"]["reversed_by_name"]) == ("reversed", REASON, "Gerente A")
    lines = list(await db_session.scalars(select(StockMovement).where(StockMovement.movement_type == "reversal")))
    assert len(lines) == 3
    assert {(line.origin, line.reference_code, line.reason) for line in lines} == {
        ("sales", posting["code"], f"Estorno de {posting['code']}: {REASON}")
    }
    assert await balances(db_session, kitchen["farinha"], kitchen["queijo"], kitchen["molho"]) == before


@pytest.mark.parametrize("password", ["errada-123", "", "x" * 129])
async def test_a_wrong_password(client, gerente, db_session, pizza_posting, password):
    """Case 20."""
    response = await reverse(client, gerente, pizza_posting["id"], password=password)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("INVALID_PASSWORD", "password")
    assert (await client.get(f"{URL}/{pizza_posting['id']}", headers=gerente)).json()["data"]["status"] == "confirmed"


@pytest.mark.parametrize("reason", ["x" * 9, "x" * 401, " " * 12])
async def test_the_justification(client, gerente, pizza_posting, reason):
    """Case 21."""
    response = await reverse(client, gerente, pizza_posting["id"], reason=reason)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_repeated_reversal(client, gerente, pizza_posting):
    """Case 22."""
    await reverse(client, gerente, pizza_posting["id"])

    response = await reverse(client, gerente, pizza_posting["id"])

    assert (response.status_code, error(response)["code"]) == (409, "POSTING_ALREADY_REVERSED")


async def test_resolutions_are_reversed_and_shortfalls_closed(client, gerente, db_session, kitchen, link_recipe, add_movement):
    """Cases 23 and 24."""
    await link_recipe("1577", kitchen["pizza"])
    before = await balances(db_session, kitchen["farinha"])
    posting = await confirm(client, gerente, file_body(sold("001577", "PIZZA GRANDE", "24")))  # Farinha misses 1200 g
    await add_movement(kitchen["farinha"], movement_type="purchase", quantity="500", input_unit="g", total_value=Decimal("5.00"), unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"))
    resolved = await client.post(f"{SALES_URL}/shortfalls/resolve", json={"item_id": str(kitchen["farinha"].id)}, headers=gerente)
    assert resolved.json()["data"]["resolved"] == "0.500"

    response = await reverse(client, gerente, posting["id"])

    assert response.status_code == 200, response.text
    reversals = await db_session.scalar(
        select(func.count()).where(StockMovement.item_id == kitchen["farinha"].id, StockMovement.movement_type == "reversal")
    )
    assert reversals == 2  # the confirmation's line and the resolution's
    assert await balances(db_session, kitchen["farinha"]) == [before[0] + 500]
    cancelled = await db_session.scalar(select(func.count()).where(SalePostingLine.cancelled_at.is_not(None)))
    assert cancelled == 3
    assert (await client.get(f"{SALES_URL}/shortfalls", headers=gerente)).json()["data"] == []
    listed = (await client.get(URL, headers=gerente)).json()["data"][0]
    assert listed["items_with_shortfall"] == 0


async def test_a_posting_without_ledger_lines(client, gerente, kitchen, make_item, make_recipe, monkeypatch):
    """Case 25 (D3)."""
    sal = await make_item(name="Sal")
    posting = await confirm(client, gerente, manual_body(recipe_line(await make_recipe("Prato", lines=[(sal, 10)]), "1")))
    calls = []

    async def spy(*args, **kwargs):
        calls.append(1)

    monkeypatch.setattr(reversing, "reverse_sale_posting", spy)

    response = await reverse(client, gerente, posting["id"])

    assert (response.status_code, calls) == (200, [])
    assert response.json()["data"]["shortfalls_pending"] == 0


async def test_the_average_is_replayed(client, gerente, db_session, kitchen, link_recipe, add_movement):
    """Case 26."""
    await link_recipe("1577", kitchen["pizza"])
    posting = await confirm(client, gerente, file_body(sold("001577", "PIZZA GRANDE", "10")))  # Farinha 3000 of 6000 at 0.010
    await add_movement(kitchen["farinha"], movement_type="purchase", quantity="3000", input_unit="g", total_value=Decimal("60.00"), unit_cost=Decimal("0.02"), average_cost_after=Decimal("0.015"))

    await reverse(client, gerente, posting["id"])

    last = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == kitchen["farinha"].id).order_by(StockMovement.entry_number.desc()).limit(1)
    )
    assert (last.balance_after, last.average_cost_after) == (Decimal(9000), Decimal("0.01333333"))  # (60 + 60) / 9000


async def test_the_lots_come_back(client, gerente, db_session, kitchen, pizza_posting):
    """Case 27."""
    await reverse(client, gerente, pizza_posting["id"])

    balance = await db_session.scalar(select(StockLot.balance).where(StockLot.id == kitchen["valid"].id).execution_options(populate_existing=True))
    assert balance == Decimal(3000)


async def test_the_file_may_be_posted_again(client, gerente, kitchen, link_recipe):
    """Case 28."""
    await link_recipe("1577", kitchen["pizza"])
    data = b"codigo,nome,quantidade\n001577,PIZZA GRANDE,1\n"
    sha = hashlib.sha256(data).hexdigest()
    body = file_body(sold("001577", "PIZZA GRANDE", "1"), sha=sha)
    posting = await confirm(client, gerente, body)
    await reverse(client, gerente, posting["id"])

    imported = await client.post(f"{SALES_URL}/imports", files={"file": ("vendas.csv", data, "text/csv")}, headers=gerente)
    again = await client.post(URL, json=body, headers=gerente)

    assert [n["code"] for n in imported.json()["data"]["reversed_postings"]] == [posting["code"]]
    assert again.status_code == 201, again.text


async def test_the_movements_after_the_reversal(client, gerente, pizza_posting):
    """Case 29."""
    await reverse(client, gerente, pizza_posting["id"])
    now = datetime.now(UTC)
    period = {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}

    rows = (await client.get("/api/v1/inventory/movements", params={"origin": "sales", "page_size": 100}, headers=gerente)).json()["data"]
    summary = (await client.get("/api/v1/inventory/movements/summary", params=period, headers=gerente)).json()["data"]

    sales = [row for row in rows if row["movement_type"] == "sale_consumption"]
    reversals = [row for row in rows if row["movement_type"] == "reversal"]
    assert len(sales) == len(reversals) == 3
    assert all(row["reversed_by"] is not None for row in sales)
    assert all(row["reference"]["code"] == pizza_posting["code"] for row in reversals)
    assert (summary["production_use_value"], summary["reversals_count"]) == ("0.00", 0)


async def test_roles(client, as_stockist, as_cook, pizza_posting):
    """Case 30."""
    for headers in (as_stockist, as_cook):
        response = await reverse(client, headers, pizza_posting["id"])
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await reverse(client, {}, pizza_posting["id"])).status_code == 401


async def test_another_company_is_a_404_before_the_password(client, as_admin_b, pizza_posting, monkeypatch):
    """Case 31."""
    calls = []

    async def spy(*args, **kwargs):
        calls.append(1)
        return True

    monkeypatch.setattr(reversing, "verify_user_password", spy)

    response = await reverse(client, as_admin_b, pizza_posting["id"])

    assert (response.status_code, error(response)["code"], calls) == (404, "POSTING_NOT_FOUND", [])


async def test_the_password_is_the_admin_s_own(client, db_session, company_a, pizza_posting):
    """Case 32: another admin of the company sends Gerente A's password."""
    from src.modules.auth.security.password import hash_password
    from tests.modules.team.conftest import bearer, create_member

    other, _ = await create_member(db_session, company_a, name="Outro Admin", role="admin", password_hash=await hash_password("Outra@2026"))

    response = await reverse(client, bearer(other, company_a, "admin"), pizza_posting["id"])

    assert (response.status_code, error(response)["code"]) == (422, "INVALID_PASSWORD")


async def test_the_log_keeps_no_secret(client, gerente, pizza_posting, caplog):
    """Case 35."""
    with caplog.at_level(logging.INFO, logger="src.modules.sales.services.reversing"):
        await reverse(client, gerente, pizza_posting["id"])

    [record] = [r for r in caplog.records if r.getMessage() == "sales_posting_reversed"]
    assert record.posting_id == pizza_posting["id"]
    text = repr(record.__dict__)
    assert ADMIN_PASSWORD not in text and REASON not in text


async def test_the_code_is_never_reused(client, gerente, kitchen, pizza_posting):
    """Case 36."""
    await reverse(client, gerente, pizza_posting["id"])

    again = await confirm(client, gerente, manual_body(recipe_line(kitchen["pizza"], "1")))

    assert again["code"][-3:] == "002"


# --- real concurrency (committed_sales_company) ------------------------------------------------


@pytest.fixture
async def committed_password(committed_sales_company):
    """The committed admin gets a real password hash."""
    from src.modules.auth.database.model import User
    from src.modules.auth.security.password import hash_password

    async with committed_sales_company["factory"]() as session:
        await session.execute(
            update(User).where(User.id == committed_sales_company["admin_id"]).values(password_hash=await hash_password(ADMIN_PASSWORD))
        )
        await session.commit()
    return committed_sales_company


async def _post(http, company, url: str, body: dict):
    return await http.post(url, json=body, headers=company["admin"])


async def test_two_concurrent_reversals(committed_password, slow_balance_read):
    """Case 33."""
    company = committed_password
    flour = await _raw_item(company, "Farinha", grams=50000)
    recipe = await _recipe(company, "Pizza", [(flour, 300)])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        posting = (await _post(http, company, URL, manual_body(recipe_line(recipe, "10")))).json()["data"]
        body = {"password": ADMIN_PASSWORD, "reason": REASON}
        responses = await asyncio.gather(*(_post(http, company, f"{URL}/{posting['id']}/reversal", body) for _ in range(2)))

    assert sorted(r.status_code for r in responses) == [200, 409], [r.text for r in responses]
    async with company["factory"]() as session:
        reversals = await session.scalar(select(func.count()).where(StockMovement.item_id == flour.id, StockMovement.movement_type == "reversal"))
    assert reversals == 1


async def test_reversal_and_resolution_never_deadlock(committed_password, slow_balance_read):
    """Case 34, in three rounds."""
    company = committed_password
    body = {"password": ADMIN_PASSWORD, "reason": REASON}
    for round_ in range(3):
        flour = await _raw_item(company, f"Farinha {round_}", grams=1000)
        recipe = await _recipe(company, f"Pizza {round_}", [(flour, 300)])
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            posting = (await _post(http, company, URL, manual_body(recipe_line(recipe, "5")))).json()["data"]  # misses 500 g
            await _post(http, company, "/api/v1/inventory/movements", {
                "movement_type": "purchase", "item_id": str(flour.id), "quantity": "1", "unit": "kg", "cost": {"total_value": "10.00"},
            })  # fmt: skip
            reversal, resolution = await asyncio.wait_for(
                asyncio.gather(
                    _post(http, company, f"{URL}/{posting['id']}/reversal", body),
                    _post(http, company, f"{SALES_URL}/shortfalls/resolve", {"item_id": str(flour.id)}),
                ),
                timeout=30,
            )

        assert reversal.status_code == 200, reversal.text
        assert resolution.status_code in (200, 404), resolution.text
        async with company["factory"]() as session:
            net = await session.scalar(
                select(func.coalesce(func.sum(StockMovement.quantity), 0)).where(
                    StockMovement.item_id == flour.id, StockMovement.origin == "sales"
                )
            )
        assert net == 0  # every write-off of the posting was reversed
