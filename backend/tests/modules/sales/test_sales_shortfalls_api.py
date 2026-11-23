"""Shortfalls per item and their resolution (Sales 07 §10, cases 01 to 22 and 26 to 30)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLot, StockMovement, StockSeparation
from src.modules.sales.database.model import SalePostingLine, SaleShortfallResolution
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/shortfalls"


def error(response) -> dict:
    return response.json()["error"]


@pytest.fixture
def add_line(db_session, company_a):
    """A line of a posting with a shortfall (nothing posted unless given), straight into the database."""

    async def factory(posting, item, shortfall, *, reason: str = "NO_STOCK", posted="0", **columns) -> SalePostingLine:
        shortfall, posted = Decimal(str(shortfall)), Decimal(str(posted))
        line = SalePostingLine(
            company_id=posting.company_id, posting_id=posting.id, item_id=item.id, item_name=item.name,
            requested=shortfall + posted, posted=posted, shortfall=shortfall, balance_after=Decimal(0),
            shortfall_reason=reason if shortfall > 0 else None, total_value=Decimal("0.00"), **columns,
        )  # fmt: skip
        db_session.add(line)
        await db_session.flush()
        return line

    return factory


@pytest.fixture
async def scenario(make_item, make_posting, add_line):
    """§10: VD-2026-001 (10–16/11) misses Farinha 1200 g and Queijo 300 g; VD-2026-002 (17–18/11)
    misses Farinha 500 g. Farinha and Queijo without any balance."""
    farinha = await make_item(name="Farinha")
    queijo = await make_item(name="Queijo")
    now = datetime.now(UTC)
    vd1 = await make_posting(code_year=2026, code_number=1, period_start=date(2026, 11, 10), period_end=date(2026, 11, 16), confirmed_at=now - timedelta(days=2))
    vd2 = await make_posting(code_year=2026, code_number=2, period_start=date(2026, 11, 17), period_end=date(2026, 11, 18), confirmed_at=now - timedelta(days=1))
    lines = {
        "vd1_farinha": await add_line(vd1, farinha, 1200),
        "vd1_queijo": await add_line(vd1, queijo, 300),
        "vd2_farinha": await add_line(vd2, farinha, 500),
    }
    return {"farinha": farinha, "queijo": queijo, "vd1": vd1, "vd2": vd2, **lines}


async def _list(client, headers, **params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _named(data: dict) -> dict[str, dict]:
    return {row["name"]: row for row in data["data"]}


async def _resolve(client, headers, item):
    return await client.post(f"{URL}/resolve", json={"item_id": str(item.id)}, headers=headers)


async def test_pending_per_item(client, as_admin, scenario):
    """Case 01."""
    data = _named(await _list(client, as_admin))

    farinha = data["Farinha"]
    assert set(data) == {"Farinha", "Queijo"}
    assert (farinha["pending"], farinha["reason"], farinha["coverable"]) == ("1.700", "NO_STOCK", "0.000")
    assert [(p["code"], p["pending"]) for p in farinha["postings"]] == [("VD-2026-001", "1.200"), ("VD-2026-002", "0.500")]


async def test_coverable_after_an_entrada(client, as_admin, scenario, with_cost):
    """Case 02."""
    await with_cost(scenario["farinha"], 1500, "0.02")

    farinha = _named(await _list(client, as_admin))["Farinha"]

    assert (farinha["coverable"], farinha["coverable_value"], farinha["average_cost"]) == ("1.500", "30.00", "20.0000")


async def test_resolve_oldest_first_and_partially(client, as_admin, db_session, scenario, with_cost, admin_a):
    """Cases 03, 04 and 05."""
    await with_cost(scenario["farinha"], 1500, "0.02")

    response = await _resolve(client, as_admin, scenario["farinha"])

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["resolved"], data["total_value"], data["still_pending"]) == ("1.500", "30.00", "0.200")
    assert [(p["code"], p["resolved"], p["still_pending"]) for p in data["postings"]] == [("VD-2026-001", "1.200", "0.000"), ("VD-2026-002", "0.300", "0.200")]
    ledger = list(
        await db_session.scalars(
            select(StockMovement).where(StockMovement.item_id == scenario["farinha"].id, StockMovement.movement_type == "sale_consumption").order_by(StockMovement.entry_number)
        )
    )
    assert [(m.quantity, m.reference_id, m.reference_code, m.reason) for m in ledger] == [
        (Decimal(-1200), scenario["vd1"].id, "VD-2026-001", "Resolução de divergência · VD-2026-001"),
        (Decimal(-300), scenario["vd2"].id, "VD-2026-002", "Resolução de divergência · VD-2026-002"),
    ]
    assert ledger[-1].balance_after == 0
    await db_session.refresh(scenario["vd1_farinha"])
    await db_session.refresh(scenario["vd2_farinha"])
    assert (scenario["vd1_farinha"].resolved_quantity, scenario["vd2_farinha"].resolved_quantity) == (Decimal(1200), Decimal(300))
    resolutions = list(await db_session.scalars(select(SaleShortfallResolution)))
    assert sorted((r.quantity, r.resolved_by_name) for r in resolutions) == [(Decimal(300), "Admin A"), (Decimal(1200), "Admin A")]


async def test_after_the_partial_resolution(client, as_admin, scenario, with_cost, add_movement):
    """Cases 06, 07 and 22."""
    await with_cost(scenario["farinha"], 1500, "0.02")
    await _resolve(client, as_admin, scenario["farinha"])

    after = _named(await _list(client, as_admin))
    assert [(p["code"], p["pending"]) for p in after["Farinha"]["postings"]] == [("VD-2026-002", "0.200")]
    assert after["Queijo"]["pending"] == "0.300"

    await add_movement(scenario["farinha"], movement_type="purchase", quantity="500", input_unit="g", total_value=Decimal("10.00"), unit_cost=Decimal("0.02"), average_cost_after=Decimal("0.02"))
    second = (await _resolve(client, as_admin, scenario["farinha"])).json()["data"]

    assert second["still_pending"] == "0.000"
    assert set(_named(await _list(client, as_admin))) == {"Queijo"}


async def test_nothing_covered(client, as_admin, db_session, scenario):
    """Case 08."""
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    response = await _resolve(client, as_admin, scenario["farinha"])

    assert (response.status_code, error(response)["code"]) == (409, "SHORTFALL_NOT_COVERED")
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before


async def test_no_pending_shortfall(client, as_admin, scenario, make_item, company_b):
    """Case 09."""
    plain = await make_item(name="Sal")
    other = await make_item(company_b, name="Farinha B")

    for item in (plain, other):
        response = await _resolve(client, as_admin, item)
        assert (response.status_code, error(response)["code"]) == (404, "SHORTFALL_NOT_FOUND")


async def test_only_expired(client, as_admin, db_session, make_item, make_posting, add_line, make_lot, add_unlotted):
    """Case 10."""
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    expired = await make_lot(molho, code="OP-2026-079", quantity=2000, expires_in=-2, produced_ago=80)
    await add_line(await make_posting(), molho, 500, reason="ONLY_EXPIRED")

    row = _named(await _list(client, as_admin))["Molho"]
    refused = await _resolve(client, as_admin, molho)
    await add_unlotted(molho, 1000)
    resolved = await _resolve(client, as_admin, molho)

    assert (row["reason"], row["coverable"]) == ("ONLY_EXPIRED", "0.000")
    assert (refused.status_code, error(refused)["code"]) == (409, "SHORTFALL_NOT_COVERED")
    assert resolved.json()["data"]["resolved"] == "0.500"
    assert await db_session.scalar(select(StockLot.balance).where(StockLot.id == expired.id).execution_options(populate_existing=True)) == Decimal(2000)


async def test_the_separated_stock_is_never_taken(client, as_admin, db_session, make_item, make_posting, add_line, add_unlotted, make_separation):
    """Case 11."""
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await add_unlotted(molho, 1000)
    separation = await make_separation(molho, quantity=600)
    await add_line(await make_posting(), molho, 900)

    data = (await _resolve(client, as_admin, molho)).json()["data"]

    assert (data["resolved"], data["still_pending"]) == ("0.400", "0.500")
    await db_session.refresh(separation)
    assert (separation.status, separation.remaining) == ("active", Decimal(600))


async def test_mixed_reasons(client, as_admin, scenario, make_posting, add_line, make_item):
    """Case 12."""
    sal = await make_item(name="Sal")
    await add_line(scenario["vd1"], sal, 10, reason="NO_STOCK")
    await add_line(scenario["vd2"], sal, 10, reason="ONLY_EXPIRED")

    assert _named(await _list(client, as_admin))["Sal"]["reason"] == "MIXED"


async def test_reversed_and_cancelled_lines_do_not_count(client, as_admin, scenario, make_posting, add_line, make_item, admin_a):
    """Case 13."""
    sal = await make_item(name="Sal")
    reversed_posting = await make_posting(
        status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado"
    )
    await add_line(reversed_posting, sal, 10)
    cancelled = await make_item(name="Cebola")
    await add_line(scenario["vd1"], cancelled, 10, cancelled_at=datetime.now(UTC))

    names = set(_named(await _list(client, as_admin)))
    response = await _resolve(client, as_admin, sal)

    assert names == {"Farinha", "Queijo"}
    assert response.status_code == 404


async def test_pagination(client, as_admin, make_item, make_posting, add_line):
    """Case 14."""
    posting = await make_posting()
    for n in range(25):
        await add_line(posting, await make_item(name=f"Insumo {n:02d}"), 10)

    pages = [await _list(client, as_admin, page=page, page_size=10) for page in (1, 2, 3)]

    assert [len(page["data"]) for page in pages] == [10, 10, 5]
    assert pages[0]["meta"]["total_items"] == 25
    assert [row["name"] for page in pages for row in page["data"]] == [f"Insumo {n:02d}" for n in range(25)]


async def test_the_cost_of_the_day(client, as_admin, scenario, with_cost, add_movement):
    """Case 15: the average of the resolution's moment, not the confirmation's."""
    await with_cost(scenario["queijo"], 300, "0.03")
    await add_movement(scenario["queijo"], movement_type="purchase", quantity="300", input_unit="g", total_value=Decimal("15.00"), unit_cost=Decimal("0.05"), average_cost_after=Decimal("0.04"))

    data = (await _resolve(client, as_admin, scenario["queijo"])).json()["data"]

    assert data["total_value"] == "12.00"  # 300 g x 0.04


async def test_a_fraction_of_a_unit(client, as_admin, make_item, make_posting, add_line, with_cost):
    """Case 16."""
    ovo = await make_item(name="Ovo", base_unit="un", unit="un", min_stock=Decimal(1), max_stock=Decimal(9))
    await with_cost(ovo, 5, "1.00")
    await add_line(await make_posting(), ovo, "0.5")

    assert (await _resolve(client, as_admin, ovo)).json()["data"]["resolved"] == "0.500"


async def test_the_movement_list(client, as_admin, scenario, with_cost):
    """Case 17."""
    await with_cost(scenario["farinha"], 1500, "0.02")
    await _resolve(client, as_admin, scenario["farinha"])

    rows = (await client.get("/api/v1/inventory/movements", params={"origin": "sales", "page_size": 100}, headers=as_admin)).json()["data"]

    assert sorted(row["reference"]["code"] for row in rows) == ["VD-2026-001", "VD-2026-002"]
    assert not any(row["is_reversible"] for row in rows)


async def test_roles(client, as_stockist, as_cook, scenario):
    """Cases 18 and 30."""
    body = {"item_id": str(scenario["farinha"].id)}
    for method, url, json in (("get", URL, None), ("get", f"{URL}/summary", None), ("post", f"{URL}/resolve", body)):
        for headers in (as_stockist, as_cook):
            response = await client.request(method, url, json=json, headers=headers)
            assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE"), url
        assert (await client.request(method, url, json=json)).status_code == 401


async def test_another_company(client, as_admin_b, scenario):
    """Cases 19 and 29 (tenant)."""
    assert (await _list(client, as_admin_b))["data"] == []
    assert (await _resolve(client, as_admin_b, scenario["farinha"])).status_code == 404
    summary = (await client.get(f"{URL}/summary", headers=as_admin_b)).json()["data"]
    assert (summary["items"], summary["postings"]) == (0, 0)


@pytest.mark.parametrize("body", [{}, {"item_id": "x"}])
async def test_invalid_bodies(client, as_admin, body):
    """Case 20."""
    response = await client.post(f"{URL}/resolve", json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_no_cache(client, as_admin, scenario):
    """Case 21."""
    assert (await client.get(URL, headers=as_admin)).headers["cache-control"] == "no-store"


async def test_the_summary(client, as_admin, scenario, with_cost):
    """Case 26."""
    before = (await client.get(f"{URL}/summary", headers=as_admin)).json()["data"]
    await with_cost(scenario["farinha"], 1500, "0.02")
    after = (await client.get(f"{URL}/summary", headers=as_admin)).json()["data"]

    assert (before["items"], before["postings"], before["posting_codes"]) == (2, 2, ["VD-2026-001", "VD-2026-002"])
    assert before["oldest_posting_code"] == "VD-2026-001"
    assert datetime.fromisoformat(before["oldest_confirmed_at"]) == scenario["vd1"].confirmed_at
    assert (before["resolvable_items"], after["resolvable_items"]) == (0, 1)


async def test_search(client, as_admin, scenario):
    """Case 27."""
    for search in ("farinha", "FARINHA", "farin"):
        assert [row["name"] for row in (await _list(client, as_admin, search=search))["data"]] == ["Farinha"]
    assert (await _list(client, as_admin, search="xyz"))["data"] == []


async def test_reason_filter(client, as_admin, scenario, make_item, add_line):
    """Case 28."""
    sal = await make_item(name="Sal")
    await add_line(scenario["vd1"], sal, 10, reason="NO_STOCK")
    await add_line(scenario["vd2"], sal, 10, reason="ONLY_EXPIRED")

    only_expired = [row["name"] for row in (await _list(client, as_admin, reason="ONLY_EXPIRED"))["data"]]
    no_stock = sorted(row["name"] for row in (await _list(client, as_admin, reason="NO_STOCK"))["data"])
    refused = await client.get(URL, params={"reason": "outro"}, headers=as_admin)

    assert only_expired == ["Sal"]
    assert no_stock == ["Farinha", "Queijo", "Sal"]
    assert (refused.status_code, error(refused)["code"]) == (422, "VALIDATION_ERROR")


async def test_the_summary_ignores_reversed_and_cancelled(client, as_admin, scenario, make_posting, add_line, make_item, admin_a):
    """Case 29."""
    sal = await make_item(name="Sal")
    reversed_posting = await make_posting(
        status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado"
    )
    await add_line(reversed_posting, sal, 10)
    await add_line(scenario["vd1"], await make_item(name="Cebola"), 10, cancelled_at=datetime.now(UTC))

    summary = (await client.get(f"{URL}/summary", headers=as_admin)).json()["data"]

    assert (summary["items"], summary["postings"]) == (2, 2)
