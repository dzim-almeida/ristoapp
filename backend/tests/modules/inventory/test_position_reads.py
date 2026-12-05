"""Reads of today for the dashboard (Inventory 37 §6.1 to §6.3)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfoNotFoundError

import pytest

from src.modules.inventory import public as inventory
from src.modules.inventory.schemas.items import ItemsSummaryQuery
from src.modules.inventory.services import items as item_service
from src.modules.inventory.services import lots as lot_service

pytestmark = pytest.mark.anyio

ITEMS_URL = "/api/v1/inventory/items"


async def _summary(db_session, ctx):
    return await item_service.get_summary(db_session, ctx, ItemsSummaryQuery())


async def _no_cost_item(make_item, add_movement, category, name="Manteiga", grams=500):
    item = await make_item(name=name, category=category)
    await add_movement(item, quantity=str(grams), average_cost_after=None)
    return item


# --- get_stock_position -----------------------------------------------------------------------


async def test_position_total_equals_the_summary_total(db_session, count_ctx, level_scenario):
    """Inventory 37 · case 01."""
    position = await inventory.get_stock_position(db_session, count_ctx)

    assert position.total_value == (await _summary(db_session, count_ctx)).total_stock_value
    assert position.total_value == Decimal("590.00")  # Gengibre (inactive) included


async def test_category_values_add_up_to_the_total(db_session, count_ctx, make_category, make_item, add_balance):
    """Inventory 37 · case 02."""
    dairy = await make_category(name="Laticínios")
    await add_balance(await make_item(name="Queijo", category=dairy), 10000)
    await add_balance(await make_item(name="Arroz"), 3333, Decimal("0.0123"))

    position = await inventory.get_stock_position(db_session, count_ctx)

    assert sum((category.value for category in position.categories), Decimal("0.00")) == position.total_value
    assert position.total_value == Decimal("141.00")


async def test_categories_by_value_then_name_without_accents_then_id(
    db_session, count_ctx, make_category, make_item, add_balance
):
    """Inventory 37 · case 03. The last tie (id) cannot be built: names are unique per company."""
    meats = await make_category(name="Carnes")
    acai = await make_category(name="Áçaí")
    bebidas = await make_category(name="Bebidas")
    await add_balance(await make_item(name="Picanha", category=meats), 30000)  # R$ 300.00
    await add_balance(await make_item(name="Polpa", category=acai), 1000)  # R$ 10.00
    await add_balance(await make_item(name="Suco", category=bebidas), 1000)  # R$ 10.00

    position = await inventory.get_stock_position(db_session, count_ctx)

    assert [category.name for category in position.categories] == ["Carnes", "Áçaí", "Bebidas"]


async def test_item_without_cost_is_worth_zero_and_counted(
    db_session, count_ctx, make_category, make_item, add_balance, add_movement
):
    """Inventory 37 · case 04."""
    dairy = await make_category(name="Laticínios")
    await add_balance(await make_item(name="Queijo", category=dairy), 10000)
    await _no_cost_item(make_item, add_movement, dairy)

    position = await inventory.get_stock_position(db_session, count_ctx)

    [category] = position.categories
    assert (category.value, category.items_with_balance, category.items_without_cost) == (Decimal("100.00"), 2, 1)
    assert (position.total_value, position.items_with_balance, position.items_without_cost) == (Decimal("100.00"), 2, 1)


async def test_inactive_item_with_balance_counts(db_session, count_ctx, make_item, add_balance):
    """Inventory 37 · case 05."""
    await add_balance(await make_item(name="Gengibre", is_active=False), 1000)

    position = await inventory.get_stock_position(db_session, count_ctx)

    assert (position.total_value, position.items_with_balance) == (Decimal("10.00"), 1)


async def test_item_with_zero_or_negative_balance_is_left_out(
    db_session, count_ctx, make_item, add_balance, add_movement
):
    """Inventory 37 · case 06."""
    await add_balance(await make_item(name="Arroz"), 1000)
    await make_item(name="Feijão")  # no line: zero
    emptied = await make_item(name="Sal")  # the ledger never goes below zero (balance_after_not_negative)
    await add_balance(emptied, 200)
    await add_movement(emptied, movement_type="waste", quantity="-200", average_cost_after=Decimal("0.01"))

    position = await inventory.get_stock_position(db_session, count_ctx)

    assert position.items_with_balance == 1
    assert [category.items_with_balance for category in position.categories] == [1]


async def test_empty_category_is_left_out_and_inactive_one_with_balance_shows(
    db_session, count_ctx, make_category, make_item, add_balance
):
    """Inventory 37 · case 07."""
    await make_category(name="Vazia")
    old = await make_category(name="Antiga", is_active=False)
    await add_balance(await make_item(name="Arroz", category=old), 1000)

    position = await inventory.get_stock_position(db_session, count_ctx)

    assert [category.name for category in position.categories] == ["Antiga"]


async def test_semi_prepared_item_counts_in_its_category(db_session, count_ctx, make_category, make_item, make_lot):
    """Inventory 37 · case 08."""
    bases = await make_category(name="Bases")
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l", category=bases)
    await make_lot(molho, code="OP-2026-001", quantity=2000, cost="0.02")

    position = await inventory.get_stock_position(db_session, count_ctx)

    [category] = position.categories
    assert (category.category_id, category.value) == (bases.id, Decimal("40.00"))


async def test_position_ignores_another_company(
    db_session, count_ctx, company_b, make_category, make_item, add_balance
):
    """Inventory 37 · case 09."""
    category_b = await make_category(company_b, name="Secos")
    await add_balance(await make_item(company_b, category_b, name="Arroz"), 1000)

    position = await inventory.get_stock_position(db_session, count_ctx)

    assert (position.total_value, position.items_with_balance, position.categories) == (Decimal("0.00"), 0, [])


# --- get_level_counts -------------------------------------------------------------------------


@pytest.fixture
async def levels(make_item, add_balance):
    """One item per level (minimum 5,000 g, maximum 30,000 g), an inactive one below the minimum
    and an item at zero without a minimum (Revision 2)."""
    for name, grams in (("Açúcar", 0), ("Batata", 1500), ("Damasco", 4000), ("Ervilha", 10000), ("Farinha", 40000)):
        await add_balance(await make_item(name=name), grams)
    await add_balance(await make_item(name="Gengibre", is_active=False), 1000)
    await make_item(name="Hortelã", min_stock=Decimal(0))


async def test_level_counts_split_the_zeroed_from_the_rest(db_session, count_ctx, levels):
    """Inventory 37 · case 10 (and Revision 2: the zeroed item without a minimum counts nowhere)."""
    counts = await inventory.get_level_counts(db_session, count_ctx)

    assert (counts.out_of_stock, counts.below_minimum_with_balance, counts.total) == (1, 2, 3)


async def test_inactive_item_below_minimum_does_not_count(db_session, count_ctx, make_item, add_balance):
    """Inventory 37 · case 11."""
    await add_balance(await make_item(name="Gengibre", is_active=False), 1000)
    await make_item(name="Hortelã", is_active=False)

    counts = await inventory.get_level_counts(db_session, count_ctx)

    assert (counts.out_of_stock, counts.below_minimum_with_balance, counts.total) == (0, 0, 0)


async def test_level_total_equals_the_summary(db_session, count_ctx, levels):
    """Inventory 37 · case 12."""
    counts = await inventory.get_level_counts(db_session, count_ctx)

    assert counts.total == (await _summary(db_session, count_ctx)).below_minimum


async def test_level_counts_match_the_list_filters(db_session, count_ctx, client, as_admin, levels):
    """Inventory 37 · case 13 (Revision 2: below_minimum_out_of_stock)."""
    counts = await inventory.get_level_counts(db_session, count_ctx)

    async def total(level: str) -> int:
        response = await client.get(ITEMS_URL, params={"stock_level": level}, headers=as_admin)
        assert response.status_code == 200, response.text
        return response.json()["meta"]["total_items"]

    assert counts.out_of_stock == await total("below_minimum_out_of_stock")
    assert counts.below_minimum_with_balance == await total("below_minimum_with_balance")
    assert counts.total == await total("below_minimum")


async def test_level_counts_ignore_another_company(db_session, count_ctx, company_b, make_category, make_item):
    """Inventory 37 · case 14."""
    category_b = await make_category(company_b, name="Secos")
    await make_item(company_b, category_b, name="Arroz")

    counts = await inventory.get_level_counts(db_session, count_ctx)

    assert counts.total == 0


# --- get_expiry_risks -------------------------------------------------------------------------

# 03/12 at 10:00 in São Paulo (UTC-3)
NOW = datetime(2026, 12, 3, 13, 0, tzinfo=UTC)


@pytest.fixture
def frozen_now(monkeypatch):
    monkeypatch.setattr(lot_service, "now_utc", lambda: NOW)
    return NOW


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")


@pytest.fixture
def lot_expiring_at(make_lot, molho):
    """A lot of the semi-prepared item that expires at an absolute instant."""
    counter = iter(range(1, 100))

    async def factory(expires_at: datetime, *, item=None, quantity: int = 1000):
        lot = await make_lot(item or molho, code=f"OP-2026-{next(counter):03d}", quantity=quantity)
        lot.expires_at = expires_at
        lot.produced_at = min(lot.produced_at, expires_at - timedelta(hours=1))
        return lot

    return factory


def _at(day: int, hour: int, minute: int = 0) -> datetime:
    """A local instant of December 2026 in São Paulo, in UTC."""
    return datetime(2026, 12, day, hour, minute, tzinfo=UTC) + timedelta(hours=3)


async def test_expiry_bands(db_session, count_ctx, frozen_now, lot_expiring_at):
    """Inventory 37 · case 15."""
    await lot_expiring_at(NOW - timedelta(minutes=1))  # expired
    await lot_expiring_at(NOW + timedelta(hours=23, minutes=59))  # within 24 h
    await lot_expiring_at(NOW + timedelta(hours=24))  # exactly 24 h: 2 to 3 days
    await lot_expiring_at(_at(5, 23, 59))  # today + 2, last minute

    risks = await inventory.get_expiry_risks(db_session, count_ctx)

    assert (risks.expired, risks.within_24h, risks.in_2_to_3_days) == (1, 1, 2)
    assert risks.as_of == NOW


async def test_lot_expiring_today_plus_three_counts_nowhere(db_session, count_ctx, frozen_now, lot_expiring_at):
    """Inventory 37 · case 16."""
    await lot_expiring_at(_at(6, 0, 0))

    risks = await inventory.get_expiry_risks(db_session, count_ctx)

    assert (risks.expired, risks.within_24h, risks.in_2_to_3_days) == (0, 0, 0)


async def test_the_local_day_follows_the_timezone(db_session, count_ctx, frozen_now, lot_expiring_at):
    """Inventory 37 · case 17: 05/12 at 22:00 in São Paulo is 06/12 at 01:00 UTC."""
    await lot_expiring_at(_at(5, 22))

    local = await inventory.get_expiry_risks(db_session, count_ctx)
    utc = await inventory.get_expiry_risks(db_session, count_ctx, timezone="UTC")

    assert (local.in_2_to_3_days, utc.in_2_to_3_days) == (1, 0)


async def test_lot_without_balance_counts_nowhere(db_session, count_ctx, frozen_now, lot_expiring_at):
    """Inventory 37 · case 18."""
    for expires_at in (NOW - timedelta(hours=1), NOW + timedelta(hours=2), NOW + timedelta(hours=30)):
        lot = await lot_expiring_at(expires_at)
        lot.balance = Decimal(0)

    risks = await inventory.get_expiry_risks(db_session, count_ctx)

    assert (risks.expired, risks.within_24h, risks.in_2_to_3_days) == (0, 0, 0)


async def test_unlotted_items_count_semi_prepared_only(
    db_session, count_ctx, frozen_now, molho, make_item, lot_expiring_at, add_unlotted, add_balance
):
    """Inventory 37 · case 19."""
    await lot_expiring_at(NOW + timedelta(hours=72))
    await add_unlotted(molho, 500)
    await add_balance(await make_item(name="Arroz"), 1000)  # raw: never "without lot"

    risks = await inventory.get_expiry_risks(db_session, count_ctx)

    assert risks.unlotted_items == 1


async def test_expiry_risks_ignore_another_company(
    db_session, count_ctx, frozen_now, company_b, make_category, make_item, lot_expiring_at
):
    """Inventory 37 · case 20."""
    category_b = await make_category(company_b, name="Bases")
    caldo_b = await make_item(company_b, category_b, name="Caldo", kind="semi_prepared", base_unit="ml", unit="l")
    await lot_expiring_at(NOW - timedelta(hours=1), item=caldo_b)

    risks = await inventory.get_expiry_risks(db_session, count_ctx)

    assert (risks.expired, risks.within_24h, risks.in_2_to_3_days, risks.unlotted_items) == (0, 0, 0, 0)


async def test_unknown_timezone_raises(db_session, count_ctx):
    """Inventory 37 · case 21."""
    with pytest.raises(ZoneInfoNotFoundError):
        await inventory.get_expiry_risks(db_session, count_ctx, timezone="Mars/Olympus")


# --- get_stock_position_at (Inventory 38) -----------------------------------------------------


def _nov(day: int, hour: int = 12) -> datetime:
    return datetime(2026, 11, day, hour, tzinfo=UTC)


@pytest.fixture
def purchase(add_movement):
    """A purchase line in grams at a cost per gram, dated by the fact (effective_at)."""

    async def factory(item, grams: int, cost: str, *, on: datetime, average: str | None = None):
        quantity, unit_cost = Decimal(grams), Decimal(cost)
        return await add_movement(
            item,
            movement_type="purchase",
            quantity=str(quantity),
            total_value=(quantity * unit_cost).quantize(Decimal("0.01")),
            unit_cost=unit_cost,
            average_cost_after=Decimal(average or cost),
            effective_at=on,
        )

    return factory


async def _position_at(db_session, ctx, at: datetime):
    return await inventory.get_stock_position_at(db_session, ctx, at=at)


async def test_position_at_now_equals_today(db_session, count_ctx, level_scenario):
    """Inventory 38 · case 01."""
    at_now = await _position_at(db_session, count_ctx, datetime.now(UTC))
    today = await inventory.get_stock_position(db_session, count_ctx)

    assert at_now.total_value == today.total_value == (await _summary(db_session, count_ctx)).total_stock_value
    assert at_now.items_with_balance == today.items_with_balance


async def test_position_at_a_date_before_and_after_a_purchase(db_session, count_ctx, make_item, purchase):
    """Inventory 38 · case 02."""
    await purchase(await make_item(name="Arroz"), 10000, "0.01", on=_nov(20))

    values = [(await _position_at(db_session, count_ctx, _nov(day))).total_value for day in (19, 20, 25)]

    assert values == [Decimal("0.00"), Decimal("100.00"), Decimal("100.00")]


async def test_position_cost_is_the_last_average_by_the_date_of_the_fact(db_session, count_ctx, make_item, purchase):
    """Inventory 38 · case 03."""
    rice = await make_item(name="Arroz")
    await purchase(rice, 1000, "0.01", on=_nov(10))
    await purchase(rice, 1000, "0.03", on=_nov(20), average="0.02")

    between = await _position_at(db_session, count_ctx, _nov(15))
    after = await _position_at(db_session, count_ctx, _nov(25))

    assert (between.total_value, after.total_value) == (Decimal("10.00"), Decimal("40.00"))


async def test_purchase_recorded_today_with_an_old_receipt_counts_from_the_receipt(
    db_session, count_ctx, make_item, purchase, add_balance
):
    """Inventory 38 · case 04: the line is written after the later one, but dated 20/11 (D1, D3)."""
    rice = await make_item(name="Arroz")
    await purchase(rice, 1000, "0.01", on=_nov(24))
    await purchase(rice, 2000, "0.01", on=_nov(20))  # recorded last, received first

    assert (await _position_at(db_session, count_ctx, _nov(22))).total_value == Decimal("20.00")
    assert (await _position_at(db_session, count_ctx, _nov(25))).total_value == Decimal("30.00")


async def test_an_output_reduces_the_position_from_its_date(db_session, count_ctx, make_item, purchase, add_movement):
    """Inventory 38 · case 05."""
    rice = await make_item(name="Arroz")
    await purchase(rice, 1000, "0.01", on=_nov(10))
    await add_movement(rice, movement_type="waste", quantity="-400", average_cost_after=Decimal("0.01"), effective_at=_nov(22))

    values = [(await _position_at(db_session, count_ctx, _nov(day))).total_value for day in (21, 22, 30)]

    assert values == [Decimal("10.00"), Decimal("6.00"), Decimal("6.00")]


async def test_a_purchase_and_its_reversal_leave_nothing(db_session, count_ctx, make_item, purchase, add_movement):
    """Inventory 38 · case 06."""
    rice = await make_item(name="Arroz")
    await purchase(rice, 1000, "0.01", on=_nov(10))
    before = await _position_at(db_session, count_ctx, _nov(15))
    original = await purchase(rice, 500, "0.02", on=_nov(18), average="0.0133")
    await add_movement(
        rice, movement_type="reversal", quantity="-500", average_cost_after=Decimal("0.01"),
        reversal_of_id=original.id, effective_at=_nov(18),
    )

    after = await _position_at(db_session, count_ctx, _nov(25))

    assert (after.total_value, after.items_with_balance) == (before.total_value, before.items_with_balance)


async def test_item_at_zero_on_the_date_is_left_out(db_session, count_ctx, make_item, purchase, add_movement):
    """Inventory 38 · case 07."""
    rice = await make_item(name="Arroz")
    await purchase(rice, 1000, "0.01", on=_nov(10))
    await add_movement(rice, movement_type="waste", quantity="-1000", average_cost_after=Decimal("0.01"), effective_at=_nov(12))

    position = await _position_at(db_session, count_ctx, _nov(20))

    assert (position.total_value, position.items_with_balance) == (Decimal("0.00"), 0)


async def test_item_without_cost_on_the_date(db_session, count_ctx, make_item, purchase, add_movement):
    """Inventory 38 · case 08."""
    await purchase(await make_item(name="Arroz"), 1000, "0.01", on=_nov(10))
    await add_movement(await make_item(name="Feijão"), quantity="500", effective_at=_nov(10))

    position = await _position_at(db_session, count_ctx, _nov(20))

    assert (position.total_value, position.items_with_balance, position.items_without_cost) == (Decimal("10.00"), 2, 1)


async def test_inactive_and_semi_prepared_items_count(db_session, count_ctx, make_item, purchase):
    """Inventory 38 · case 09 (D4)."""
    await purchase(await make_item(name="Gengibre", is_active=False), 1000, "0.01", on=_nov(10))
    await purchase(await make_item(name="Molho", kind="semi_prepared"), 1000, "0.02", on=_nov(10))

    position = await _position_at(db_session, count_ctx, _nov(20))

    assert (position.total_value, position.items_with_balance) == (Decimal("30.00"), 2)


async def test_a_balance_negative_on_the_date_neither_counts_nor_subtracts(
    db_session, count_ctx, make_item, purchase, add_movement
):
    """Inventory 38 · case 10: an output dated before the purchase that fed it."""
    rice = await make_item(name="Arroz")
    await purchase(rice, 1000, "0.01", on=_nov(25))
    await add_movement(rice, movement_type="waste", quantity="-500", average_cost_after=Decimal("0.01"), effective_at=_nov(20))
    await purchase(await make_item(name="Feijão"), 1000, "0.02", on=_nov(10))

    position = await _position_at(db_session, count_ctx, _nov(22))

    assert (position.total_value, position.items_with_balance) == (Decimal("20.00"), 1)


async def test_at_without_timezone_raises(db_session, count_ctx):
    """Inventory 38 · case 11."""
    with pytest.raises(ValueError):
        await _position_at(db_session, count_ctx, datetime(2026, 11, 20, 12))


async def test_at_in_the_future_is_the_current_position(db_session, count_ctx, level_scenario):
    """Inventory 38 · case 12."""
    future = await _position_at(db_session, count_ctx, datetime.now(UTC) + timedelta(days=30))

    assert future.total_value == (await inventory.get_stock_position(db_session, count_ctx)).total_value
    assert future.at > datetime.now(UTC)


async def test_position_at_ignores_another_company(db_session, count_ctx, company_b, make_category, make_item, purchase):
    """Inventory 38 · case 13."""
    category_b = await make_category(company_b, name="Secos")
    await purchase(await make_item(company_b, category_b, name="Arroz"), 1000, "0.01", on=_nov(10))

    position = await _position_at(db_session, count_ctx, _nov(20))

    assert (position.total_value, position.items_with_balance) == (Decimal("0.00"), 0)


async def test_position_at_runs_one_statement(db_session, db_engine, count_ctx, make_item, purchase):
    """Inventory 38 · case 14."""
    from sqlalchemy import event

    for number in range(5):
        await purchase(await make_item(name=f"Item {number}"), 1000, "0.01", on=_nov(10))
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        position = await _position_at(db_session, count_ctx, _nov(20))
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert len(statements) == 1
    assert position.items_with_balance == 5
