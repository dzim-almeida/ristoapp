"""GET /api/v1/inventory/movements/summary (Transactions 03 §4.2)."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import ITEMS_URL, TO_UNITS, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements/summary"
YESTERDAY = datetime(2026, 10, 12, 15, 0, tzinfo=UTC)
TODAY = datetime(2026, 10, 13, 15, 0, tzinfo=UTC)
PERIOD_TODAY = {"created_from": "2026-10-13T00:00:00+00:00", "created_to": "2026-10-14T00:00:00+00:00"}
PERIOD_YESTERDAY = {"created_from": "2026-10-12T00:00:00+00:00", "created_to": "2026-10-13T00:00:00+00:00"}
EMPTY = {"purchases_value": "0.00", "production_use_value": "0.00", "waste_value": "0.00", "reversals_count": 0}


@pytest.fixture
async def filet(make_item, add_movement):
    item = await make_item(name="Filé mignon")
    await add_movement(item, quantity="45500", total_value=Decimal("4090.45"), created_at=YESTERDAY, effective_at=YESTERDAY)
    return item


@pytest.fixture
def line(add_movement, filet):
    """A line of the filet today (or at `created_at`), with its total value."""

    async def add(movement_type: str, quantity: str, total: str, **fields):
        created_at = fields.pop("created_at", TODAY)
        return await add_movement(
            filet,
            movement_type=movement_type,
            quantity=quantity,
            total_value=Decimal(total),
            created_at=created_at,
            # Lines before Inventory 28 got effective_at = created_at (Inventory 40 · case 06)
            effective_at=fields.pop("effective_at", created_at),
            **fields,
        )

    return add


async def _summary(client, headers, period=PERIOD_TODAY) -> dict:
    response = await client.get(URL, params=period, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_cards_of_the_period(client, as_admin, line):
    """Transactions 03 · case 17."""
    await line("purchase", "15000", "1500.00")
    await line("production_use", "-10000", "-899.00")
    await line("waste", "-500", "-50.00")

    assert await _summary(client, as_admin) == {
        "purchases_value": "1500.00",
        "production_use_value": "899.00",
        "waste_value": "50.00",
        "reversals_count": 0,
    }


async def test_a_reversal_nets_its_card(client, as_admin, line):
    """Transactions 03 · case 18."""
    await line("purchase", "15000", "1500.00")
    outgoing = await line("production_use", "-10000", "-899.00")
    await line("waste", "-500", "-50.00")
    await line("reversal", "10000", "899.00", reversal_of_id=outgoing.id)

    data = await _summary(client, as_admin)

    assert (data["production_use_value"], data["reversals_count"]) == ("0.00", 1)
    assert data["purchases_value"] == "1500.00"


async def test_a_reversal_counts_on_the_date_of_the_original(client, as_admin, line):
    """Transactions 03 · case 19, revised by Inventory 40 · case 08 (D3): purchase yesterday,
    reversal written today with the date of the fact of the purchase."""
    purchase = await line("purchase", "15000", "1500.00", created_at=YESTERDAY)
    await line("reversal", "-15000", "-1500.00", reversal_of_id=purchase.id, effective_at=YESTERDAY)

    yesterday = await _summary(client, as_admin, PERIOD_YESTERDAY)

    assert (yesterday["purchases_value"], yesterday["reversals_count"]) == ("0.00", 1)
    assert await _summary(client, as_admin) == EMPTY


async def test_adjustments_stay_out_of_the_cards(client, as_admin, line):
    """Transactions 03 · case 20."""
    await line("stock_adjustment", "2000", "190.00")
    await line("stock_adjustment", "-1000", "-89.90")

    assert await _summary(client, as_admin) == EMPTY


async def test_base_unit_change_reversal_is_not_counted(client, as_admin, created_item):
    """Transactions 03 · case 21: the change happens now, inside a wide period."""
    await client.post(f"{ITEMS_URL}/{created_item['id']}/base-unit-change", json=TO_UNITS, headers=as_admin)
    period = {"created_from": "2000-01-01T00:00:00+00:00", "created_to": "2100-01-01T00:00:00+00:00"}

    assert (await _summary(client, as_admin, period))["reversals_count"] == 0


@pytest.mark.parametrize("params", [{}, {"created_from": PERIOD_TODAY["created_from"]}, {"created_to": PERIOD_TODAY["created_to"]}])
async def test_the_period_is_required(client, as_admin, params):
    """Transactions 03 · case 22."""
    response = await client.get(URL, params=params, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_cook_is_refused_and_companies_are_apart(client, as_cook, as_admin_b, line):
    """Transactions 03 · case 23."""
    await line("purchase", "15000", "1500.00")

    cook = await client.get(URL, params=PERIOD_TODAY, headers=as_cook)

    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert await _summary(client, as_admin_b) == EMPTY


# --- by the date of the fact (Inventory 40) ----------------------------------------------------


async def test_purchase_received_before_counts_on_its_receipt(client, as_admin, line):
    """Inventory 40 · case 07: posted today, received yesterday."""
    await line("purchase", "15000", "1500.00", effective_at=YESTERDAY)

    assert (await _summary(client, as_admin, PERIOD_YESTERDAY))["purchases_value"] == "1500.00"
    assert (await _summary(client, as_admin))["purchases_value"] == "0.00"


async def test_cards_equal_the_purchase_list_with_reversals(client, as_admin, line):
    """Inventory 40 · case 09 (decision 58)."""
    kept = await line("purchase", "15000", "1500.00")
    gone = await line("purchase", "1000", "100.00", effective_at=TODAY)
    await line("reversal", "-1000", "-100.00", reversal_of_id=gone.id, created_at=datetime.now(UTC), effective_at=TODAY)
    await line("purchase", "2000", "200.00", effective_at=YESTERDAY)

    rows = await client.get(
        "/api/v1/inventory/movements",
        params=PERIOD_TODAY | {"movement_type": "purchase", "include_reversals": "true", "page_size": 100},
        headers=as_admin,
    )
    listed = sum(Decimal(row["total_value"]) for row in rows.json()["data"])

    assert str(listed) == (await _summary(client, as_admin))["purchases_value"] == "1500.00"
    assert kept.id  # the purchase kept is the only one left in the period


async def test_initial_balance_and_its_reversal_stay_out(client, as_admin, line):
    """Inventory 40 · case 10."""
    initial = await line("initial_balance", "1000", "100.00")
    await line("reversal", "-1000", "-100.00", reversal_of_id=initial.id)

    assert await _summary(client, as_admin) == EMPTY


async def test_another_company_is_left_out_by_the_fact_date(client, as_admin_b, line):
    """Inventory 40 · case 11."""
    await line("purchase", "15000", "1500.00", effective_at=YESTERDAY)

    assert await _summary(client, as_admin_b, PERIOD_YESTERDAY) == EMPTY
