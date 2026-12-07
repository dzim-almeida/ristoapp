"""GET /api/v1/production/orders (Production 03 §10, cases 01 to 10)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from src.modules.production import public as production
from tests.modules.production.conftest import ORDERS_URL
from tests.modules.production.test_yield_summary import END, START, order_with  # noqa: F401

pytestmark = pytest.mark.anyio


async def _list(client, headers, **params) -> dict:
    response = await client.get(ORDERS_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _keys(body: dict, five_orders: dict) -> list[str]:
    by_id = {order["id"]: key for key, order in five_orders.items()}
    return [by_id[row["id"]] for row in body["data"]]


async def test_pending_first_then_the_newest(client, as_cook, five_orders):
    """Case 01."""
    body = await _list(client, as_cook)

    assert _keys(body, five_orders) == ["C", "E", "D", "B", "A"]
    assert body["meta"]["total_items"] == 5


async def test_the_fields_of_a_low_yield_order(client, as_cook, kitchen, five_orders):
    """Case 02: B, completed with 7 of 10 L."""
    row = next(row for row in (await _list(client, as_cook))["data"] if row["id"] == five_orders["B"]["id"])

    assert (row["code"], row["unit"], row["planned_quantity"], row["actual_quantity"]) == (
        five_orders["B"]["code"],
        "l",
        "10.000",
        "7.000",
    )
    assert (row["status"], row["cancel_kind"], row["yield_variance_percent"], row["low_yield"]) == (
        "completed",
        None,
        "-30.00",
        True,
    )
    assert row["author_name"] == "Estoquista A"
    assert row["recipe"] == {
        "id": str(kitchen["molho"].id),
        "code": "REC-001",
        "name": "Molho de Tomate Rústico",
        "category_name": "Bases, Molhos & Caldos",
    }
    assert row["created_at"]


async def test_the_other_orders(client, as_cook, five_orders):
    """Case 03."""
    rows = {row["id"]: row for row in (await _list(client, as_cook))["data"]}
    a, c, d, e = (rows[five_orders[key]["id"]] for key in "ACDE")

    assert (a["low_yield"], a["actual_quantity"]) == (False, "15.000")
    assert (c["actual_quantity"], c["status"]) == (None, "pending")
    assert (d["actual_quantity"], d["cancel_kind"]) == (None, "unused")
    assert (e["cancel_kind"], e["status"]) == ("loss", "cancelled")


async def test_exactly_minus_20_percent_is_not_low(client, as_admin, kitchen, open_order):
    """Case 04."""
    order = await open_order(kitchen["massa"], "1")
    await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "0.8"}, headers=as_admin)

    [row] = (await _list(client, as_admin))["data"]

    assert (row["yield_variance_percent"], row["low_yield"]) == ("-20.00", False)


@pytest.mark.parametrize(
    ("status", "expected"), [("completed", ["B", "A"]), ("pending", ["C"]), ("cancelled", ["E", "D"])]
)
async def test_filter_by_status(client, as_cook, five_orders, status, expected):
    """Case 05."""
    assert _keys(await _list(client, as_cook, status=status), five_orders) == expected


@pytest.mark.parametrize(
    ("search", "expected"), [("molho", ["D", "B", "A"]), ("MÔLHO", ["D", "B", "A"]), ("massa", ["C", "E"])]
)
async def test_search_by_recipe_name(client, as_cook, five_orders, search, expected):
    """Case 06."""
    assert _keys(await _list(client, as_cook, search=search), five_orders) == expected


async def test_search_by_order_code(client, as_cook, five_orders):
    """Case 07."""
    year = datetime.now(UTC).year

    full = await _list(client, as_cook, search=five_orders["B"]["code"])
    prefix = await _list(client, as_cook, search=f"{year}-00")
    number = await _list(client, as_cook, search="002")

    assert _keys(full, five_orders) == ["B"]
    assert len(prefix["data"]) == 5
    assert _keys(number, five_orders) == ["B"]


@pytest.mark.parametrize("search", ["%", "_"])
async def test_like_wildcards_are_literal(client, as_cook, five_orders, search):
    """Case 08."""
    assert (await _list(client, as_cook, search=search))["data"] == []


async def test_pages_and_an_invalid_status(client, as_cook, five_orders):
    """Case 09."""
    first = await _list(client, as_cook, page_size=2)
    second = await _list(client, as_cook, page_size=2, page=2)
    invalid = await client.get(ORDERS_URL, params={"status": "done"}, headers=as_cook)

    assert _keys(first, five_orders) + _keys(second, five_orders) == ["C", "E", "D", "B"]
    assert first["meta"]["total_pages"] == 3
    assert invalid.status_code == 422


async def test_another_company_sees_nothing(client, as_admin_b, five_orders):
    """Case 10."""
    body = await _list(client, as_admin_b)

    assert (body["data"], body["meta"]["total_items"]) == ([], 0)


async def test_filter_by_opening_period(client, as_cook, five_orders):
    """Period of the overview: created_from inclusive, created_to exclusive (B to D → B, C)."""
    created = {row["id"]: row["created_at"] for row in (await _list(client, as_cook))["data"]}
    start, end = created[five_orders["B"]["id"]], created[five_orders["D"]["id"]]

    body = await _list(client, as_cook, created_from=start, created_to=end)
    only_start = await _list(client, as_cook, created_from=end)

    assert _keys(body, five_orders) == ["C", "B"]
    assert _keys(only_start, five_orders) == ["E", "D"]


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"created_from": "2026-10-02T00:00:00Z", "created_to": "2026-10-01T00:00:00Z"}, "created_to"),
        ({"created_from": "2026-10-01T00:00:00Z", "created_to": "2026-10-01T00:00:00Z"}, "created_to"),
        ({"created_from": "2026-10-01T00:00:00"}, "created_from"),
    ],
)
async def test_an_invalid_period(client, as_cook, params, field):
    """The end after the start, both with a time zone."""
    response = await client.get(ORDERS_URL, params=params, headers=as_cook)

    assert response.status_code == 422
    assert [detail["field"] for detail in response.json()["error"]["details"]] == [field]


async def test_filter_by_the_current_category_of_the_recipe(
    db_session, client, as_cook, kitchen, five_orders, make_recipe_category
):
    """The orders keep the category name of the opening; the filter follows the recipe now."""
    massas = await make_recipe_category(name="Massas")
    kitchen["massa"].category_id = massas.id
    await db_session.flush()

    bases = await _list(client, as_cook, category_id=str(kitchen["molho"].category_id))
    massa = await _list(client, as_cook, category_id=str(massas.id), status="cancelled")

    assert _keys(bases, five_orders) == ["D", "B", "A"]
    assert _keys(massa, five_orders) == ["E"]


async def test_a_category_of_another_company_or_unknown_lists_nothing(
    client, as_cook, five_orders, company_b, make_recipe_category
):
    other = await make_recipe_category(company_b, name="Bases, Molhos & Caldos")

    for category_id in (other.id, uuid.uuid4()):
        body = await _list(client, as_cook, category_id=str(category_id))
        assert (body["data"], body["meta"]["total_items"]) == ([], 0)


# --- closing period and yield filters (Production 22) ------------------------------------------

PERIOD = {"closed_from": START.isoformat(), "closed_to": END.isoformat()}


@pytest.fixture
async def yields(order_with) -> dict:
    """Completed −30, −20, −10 and +5 in the period, one −30 before it, one pending and one cancelled."""
    orders = {variance: await order_with(variance) for variance in ("-30", "-20", "-10", "5")}
    orders["before"] = await order_with("-30", closed_at=START - timedelta(days=1))
    orders["pending"] = await order_with(status="pending")
    orders["cancelled"] = await order_with(status="cancelled")
    return orders


def _ids(body) -> set[str]:
    return {row["id"] for row in body["data"]}


async def test_the_closing_period(client, as_admin, yields):
    """Production 22 · case 13."""
    body = await _list(client, as_admin, **PERIOD)

    assert _ids(body) == {yields[key]["id"] for key in ("-30", "-20", "-10", "5", "cancelled")}
    assert yields["pending"]["id"] not in _ids(await _list(client, as_admin, closed_from=START.isoformat()))


async def test_an_inverted_closing_period(client, as_admin):
    """Production 22 · case 14."""
    response = await client.get(ORDERS_URL, params={"closed_from": END.isoformat(), "closed_to": START.isoformat()}, headers=as_admin)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "VALIDATION_ERROR")


async def test_the_yield_filters(client, as_admin, yields):
    """Production 22 · cases 15 to 17."""
    below = _ids(await _list(client, as_admin, **PERIOD, **{"yield": "below_planned"}))
    low = _ids(await _list(client, as_admin, **PERIOD, **{"yield": "low"}))

    assert below == {yields[key]["id"] for key in ("-30", "-20", "-10")}
    assert low == {yields["-30"]["id"]} and low <= below
    assert yields["cancelled"]["id"] not in below | _ids(await _list(client, as_admin, **{"yield": "below_planned"}))


async def test_the_list_matches_the_summary(client, as_admin, db_session, ctx, yields):
    """Production 22 · case 18."""
    body = await _list(client, as_admin, **PERIOD, status="completed", **{"yield": "below_planned"})

    assert body["meta"]["total_items"] == (await production.get_yield_summary(db_session, ctx, start=START, end=END)).below_planned


async def test_an_unknown_yield(client, as_admin):
    """Production 22 · case 19."""
    response = await client.get(ORDERS_URL, params={"yield": "great"}, headers=as_admin)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "VALIDATION_ERROR")
