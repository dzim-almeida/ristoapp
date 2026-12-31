"""History, cards and result of the postings (Sales 08 §10, cases 01 to 18)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, update

from src.modules.sales import errors
from src.modules.sales.database.model import SalePosting, SalePostingProduct
from src.modules.sales.services import clock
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
def add_product(db_session):
    """A product row of a posting inserted by make_posting, ignored so it needs no recipe."""
    positions: dict = {}

    async def factory(posting: SalePosting, code: str, name: str) -> None:
        positions[posting.id] = positions.get(posting.id, 0) + 1
        db_session.add(
            SalePostingProduct(
                company_id=posting.company_id, posting_id=posting.id, position=positions[posting.id], product_code=code,
                product_key=code, product_name=name, quantity=Decimal(1), target_kind="ignore",
            )  # fmt: skip
        )
        await db_session.flush()

    return factory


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
    month_start = clock.day_start(clock.operational_today().replace(day=1))
    in_month = [three["base"] + timedelta(minutes=1), three["base"] + timedelta(minutes=2), datetime.fromisoformat(short["confirmed_at"])]
    assert data["month_postings"] == sum(1 for when in in_month if when >= month_start)
    assert Decimal(data["consumption_value"]) == sum(Decimal(p["consumption_value"]) for p in confirmed)
    assert (data["last_period_start"], data["last_revenue_percent"]) == (short["period_start"], None)
    assert ranged["consumption_value"] == "0.00"
    assert ranged["month_postings"] == data["month_postings"]


async def test_the_result(client, as_admin, three, kitchen, with_cost):
    """Case 13, as of Sales 20: the stored figures, whatever happens to the stock."""
    before = (await client.get(f"{URL}/{three['xlsx']['id']}", headers=as_admin)).json()["data"]
    await with_cost(kitchen["queijo"], 1000, "0.09")
    after = (await client.get(f"{URL}/{three['xlsx']['id']}", headers=as_admin)).json()["data"]

    queijo = next(i for i in before["items"] if i["name"] == "Queijo")
    assert (before["reversal"], len(before["products"]), queijo["requested"]) == (None, 1, "0.400")
    assert after["items"] == before["items"]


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


# --- Sales 39: the range of the sales days, the cards and the search ------------------------------


async def _ids(client, headers, **params) -> list[str]:
    return [row["id"] for row in (await _list(client, headers, **params))["data"]]


async def _summary(client, headers, **params) -> dict:
    response = await client.get(f"{URL}/summary", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_the_range_is_of_the_sales_days(client, as_admin, make_posting):
    """Sales 39 case 01: posted today, sales of last month, filter of this month."""
    old = await make_posting(period_start=date(2026, 10, 5), period_end=date(2026, 10, 11))

    assert await _ids(client, as_admin, sales_from="2026-11-01", sales_to="2026-11-30") == []
    assert await _ids(client, as_admin, sales_from="2026-10-01", sales_to="2026-10-31") == [str(old.id)]


async def test_a_week_that_turns_the_month_is_in_both(client, as_admin, make_posting):
    """Sales 39 case 02 (D1: some day in the range)."""
    week = await make_posting(period_start=date(2026, 11, 28), period_end=date(2026, 12, 4))

    november = await _ids(client, as_admin, sales_from="2026-11-01", sales_to="2026-11-30")
    december = await _ids(client, as_admin, sales_from="2026-12-01", sales_to="2026-12-31")

    assert november == december == [str(week.id)]


async def test_each_side_of_the_range(client, as_admin, make_posting):
    """Sales 39 case 03."""
    first = str((await make_posting(period_start=date(2026, 11, 2), period_end=date(2026, 11, 8))).id)
    second = str((await make_posting(period_start=date(2026, 11, 16), period_end=date(2026, 11, 22))).id)

    assert await _ids(client, as_admin, sales_from="2026-11-09") == [second]
    assert await _ids(client, as_admin, sales_to="2026-11-09") == [first]
    assert await _ids(client, as_admin, sales_from="2026-11-08", sales_to="2026-11-08") == [first]
    for url in (URL, f"{URL}/summary"):
        response = await client.get(url, params={"sales_from": "2026-11-10", "sales_to": "2026-11-09"}, headers=as_admin)
        assert response.status_code == 422, url
        assert (error(response)["code"], error(response)["field"]) == ("PERIOD_INVALID", "sales_to"), url


async def test_the_old_range_still_works(client, as_admin, three):
    """Sales 39 case 04: confirmed_from of the screen in the air, together with the new parameters."""
    start = three["base"] + timedelta(minutes=2)

    assert await _ids(client, as_admin, confirmed_from=start.isoformat()) == [three["manual"]["id"]]
    assert await _ids(client, as_admin, confirmed_from=start.isoformat(), sales_to="2020-01-01") == []


async def test_search_by_product_and_person(client, as_admin, admin_a, make_posting, add_product):
    """Sales 39 case 05: name and code of a product, without accent; who posted; "%" is literal."""
    bread = await make_posting(created_by_name="José Silva")
    await add_product(bread, "001577", "PÃO DE ALHO")
    other = await make_posting()
    await add_product(other, "50", "DESCONTO 50%")
    plain = await make_posting()
    await add_product(plain, "9", "PIZZA 500")

    assert await _ids(client, as_admin, search="pao de alho") == [str(bread.id)]
    assert await _ids(client, as_admin, search="Alhó") == [str(bread.id)]
    assert await _ids(client, as_admin, search="001577") == [str(bread.id)]
    assert await _ids(client, as_admin, search="jose") == [str(bread.id)]
    assert await _ids(client, as_admin, search="50%") == [str(other.id)]


async def test_a_product_in_two_postings_is_listed_once(client, as_admin, make_posting, add_product):
    """Sales 39 case 06: with pages."""
    for _ in range(3):
        posting = await make_posting()
        await add_product(posting, "1", "PIZZA CALABRESA")
        await add_product(posting, "2", "PIZZA CALABRESA G")

    pages = [await _list(client, as_admin, search="calabresa", page=page, page_size=2) for page in (1, 2)]

    assert [page["meta"]["total_items"] for page in pages] == [3, 3]
    assert len({row["id"] for page in pages for row in page["data"]}) == 3


async def test_the_order_is_by_the_period(client, as_admin, make_posting):
    """Sales 39 case 07 (D3): a late posting sits where its period is."""
    recent = await make_posting(period_start=date(2026, 11, 16), period_end=date(2026, 11, 22))
    late = await make_posting(period_start=date(2026, 11, 2), period_end=date(2026, 11, 8))
    longer = await make_posting(period_start=date(2026, 11, 9), period_end=date(2026, 11, 22))

    assert await _ids(client, as_admin) == [str(recent.id), str(longer.id), str(late.id)]


async def test_the_cards_of_a_range(client, as_admin, admin_a, make_posting):
    """Sales 39 case 08: a cancelled one, one without value and one to be confirmed."""
    week = {"period_start": date(2026, 11, 2), "period_end": date(2026, 11, 8)}
    await make_posting(**week, total_revenue=Decimal("300.00"), covered_revenue=Decimal("200.00"), consumption_value=Decimal("30.00"))
    await make_posting(
        **week, source="file", file_name="a.csv", file_size=1, file_hash="a" * 64, uploaded_at=datetime.now(UTC),
        total_revenue=Decimal("100.00"), covered_revenue=Decimal("100.00"), missing_value_products=2,
        consumption_value=Decimal("10.00"),
    )  # fmt: skip
    await make_posting(**week)  # no value
    await make_posting(
        **week, status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A",
        reversal_reason="Arquivo errado", total_revenue=Decimal("999.00"), covered_revenue=Decimal("999.00"),
        consumption_value=Decimal("99.00"),
    )  # fmt: skip
    await make_posting(period_start=date(2026, 10, 5), period_end=date(2026, 10, 11), consumption_value=Decimal("7.00"))

    november = await _summary(client, as_admin, sales_from="2026-11-01", sales_to="2026-11-30")
    everything = await _summary(client, as_admin)

    assert (november["postings"], november["total_revenue"], november["covered_percent"]) == (3, "400.00", "75.0")
    assert (november["postings_without_value"], november["postings_value_pending"]) == (1, 1)
    assert november["consumption_value"] == "40.00"
    assert (everything["postings"], everything["postings_without_value"], everything["consumption_value"]) == (4, 2, "47.00")


async def test_the_cards_without_any_value(client, as_admin, make_posting):
    """Sales 39 case 09."""
    empty = await _summary(client, as_admin)
    await make_posting()
    data = await _summary(client, as_admin)

    assert (empty["postings"], empty["total_revenue"], empty["covered_percent"]) == (0, None, None)
    assert (data["postings"], data["total_revenue"], data["covered_percent"]) == (1, None, None)
    assert data["postings_without_value"] == 1


async def test_another_company_is_never_searched_or_summed(
    client, as_admin, as_admin_b, company_b, admin_b, make_posting, add_product
):
    """Sales 39 case 10."""
    mine = await make_posting(total_revenue=Decimal("10.00"), covered_revenue=Decimal("10.00"))
    await add_product(mine, "1", "PIZZA")
    theirs = await make_posting(company_b, created_by=admin_b[0].id, total_revenue=Decimal("500.00"), covered_revenue=Decimal("500.00"))
    await add_product(theirs, "1", "PRATO DA CASA B")

    assert await _ids(client, as_admin, search="casa b") == []
    assert await _ids(client, as_admin_b, search="casa b") == [str(theirs.id)]
    assert (await _summary(client, as_admin))["total_revenue"] == "10.00"


async def test_the_new_parameters_are_admin_only(client, as_stockist, as_cook):
    """Sales 39 case 11."""
    for url in (URL, f"{URL}/summary"):
        for headers in (as_stockist, as_cook):
            response = await client.get(url, params={"sales_from": "2026-11-01"}, headers=headers)
            assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE"), url


async def test_the_messages_say_cancelled_and_link():
    """Sales 39 case 12: new text, same code."""
    cases = {
        errors.posting_already_reversed(): ("POSTING_ALREADY_REVERSED", "Este lançamento já foi cancelado."),
        errors.product_not_linked(["1"]): ("PRODUCT_NOT_LINKED", "Há produtos a ligar."),
        errors.link_not_found(): ("LINK_NOT_FOUND", "Ligação não encontrada."),
    }
    for raised, expected in cases.items():
        assert (raised.code, raised.message) == expected
