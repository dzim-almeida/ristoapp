"""Postings with days in common declared to be different sales (Sales 27 §10; decisions 216 and 217)."""

import uuid
from datetime import date
from itertools import combinations

import pytest
from sqlalchemy import select

from src.modules.sales.database.model import SaleOverlapConfirmation
from tests.modules.sales.conftest import SALES_URL, manual_body, recipe_line

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
MONDAY = date(2026, 11, 9)


def error(response) -> dict:
    return response.json()["error"]


def day(number: int) -> date:
    return date(2026, 11, number)


@pytest.fixture
def body(kitchen):
    """A manual entry of one pizza over [start, end]."""

    def build(start: date = MONDAY, end: date | None = None, **extra) -> dict:
        return manual_body(recipe_line(kitchen["pizza"], "1"), start=start, end=end or start) | extra

    return build


@pytest.fixture
def sell(client, as_admin, body):
    async def confirm(start: date = MONDAY, end: date | None = None, *, with_: list[dict] | None = None, headers=None) -> dict:
        extra = {} if with_ is None else {"overlap_confirmations": [posting["id"] for posting in with_]}
        response = await client.post(URL, json=body(start, end, **extra), headers=headers or as_admin)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return confirm


async def detail(client, headers, posting: dict) -> dict:
    response = await client.get(f"{URL}/{posting['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def pending(client, headers, posting: dict) -> tuple[list[str], int]:
    data = await detail(client, headers, posting)
    return [other["posting_id"] for other in data["pending_overlaps"]], data["pending_overlaps_total"]


def declare(client, headers, posting: dict, *others: dict):
    return client.post(
        f"{URL}/{posting['id']}/overlap-confirmation",
        json={"posting_ids": [other["id"] for other in others]},
        headers=headers,
    )


async def cancel(client, headers, posting: dict):
    response = await client.post(f"{URL}/{posting['id']}/reversal", json={"reason": "Lançado por engano"}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def rows(db_session) -> list[SaleOverlapConfirmation]:
    return list(await db_session.scalars(select(SaleOverlapConfirmation)))


async def test_an_unconfirmed_overlap_is_pending_on_both(client, as_admin, db_session, sell):
    """Case 01."""
    a = await sell(day(9), day(15))
    b = await sell(day(15), day(20))

    assert await pending(client, as_admin, a) == ([b["id"]], 1)
    assert await pending(client, as_admin, b) == ([a["id"]], 1)
    [listed] = (await detail(client, as_admin, a))["pending_overlaps"]
    assert (listed["code"], listed["period_start"], listed["period_end"]) == (b["code"], "2026-11-15", "2026-11-20")
    assert await rows(db_session) == []


async def test_declaring_at_the_confirmation(client, as_admin, admin_a, db_session, sell):
    """Case 02."""
    a = await sell(day(9), day(15))
    b = await sell(day(15), day(20), with_=[a])

    assert await pending(client, as_admin, a) == ([], 0)
    assert await pending(client, as_admin, b) == ([], 0)
    [row] = await rows(db_session)
    assert {row.posting_a_id, row.posting_b_id} == {uuid.UUID(a["id"]), uuid.UUID(b["id"])}
    assert (row.created_by, row.created_by_name) == (admin_a[0].id, admin_a[0].name)
    assert row.created_at is not None


@pytest.mark.parametrize("side", ["first", "second"])
async def test_declaring_later_from_either_side(client, as_admin, db_session, sell, side):
    """Case 03."""
    a = await sell()
    b = await sell()
    one, other = (a, b) if side == "first" else (b, a)

    response = await declare(client, as_admin, one, other)

    assert response.status_code == 200, response.text
    assert (response.json()["data"]["id"], response.json()["data"]["pending_overlaps"]) == (one["id"], [])
    assert await pending(client, as_admin, other) == ([], 0)
    assert len(await rows(db_session)) == 1


async def test_the_pair_is_ordered_like_the_database_orders_it(client, as_admin, db_session, sell):
    """Case 04: min and max of Python match the order of the CHECK, for 20 pairs of random ids."""
    postings = [await sell() for _ in range(7)]
    pairs = list(combinations(postings, 2))[:20]

    for first, second in pairs:
        response = await declare(client, as_admin, second, first)  # the newer one declares the older
        assert response.status_code == 200, response.text

    assert len(await rows(db_session)) == 20


async def test_declaring_twice_keeps_one_row(client, as_admin, db_session, sell):
    """Case 05."""
    a = await sell()
    b = await sell()

    first = await declare(client, as_admin, a, b)
    again = await declare(client, as_admin, b, a)

    assert (first.status_code, again.status_code) == (200, 200)
    assert len(await rows(db_session)) == 1


@pytest.mark.parametrize("target", ["apart", "itself"])
async def test_a_posting_without_a_common_day_is_refused(client, as_admin, db_session, sell, target):
    """Case 06, the route."""
    a = await sell()
    apart = await sell(day(20))

    response = await declare(client, as_admin, a, apart if target == "apart" else a)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "OVERLAP_INVALID", "posting_ids")
    assert await rows(db_session) == []


async def test_an_invalid_declaration_stops_the_confirmation(client, as_admin, db_session, sell, body):
    """Case 06, at the confirmation: nothing is written and the next code is not skipped."""
    apart = await sell(day(20))

    response = await client.post(URL, json=body(overlap_confirmations=[apart["id"]]), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "OVERLAP_INVALID")
    assert len((await client.get(URL, headers=as_admin)).json()["data"]) == 1
    assert (await sell())["code"].endswith("-002")


@pytest.mark.parametrize("route", ["later", "confirmation"])
async def test_an_unknown_id_records_nothing(client, as_admin, db_session, sell, body, route):
    """Case 07: not even the valid pair."""
    a = await sell()
    b = await sell()
    ids = [a["id"], str(uuid.uuid4())]

    if route == "later":
        response = await client.post(f"{URL}/{b['id']}/overlap-confirmation", json={"posting_ids": ids}, headers=as_admin)
    else:
        response = await client.post(URL, json=body(overlap_confirmations=ids), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "POSTING_NOT_FOUND"), response.text
    assert await rows(db_session) == []
    assert len((await client.get(URL, headers=as_admin)).json()["data"]) == 2


async def test_a_posting_cancelled_after_the_review_is_ignored(client, as_admin, db_session, sell):
    """Case 08 (D3)."""
    a = await sell()
    await cancel(client, as_admin, a)

    b = await sell(with_=[a])

    assert await rows(db_session) == []
    assert await pending(client, as_admin, b) == ([], 0)


async def test_a_pair_the_admin_did_not_see_stays_pending(client, as_admin, sell):
    """Case 09: only the ids sent are recorded."""
    a = await sell()
    c = await sell()  # appears after the review of b
    b = await sell(with_=[a])

    assert await pending(client, as_admin, b) == ([c["id"]], 1)
    assert await pending(client, as_admin, c) == ([b["id"], a["id"]], 2)  # newest first


async def test_more_than_ten_overlaps(client, as_admin, sell, body):
    """Case 10 (D4): ten are listed, the total counts them all."""
    others = [await sell() for _ in range(12)]

    preview = (await client.post(f"{URL}/preview", json=body(), headers=as_admin)).json()["data"]
    assert (len(preview["overlaps"]), preview["overlaps_total"]) == (10, 12)

    new = await sell()
    listed, total = await pending(client, as_admin, new)
    assert (len(listed), total) == (10, 12)

    response = await client.post(
        f"{URL}/{new['id']}/overlap-confirmation", json={"posting_ids": listed}, headers=as_admin
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["pending_overlaps_total"] == 2
    assert {other["id"] for other in others} >= set(listed)


async def test_the_preview_ignores_the_declaration(client, as_admin, db_session, sell, body):
    a = await sell()

    response = await client.post(f"{URL}/preview", json=body(overlap_confirmations=[a["id"]]), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["overlaps_total"] == 1
    assert await rows(db_session) == []


async def test_the_limits_of_the_list(client, as_admin, sell, body):
    """Case 11."""
    a = await sell()
    ids = [str(uuid.uuid4()) for _ in range(11)]
    route = f"{URL}/{a['id']}/overlap-confirmation"

    responses = [
        await client.post(URL, json=body(overlap_confirmations=ids), headers=as_admin),
        await client.post(route, json={"posting_ids": ids}, headers=as_admin),
        await client.post(route, json={"posting_ids": []}, headers=as_admin),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(422, "VALIDATION_ERROR")] * 3


@pytest.mark.parametrize("declared", [False, True], ids=["pending", "declared"])
async def test_cancelling_ends_the_pair(client, as_admin, sell, declared):
    """Case 12."""
    a = await sell()
    b = await sell(with_=[a] if declared else None)

    cancelled = await cancel(client, as_admin, b)

    assert (cancelled["pending_overlaps"], cancelled["pending_overlaps_total"]) == ([], 0)
    assert await pending(client, as_admin, a) == ([], 0)


async def test_a_cancelled_posting_declares_nothing(client, as_admin, sell):
    """Case 13."""
    a = await sell()
    b = await sell()
    await cancel(client, as_admin, a)

    response = await declare(client, as_admin, a, b)

    assert (response.status_code, error(response)["code"]) == (409, "POSTING_ALREADY_REVERSED")


async def test_posting_again_after_cancelling_asks_again(client, as_admin, sell):
    """Case 14 (D6)."""
    a = await sell()
    b = await sell(with_=[a])
    await cancel(client, as_admin, b)

    again = await sell()

    assert await pending(client, as_admin, again) == ([a["id"]], 1)


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin_declares(client, headers_of, db_session, sell, role):
    """Case 15."""
    a = await sell()
    b = await sell()

    response = await declare(client, headers_of[role], a, b)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert await rows(db_session) == []


async def test_another_company_never_enters(
    client, as_admin, as_admin_b, company_b, db_session, sell, make_item, make_category, make_recipe
):
    """Case 16."""
    a = await sell()
    category = await make_category(company_b, name="Secos B")
    flour = await make_item(company=company_b, category=category, name="Farinha B")
    pizza = await make_recipe("Pizza B", company=company_b, lines=[(flour, 300)])
    foreign = (
        await client.post(URL, json=manual_body(recipe_line(pizza, "1"), start=MONDAY, end=MONDAY), headers=as_admin_b)
    ).json()["data"]

    from_b = await declare(client, as_admin_b, a, foreign)
    with_b = await declare(client, as_admin, a, foreign)

    for response in (from_b, with_b):
        assert (response.status_code, error(response)["code"]) == (404, "POSTING_NOT_FOUND"), response.text
    assert await rows(db_session) == []
    assert await pending(client, as_admin, a) == ([], 0)
