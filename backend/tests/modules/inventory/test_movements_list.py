"""GET /api/v1/inventory/movements (Transactions 03 §4.1)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, func

from tests.modules.inventory.conftest import ITEMS_URL, TO_UNITS, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def ledger(client, as_admin, make_item, make_category, add_balance, add_movement) -> dict:
    """Filé mignon (Carnes) and Arroz (Secos, the default category) with a balance each, then a
    purchase by the route and, from before Inventory 29, a Saída of the filet and a Perda of the rice."""
    carnes = await make_category(name="Carnes")
    filet = await make_item(name="Filé mignon", sku="PROD-0012", category=carnes)
    rice = await make_item(name="Arroz", sku="SEC-0001")
    await add_balance(filet, 45500, Decimal("0.0899"))
    await add_balance(rice, 10000, Decimal("0.005"))

    async def post(headers, **body):
        response = await client.post(URL, json=body, headers=headers)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    purchase = await post(
        as_admin, movement_type="purchase", item_id=str(filet.id), quantity="15", unit="kg", cost={"unit_price": "100.00"}
    )
    async def old(item, movement_type, grams, **fields):
        line = await add_movement(
            item, movement_type=movement_type, quantity=str(-grams), input_unit="g", created_at=func.clock_timestamp(),
            effective_at=datetime.now(UTC),  # the route dates the purchase by this clock
            **({"reason": "Antes"} | fields),
        )  # fmt: skip
        return {"id": str(line.id), "code": "MV-" + line.id.hex[:8].upper()}

    outgoing = await old(filet, "production_use", 10000, actor_name="Estoquista A")
    waste = await old(rice, "waste", 2000)
    return {"filet": filet, "rice": rice, "carnes": carnes, "purchase": purchase, "outgoing": outgoing, "waste": waste}


async def _list(client, headers, **params):
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _ids(body) -> list[str]:
    return [line["id"] for line in body["data"]]


async def test_lists_every_line_newest_first(client, as_admin, ledger):
    """Transactions 03 · case 01: 2 initial balances + 3 movements."""
    body = await _list(client, as_admin)

    assert [line["movement_type"] for line in body["data"]] == [
        "waste",
        "production_use",
        "purchase",
        "initial_balance",
        "initial_balance",
    ]
    assert _ids(body)[:3] == [ledger["waste"]["id"], ledger["outgoing"]["id"], ledger["purchase"]["id"]]
    assert body["meta"] == {"page": 1, "page_size": 20, "total_items": 5, "total_pages": 1}


async def test_pages(client, as_admin, ledger):
    """Transactions 03 · case 02."""
    body = await _list(client, as_admin, page_size=2, page=2)

    assert _ids(body)[0] == ledger["purchase"]["id"]
    assert [line["movement_type"] for line in body["data"]] == ["purchase", "initial_balance"]
    assert body["meta"]["total_pages"] == 3


async def test_filters_by_type(client, as_admin, ledger):
    """Transactions 03 · case 03."""
    body = await _list(client, as_admin, movement_type="waste")

    assert _ids(body) == [ledger["waste"]["id"]]


async def test_reversal_filter_includes_the_base_unit_change(client, as_admin, ledger, created_item, add_movement):
    """Transactions 03 · case 04."""
    await client.post(f"{ITEMS_URL}/{created_item['id']}/base-unit-change", json=TO_UNITS, headers=as_admin)
    purchase = uuid.UUID(ledger["purchase"]["id"])
    await add_movement(
        ledger["filet"], movement_type="reversal", reversal_of_id=purchase, quantity="-15000", input_unit="g"
    )

    body = await _list(client, as_admin, movement_type="reversal")

    assert len(body["data"]) == 2
    assert {line["movement_type"] for line in body["data"]} == {"reversal"}


async def test_filters_by_category_and_item(client, as_admin, ledger):
    """Transactions 03 · cases 05 and 06."""
    by_category = await _list(client, as_admin, category_id=str(ledger["carnes"].id))
    by_item = await _list(client, as_admin, item_id=str(ledger["rice"].id))

    assert {line["item"]["name"] for line in by_category["data"]} == {"Filé mignon"}
    assert len(by_category["data"]) == 3
    assert {line["item"]["name"] for line in by_item["data"]} == {"Arroz"}
    assert len(by_item["data"]) == 2


async def test_period_includes_the_start_and_excludes_the_end(client, as_admin, make_item, add_movement):
    """Transactions 03 · case 07."""
    item = await make_item()
    # Lines before Inventory 28 got effective_at = created_at (Inventory 40 · case 06)
    late_at, edge_at = datetime(2026, 10, 12, 23, 59, 59, tzinfo=UTC), datetime(2026, 10, 13, 0, 0, 0, tzinfo=UTC)
    late = await add_movement(item, created_at=late_at, effective_at=late_at)
    await add_movement(item, created_at=edge_at, effective_at=edge_at)

    body = await _list(
        client, as_admin, created_from="2026-10-12T00:00:00+00:00", created_to="2026-10-13T00:00:00+00:00"
    )

    assert _ids(body) == [str(late.id)]


@pytest.mark.parametrize(
    "params",
    [
        {"created_to": "2026-10-13T00:00:00"},
        {"created_from": "2026-10-13T00:00:00Z", "created_to": "2026-10-13T00:00:00Z"},
        {"unknown": "1"},
    ],
)
async def test_invalid_period_or_parameter(client, as_admin, params):
    """Transactions 03 · case 08."""
    response = await client.get(URL, params=params, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_search_by_name_without_accents(client, as_admin, ledger):
    """Transactions 03 · case 09."""
    body = await _list(client, as_admin, search="file")

    assert {line["item"]["name"] for line in body["data"]} == {"Filé mignon"}


async def test_search_by_sku(client, as_admin, ledger):
    """Transactions 03 · case 10."""
    body = await _list(client, as_admin, search="sec-0001")

    assert {line["item"]["name"] for line in body["data"]} == {"Arroz"}


async def test_search_by_author(client, as_admin, ledger):
    """Transactions 03 · case 11."""
    body = await _list(client, as_admin, search="toquis")

    assert _ids(body) == [ledger["outgoing"]["id"]]


@pytest.mark.parametrize("shape", ["bare-lower", "bare-upper", "prefixed-lower", "prefixed-upper"])
async def test_search_by_the_code_prefix(client, as_admin, ledger, shape):
    """Transactions 03 · case 12: the first 4 characters of the code."""
    code = ledger["waste"]["code"]  # MV-XXXXXXXX
    term = {
        "bare-lower": code[3:7].lower(),
        "bare-upper": code[3:7],
        "prefixed-lower": code[:7].lower(),
        "prefixed-upper": code[:7],
    }[shape]

    body = await _list(client, as_admin, search=term)

    assert ledger["waste"]["id"] in _ids(body)


@pytest.mark.parametrize("term", ["%", "_"])
async def test_search_wildcards_are_text(client, as_admin, ledger, term):
    """Transactions 03 · case 13."""
    body = await _list(client, as_admin, search=term)

    assert body["data"] == []


async def test_reversed_line_and_its_reversal(client, as_admin, ledger, add_movement):
    """Transactions 03 · case 14."""
    purchase = uuid.UUID(ledger["purchase"]["id"])
    reversal = await add_movement(
        ledger["filet"],
        movement_type="reversal",
        reversal_of_id=purchase,
        input_quantity=Decimal("-15"),
        input_unit="kg",
        applied_factor=Decimal(1000),
        quantity="-15000",
        total_value=Decimal("-1500.00"),
    )

    lines = {line["id"]: line for line in (await _list(client, as_admin))["data"]}

    original = lines[str(purchase)]
    assert original["reversed_by"] == {"id": str(reversal.id), "code": "MV-" + reversal.id.hex[:8].upper()}
    assert original["is_reversible"] is False
    reversal_out = lines[str(reversal.id)]
    assert reversal_out["reversal_of"] == {"id": str(purchase), "code": ledger["purchase"]["code"]}
    assert (reversal_out["is_reversible"], reversal_out["quantity"], reversal_out["balance_after"]) == (
        False,
        "-15.000",
        "35.500",
    )


async def test_base_unit_change_lines_have_no_balance_after(client, as_admin, created_item):
    """Transactions 03 · case 15."""
    await client.post(f"{ITEMS_URL}/{created_item['id']}/base-unit-change", json=TO_UNITS, headers=as_admin)

    lines = (await _list(client, as_admin, item_id=created_item["id"]))["data"]

    new_balance, reversal, original = lines
    assert (new_balance["movement_type"], new_balance["balance_after"], new_balance["quantity_unit"]) == (
        "initial_balance",
        "24.000",
        "Caixa",
    )
    assert (reversal["balance_after"], original["balance_after"]) == (None, None)
    assert (original["quantity"], original["quantity_unit"]) == ("10.000", "Lata")


async def test_cook_and_other_companies_see_nothing(
    client, as_cook, as_admin, as_admin_b, ledger, make_item, make_category, add_balance, company_b
):
    """Transactions 03 · case 16."""
    item_b = await make_item(company_b, await make_category(company_b, name="Carnes"))
    await add_balance(item_b, 1000)

    cook = await client.get(URL, headers=as_cook)
    other = await _list(client, as_admin_b)
    foreign_filter = await _list(client, as_admin, item_id=str(item_b.id))

    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert [line["item"]["id"] for line in other["data"]] == [str(item_b.id)]
    assert foreign_filter["data"] == []


async def test_a_page_costs_a_fixed_number_of_queries(client, as_admin, make_item, add_movement, db_engine):
    """Transactions 03 §9: 2 or 20 lines, same number of queries (never one per line)."""
    item = await make_item()
    for _ in range(20):
        await add_movement(item, movement_type="purchase", quantity="100")
    # The newest pair (purchase + reversal) is on both pages: every extra query runs on both
    last = await add_movement(item, movement_type="purchase", quantity="1000")
    await add_movement(item, movement_type="reversal", reversal_of_id=last.id, quantity="-1000")
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await _list(client, as_admin, page_size=2)
        small = len(statements)
        statements.clear()
        await _list(client, as_admin, page_size=20)
        large = len(statements)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert small > 0
    assert small == large


async def test_lines_follow_the_date_shown(client, as_admin, make_item, add_movement):
    """F13 (2026-12-04): a line written later with an earlier date of the fact goes below the others."""
    item = await make_item()
    today = await add_movement(item, effective_at=datetime(2026, 12, 4, 15, 34, tzinfo=UTC))
    received_before = await add_movement(item, effective_at=datetime(2026, 12, 4, 15, 30, tzinfo=UTC))
    received_after = await add_movement(item, effective_at=datetime(2026, 12, 4, 15, 35, tzinfo=UTC))

    body = await _list(client, as_admin)

    assert _ids(body) == [str(received_after.id), str(today.id), str(received_before.id)]


# --- period by the date of the fact and reversals by type (Inventory 40) -----------------------

NOV_20 = {"created_from": "2026-11-20T00:00:00+00:00", "created_to": "2026-11-21T00:00:00+00:00"}


def _today_period() -> dict:
    today = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return {"created_from": today.isoformat(), "created_to": (today + timedelta(days=1)).isoformat()}


@pytest.fixture
async def received_late(client, as_admin, make_item, with_cost) -> dict:
    """Arroz with a balance and a purchase posted today, received on 20/11."""
    rice = await make_item(name="Arroz")
    await with_cost(rice, 1000, "0.005")
    response = await client.post(
        URL,
        json={
            "movement_type": "purchase", "item_id": str(rice.id), "quantity": "2", "unit": "kg",
            "cost": {"unit_price": "6.00"}, "received_at": "2026-11-20T12:00:00+00:00",
        },
        headers=as_admin,
    )  # fmt: skip
    assert response.status_code == 201, response.text
    return {"rice": rice, "purchase": response.json()["data"]}


async def test_period_filters_by_the_date_of_the_fact(client, as_admin, received_late):
    """Inventory 40 · case 01."""
    purchase = received_late["purchase"]["id"]

    assert _ids(await _list(client, as_admin, **NOV_20)) == [purchase]
    assert purchase not in _ids(await _list(client, as_admin, **_today_period()))


async def test_fact_period_includes_the_start_and_excludes_the_end(client, as_admin, make_item, add_movement):
    """Inventory 40 · case 02: posted now, dated on the edges."""
    item = await make_item()
    start = await add_movement(item, effective_at=datetime(2026, 11, 20, 0, 0, tzinfo=UTC))
    await add_movement(item, effective_at=datetime(2026, 11, 21, 0, 0, tzinfo=UTC))

    assert _ids(await _list(client, as_admin, **NOV_20)) == [str(start.id)]


async def test_the_reversal_of_today_shows_on_the_date_of_the_original(client, as_admin, received_late, add_movement):
    """Inventory 40 · case 03: the reversal copies the date of the fact."""
    purchase = received_late["purchase"]
    reversal = await add_movement(
        received_late["rice"], movement_type="reversal", reversal_of_id=uuid.UUID(purchase["id"]), quantity="-2000",
        input_unit="g", total_value=Decimal("-12.00"), effective_at=datetime.fromisoformat(purchase["effective_at"]),
    )  # fmt: skip

    assert str(reversal.id) in _ids(await _list(client, as_admin, **NOV_20))
    assert str(reversal.id) not in _ids(await _list(client, as_admin, **_today_period()))


async def test_order_with_the_fact_period(client, as_admin, make_item, add_movement):
    """Inventory 40 · case 04 (Revision 2: the order is the one of F13, date shown then ledger order)."""
    item = await make_item()
    first = await add_movement(item, effective_at=datetime(2026, 11, 20, 10, tzinfo=UTC))
    second = await add_movement(item, effective_at=datetime(2026, 11, 20, 10, tzinfo=UTC))
    earlier = await add_movement(item, effective_at=datetime(2026, 11, 20, 8, tzinfo=UTC))

    assert _ids(await _list(client, as_admin, **NOV_20)) == [str(second.id), str(first.id), str(earlier.id)]


@pytest.fixture
async def reversed_purchase(client, as_admin, make_item, with_cost, add_movement) -> dict:
    """A purchase of Arroz reversed (same date of the fact), and a reversed waste of Feijão."""
    rice = await make_item(name="Arroz")
    beans = await make_item(name="Feijão")
    await with_cost(rice, 1000, "0.005")
    await with_cost(beans, 1000, "0.005")
    purchase = await add_movement(
        rice, movement_type="purchase", quantity="2000", input_unit="g", total_value=Decimal("12.00"),
        unit_cost=Decimal("0.006"), average_cost_after=Decimal("0.0057"),
    )  # fmt: skip
    reversal = await add_movement(
        rice, movement_type="reversal", reversal_of_id=purchase.id, quantity="-2000", input_unit="g",
        total_value=Decimal("-12.00"), effective_at=purchase.effective_at,
    )  # fmt: skip
    waste = await add_movement(beans, movement_type="waste", quantity="-100", input_unit="g", total_value=Decimal("-0.50"))
    waste_reversal = await add_movement(
        beans, movement_type="reversal", reversal_of_id=waste.id, quantity="100", input_unit="g", total_value=Decimal("0.50"),
    )  # fmt: skip
    return {"rice": rice, "purchase": purchase, "reversal": reversal, "waste_reversal": waste_reversal}


async def test_include_reversals_brings_the_reversal_of_the_type(client, as_admin, reversed_purchase):
    """Inventory 40 · case 12."""
    ids = (str(reversed_purchase["purchase"].id), str(reversed_purchase["reversal"].id))

    plain = await _list(client, as_admin, movement_type="purchase")
    both = await _list(client, as_admin, movement_type="purchase", include_reversals="true")

    assert _ids(plain) == [ids[0]] and plain["meta"]["total_items"] == 1
    assert set(_ids(both)) == set(ids) and both["meta"]["total_items"] == 2


async def test_include_reversals_leaves_out_reversals_of_other_types(client, as_admin, reversed_purchase):
    """Inventory 40 · case 13."""
    body = await _list(client, as_admin, movement_type="purchase", include_reversals="true")

    assert str(reversed_purchase["waste_reversal"].id) not in _ids(body)


async def test_include_reversals_without_a_type_changes_nothing(client, as_admin, reversed_purchase):
    """Inventory 40 · case 14."""
    assert _ids(await _list(client, as_admin, include_reversals="true")) == _ids(await _list(client, as_admin))


async def test_include_reversals_with_an_item_and_another_company(
    client, as_admin, as_admin_b, reversed_purchase, company_b, make_category, make_item, add_movement
):
    """Inventory 40 · case 15."""
    category_b = await make_category(company_b, name="Secos")
    rice_b = await make_item(company_b, category_b, name="Arroz")
    purchase_b = await add_movement(rice_b, movement_type="purchase", quantity="1000", input_unit="g", total_value=Decimal("5.00"))
    await add_movement(rice_b, movement_type="reversal", reversal_of_id=purchase_b.id, quantity="-1000", input_unit="g")
    other = await make_item(name="Milho")
    await add_movement(other, movement_type="purchase", quantity="1000", input_unit="g", total_value=Decimal("5.00"))

    body = await _list(
        client, as_admin, movement_type="purchase", include_reversals="true", item_id=str(reversed_purchase["rice"].id)
    )

    assert set(_ids(body)) == {str(reversed_purchase["purchase"].id), str(reversed_purchase["reversal"].id)}
