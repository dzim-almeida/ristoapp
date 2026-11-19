"""History, cards and result of the postings (Sales 08 §10, cases 01 to 18)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, update

from src.modules.sales.database.model import SalePosting, SalePostingLine
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"


def error(response) -> dict:
    return response.json()["error"]


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def named_file(body: dict, name: str) -> dict:
    return body | {"file": body["file"] | {"name": name}}


async def _list(client, headers, **params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


async def _set_confirmed_at(db_session, posting_id: str, when: datetime) -> None:
    await db_session.execute(update(SalePosting).where(SalePosting.id == uuid.UUID(posting_id)).values(confirmed_at=when))


@pytest.fixture
async def three(client, as_admin, kitchen, link_recipe, db_session):
    """A CSV, an xlsx and a manual posting, confirmed in that order (1 minute apart)."""
    await link_recipe("1577", kitchen["pizza"])
    csv = await confirm(client, as_admin, named_file(file_body(sold("001577", "PIZZA", "1", "40.00"), sha="1" * 64), "vendas-semana.csv"))
    xlsx = await confirm(client, as_admin, named_file(file_body(sold("001577", "PIZZA", "2", "80.00"), sha="2" * 64), "curva.xlsx"))
    manual = await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1")))
    base = datetime.now(UTC) - timedelta(hours=1)
    for minutes, posting in enumerate((csv, xlsx, manual)):
        await _set_confirmed_at(db_session, posting["id"], base + timedelta(minutes=minutes))
    return {"csv": csv, "xlsx": xlsx, "manual": manual, "base": base}


async def test_the_history(client, as_admin, three):
    """Case 01."""
    rows = (await _list(client, as_admin))["data"]

    assert [row["id"] for row in rows] == [three["manual"]["id"], three["xlsx"]["id"], three["csv"]["id"]]
    assert [row["file_format"] for row in rows] == [None, "xlsx", "csv"]
    assert [(row["products_count"], row["items_count"]) for row in rows] == [(1, 3), (1, 3), (1, 3)]
    assert rows[0]["created_by_name"] == "Admin A"


async def test_coverage_percent(client, as_admin, kitchen, link_recipe, make_link):
    """Case 02."""
    await link_recipe("1", kitchen["pizza"])
    await make_link(key="2", code="2", name="RODIZIO")
    rows = [sold("1", "PIZZA", "22", "92.00"), sold("2", "RODIZIO", "3", "8.00")]
    file = await confirm(client, as_admin, file_body(*rows, sha="3" * 64))
    manual = await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1")))

    listed = {row["id"]: row for row in (await _list(client, as_admin))["data"]}

    assert (listed[file["id"]]["revenue_percent"], listed[file["id"]]["units_percent"]) == ("92.0", "88.0")
    assert (listed[manual["id"]]["revenue_percent"], listed[manual["id"]]["units_percent"]) == (None, "100.0")


async def test_items_with_shortfall(client, as_admin, db_session, kitchen, make_recipe, make_item):
    """Case 03."""
    items = [await make_item(name=name) for name in ("Sal", "Açúcar", "Pimenta")]
    dish = await make_recipe("Prato", lines=[(item, 10) for item in items])
    posting = await confirm(client, as_admin, manual_body(recipe_line(dish, "1")))

    before = (await _list(client, as_admin))["data"][0]["items_with_shortfall"]
    await db_session.execute(update(SalePostingLine).values(resolved_quantity=SalePostingLine.shortfall))
    after = (await _list(client, as_admin))["data"][0]["items_with_shortfall"]

    assert (before, after) == (3, 0)
    assert posting["shortfalls_pending"] == 3


async def test_status_and_source_filters(client, as_admin, three, db_session, admin_a):
    """Cases 04 and 05."""
    await db_session.execute(
        update(SalePosting).where(SalePosting.id == uuid.UUID(three["csv"]["id"])).values(
            status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado"
        )
    )

    reversed_ = [row["id"] for row in (await _list(client, as_admin, status="reversed"))["data"]]
    confirmed = [row["id"] for row in (await _list(client, as_admin, status="confirmed"))["data"]]
    manual = [row["id"] for row in (await _list(client, as_admin, source="manual"))["data"]]

    assert reversed_ == [three["csv"]["id"]]
    assert confirmed == [three["manual"]["id"], three["xlsx"]["id"]]
    assert manual == [three["manual"]["id"]]


async def test_search_by_code_and_file_name(client, as_admin, three):
    """Cases 06 and 07."""
    code = three["xlsx"]["code"]
    for search in (code, code[3:], code.lower()):
        assert [row["id"] for row in (await _list(client, as_admin, search=search))["data"]] == [three["xlsx"]["id"]], search
    for search in ("semana", "SEMANA", "Semaná"):
        assert [row["id"] for row in (await _list(client, as_admin, search=search))["data"]] == [three["csv"]["id"]], search


async def test_confirmed_range(client, as_admin, three):
    """Case 08: from inclusive, to exclusive."""
    start = three["base"] + timedelta(minutes=1)
    rows = (await _list(client, as_admin, confirmed_from=start.isoformat(), confirmed_to=(start + timedelta(minutes=1)).isoformat()))["data"]

    assert [row["id"] for row in rows] == [three["xlsx"]["id"]]


async def test_pages(client, as_admin, kitchen):
    """Case 09."""
    for _ in range(5):
        await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1")))

    pages = [await _list(client, as_admin, page=page, page_size=2) for page in (1, 2, 3)]

    assert pages[0]["meta"]["total_items"] == 5
    assert [len(page["data"]) for page in pages] == [2, 2, 1]
    assert len({row["id"] for page in pages for row in page["data"]}) == 5


async def test_the_summary(client, as_admin, three, db_session, make_recipe, make_item, admin_a):
    """Cases 10, 11 and 12."""
    sal = await make_item(name="Sal")
    short = await confirm(client, as_admin, manual_body(recipe_line(await make_recipe("Prato", lines=[(sal, 10)]), "1")))
    await db_session.execute(
        update(SalePosting).where(SalePosting.id == uuid.UUID(three["csv"]["id"])).values(
            status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado"
        )
    )

    data = (await client.get(f"{URL}/summary", headers=as_admin)).json()["data"]
    ranged = (await client.get(f"{URL}/summary", params={"confirmed_to": three["base"].isoformat()}, headers=as_admin)).json()["data"]

    confirmed = [three["xlsx"], three["manual"], short]
    month_start = datetime.now(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    in_month = [three["base"] + timedelta(minutes=1), three["base"] + timedelta(minutes=2), datetime.fromisoformat(short["confirmed_at"])]
    assert data["month_postings"] == sum(1 for when in in_month if when >= month_start)
    assert Decimal(data["consumption_value"]) == sum(Decimal(p["consumption_value"]) for p in confirmed)
    assert (data["last_period_start"], data["last_revenue_percent"]) == (short["period_start"], None)
    assert (data["open_shortfall_items"], data["open_shortfall_postings"]) == (1, 1)
    assert ranged["consumption_value"] == "0.00"
    assert (ranged["open_shortfall_items"], ranged["month_postings"]) == (1, data["month_postings"])


async def test_the_result(client, as_admin, three, kitchen, with_cost):
    """Case 13: the balances are read now."""
    before = (await client.get(f"{URL}/{three['xlsx']['id']}", headers=as_admin)).json()["data"]
    await with_cost(kitchen["queijo"], 1000, "0.03")
    after = (await client.get(f"{URL}/{three['xlsx']['id']}", headers=as_admin)).json()["data"]

    queijo_before = next(i for i in before["items"] if i["name"] == "Queijo")
    queijo_after = next(i for i in after["items"] if i["name"] == "Queijo")
    assert (before["reversal"], before["resolutions"], len(before["products"])) == (None, [], 1)
    assert (queijo_before["requested"], queijo_before["resolved"]) == ("0.400", "0.000")
    assert Decimal(queijo_after["balance_now"]) - Decimal(queijo_before["balance_now"]) == Decimal("1.000")


async def test_a_reversed_result(client, as_admin, three, db_session, admin_a):
    """Case 14."""
    await db_session.execute(
        update(SalePosting).where(SalePosting.id == uuid.UUID(three["csv"]["id"])).values(
            status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado"
        )
    )

    data = (await client.get(f"{URL}/{three['csv']['id']}", headers=as_admin)).json()["data"]

    assert data["status"] == "reversed"
    assert (data["reversal"]["reversed_by_name"], data["reversal"]["reason"]) == ("Admin A", "Arquivo errado")


async def test_not_found(client, as_admin, as_admin_b, three):
    """Case 15."""
    for headers, posting_id in ((as_admin_b, three["csv"]["id"]), (as_admin, str(uuid.uuid4()))):
        response = await client.get(f"{URL}/{posting_id}", headers=headers)
        assert (response.status_code, error(response)["code"]) == (404, "POSTING_NOT_FOUND")


async def test_roles(client, as_stockist, as_cook, three):
    """Case 16."""
    for url in (URL, f"{URL}/summary", f"{URL}/{three['csv']['id']}"):
        for headers in (as_stockist, as_cook):
            response = await client.get(url, headers=headers)
            assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE"), url
        assert (await client.get(url)).status_code == 401


async def test_no_n_plus_one(client, as_admin, kitchen, db_session):
    """Case 17."""
    for _ in range(25):
        await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1")))
    statements = []

    def count(*args):
        statements.append(1)

    engine = db_session.bind.sync_engine
    event.listen(engine, "before_cursor_execute", count)
    try:
        await _list(client, as_admin, page_size=5)
        few = len(statements)
        statements.clear()
        await _list(client, as_admin, page_size=25)
        many = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", count)

    assert few > 0 and few == many


async def test_no_cache(client, as_admin, three):
    """Case 18."""
    for url in (URL, f"{URL}/summary", f"{URL}/{three['csv']['id']}"):
        assert (await client.get(url, headers=as_admin)).headers["cache-control"] == "no-store"


async def test_like_wildcards_are_literal(client, as_admin, three):
    """Code review: "%" and "_" in the search are plain characters."""
    for search in ("%", "_"):
        assert (await _list(client, as_admin, search=search))["data"] == [], search
