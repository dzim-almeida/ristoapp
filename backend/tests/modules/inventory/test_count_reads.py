"""Reads for the stock count module (Inventory 27 §10, cases 01 to 12)."""

from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.inventory import public
from src.modules.inventory.database import repository
from tests.modules.recipes.conftest import ctx, security_ctx  # noqa: F401

pytestmark = pytest.mark.anyio


async def test_the_marker_is_the_last_line_with_its_balance_and_cost(db_session, ctx, make_item, with_cost, add_movement):
    """Case 01."""
    item = await make_item()
    await with_cost(item, 5000, "0.010")
    await add_movement(item, movement_type="stock_adjustment", reason="Conferência", quantity="-1000", input_unit="g")
    last = await add_movement(item, movement_type="stock_adjustment", reason="Conferência", quantity="500", input_unit="g")

    markers = await public.get_stock_markers(db_session, ctx, [item.id])
    snapshot = (await repository.get_stock_snapshots(db_session, company_id=item.company_id, item_ids=[item.id]))[item.id]

    marker = markers[item.id]
    assert marker.entry_number == last.entry_number
    assert (marker.balance, marker.average_cost) == (snapshot.balance, snapshot.average_cost)
    assert marker.balance == Decimal("4500")


async def test_an_item_without_lines_has_a_zero_marker(db_session, ctx, make_item):
    """Case 02."""
    item = await make_item()

    assert (await public.get_stock_markers(db_session, ctx, [item.id]))[item.id] == public.StockMarker(
        item_id=item.id, entry_number=0, balance=Decimal(0), average_cost=None
    )


async def test_an_entry_and_an_exit_change_the_marker_not_the_balance(db_session, ctx, make_item, with_cost, add_movement):
    """Case 03 (T21)."""
    item = await make_item()
    await with_cost(item, 5000, "0.010")
    before = (await public.get_stock_markers(db_session, ctx, [item.id]))[item.id]

    await add_movement(item, movement_type="stock_adjustment", reason="Entrada", quantity="2000", input_unit="g")
    await add_movement(item, movement_type="stock_adjustment", reason="Conferência", quantity="-2000", input_unit="g")
    after = (await public.get_stock_markers(db_session, ctx, [item.id]))[item.id]

    assert after.balance == before.balance
    assert after.entry_number > before.entry_number


async def test_items_of_another_company_are_absent(db_session, ctx, make_item, company_b):
    """Case 04."""
    mine = await make_item()
    theirs = await make_item(company=company_b, name="Outro")

    markers = await public.get_stock_markers(db_session, ctx, [mine.id, theirs.id])

    assert set(markers) == {mine.id}


async def test_inactive_items_have_a_marker(db_session, ctx, make_item):
    """Case 05."""
    item = await make_item(is_active=False)

    assert item.id in await public.get_stock_markers(db_session, ctx, [item.id])


async def test_ten_markers_are_read_in_one_statement(db_session, ctx, make_item, with_cost):
    """Case 06."""
    items = [await make_item(name=f"Insumo {n}") for n in range(10)]
    for item in items:
        await with_cost(item, 1000, "0.010")
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    sync_engine = db_session.bind.sync_engine if hasattr(db_session.bind, "sync_engine") else db_session.bind
    event.listen(sync_engine, "before_cursor_execute", count)
    try:
        markers = await public.get_stock_markers(db_session, ctx, [item.id for item in items])
    finally:
        event.remove(sync_engine, "before_cursor_execute", count)

    assert len(markers) == 10
    assert len(statements) == 1


async def test_packages_come_active_and_inactive_by_name(db_session, ctx, make_item, make_package):
    """Case 07."""
    item = await make_item()
    box = await make_package(item, name="Caixa", factor="5000")
    can = await make_package(item, name="Lata", factor="1200", is_active=False)

    packages = (await public.get_item_packages(db_session, ctx, [item.id]))[item.id]

    assert packages == [
        public.ItemPackageInfo(id=box.id, item_id=item.id, name="Caixa", factor=Decimal("5000.0000"), is_active=True),
        public.ItemPackageInfo(id=can.id, item_id=item.id, name="Lata", factor=Decimal("1200.0000"), is_active=False),
    ]


async def test_items_without_packages_and_other_companies(db_session, ctx, make_item, make_package, company_b):
    """Case 08."""
    bare = await make_item()
    theirs = await make_item(company=company_b, name="Outro")
    await make_package(theirs)

    packages = await public.get_item_packages(db_session, ctx, [bare.id, theirs.id])

    assert packages == {bare.id: []}


@pytest.fixture
async def shelf(make_item, make_category):
    """Two categories (Bebidas, Secos) with items out of name order and an inactive one."""
    drinks = await make_category(name="Bebidas")
    dry = await make_category(name="Secos Extras")
    return {
        "suco": await make_item(name="Suco", category=drinks),
        "agua": await make_item(name="Água", category=drinks),
        "arroz": await make_item(name="Arroz", category=dry),
        "feijao": await make_item(name="Feijão", category=dry),
        "velho": await make_item(name="Velho", category=dry, is_active=False),
        "drinks": drinks,
        "dry": dry,
    }


async def test_active_items_by_category_then_name(db_session, ctx, shelf):
    """Case 09."""
    ids = await public.list_active_item_ids(db_session, ctx)

    assert ids == [shelf["agua"].id, shelf["suco"].id, shelf["arroz"].id, shelf["feijao"].id]


async def test_active_items_of_the_categories_only(db_session, ctx, shelf, make_category, company_b):
    """Case 10."""
    other = await make_category(company_b, name="Bebidas")

    assert await public.list_active_item_ids(db_session, ctx, category_ids=[shelf["dry"].id]) == [
        shelf["arroz"].id,
        shelf["feijao"].id,
    ]
    assert await public.list_active_item_ids(db_session, ctx, category_ids=[other.id]) == []


async def test_the_limit_bounds_the_answer(db_session, ctx, shelf, make_item):
    """Case 11."""
    await make_item(name="Zebra", category=shelf["dry"])

    assert await public.list_active_item_ids(db_session, ctx, limit=2) == [shelf["agua"].id, shelf["suco"].id]


async def test_stock_items_carry_the_sku(db_session, ctx, make_item):
    """Case 12."""
    with_sku = await make_item(name="Com SKU", sku="FAR-001")
    without = await make_item(name="Sem SKU")

    items = await public.get_stock_items(db_session, ctx, [with_sku.id, without.id])

    assert (items[with_sku.id].sku, items[without.id].sku) == ("FAR-001", None)
