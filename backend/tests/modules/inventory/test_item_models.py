"""Constraints and triggers of the items, packages and stock ledger tables."""

from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from src.modules.inventory.database.model import (
    InventoryCategory,
    InventoryItem,
    InventoryItemPackage,
    StockMovement,
)

pytestmark = pytest.mark.anyio


def _constraint(exc_info) -> str | None:
    return exc_info.value.orig.diag.constraint_name


async def _fails_with(db_session, coro_factory, expected_exc=IntegrityError):
    with pytest.raises(expected_exc) as exc_info:
        async with db_session.begin_nested():
            await coro_factory()
    return exc_info


async def test_item_normalized_name_is_unique_per_company(db_session, make_item, company_b, make_category):
    """Inventory 02 · case 15."""
    await make_item(name="Mussarela")
    exc_info = await _fails_with(db_session, lambda: make_item(name="MUSSARELA"))
    assert _constraint(exc_info) == "uq_inventory_items_company_normalized_name"

    category_b = await make_category(company_b, name="Secos")
    await make_item(company_b, category_b, name="Mussarela")


async def test_item_normalized_sku_is_unique_but_may_be_null(db_session, make_item):
    """Inventory 02 · case 16."""
    await make_item(name="A", sku="PRD-1")
    exc_info = await _fails_with(db_session, lambda: make_item(name="B", sku="prd-1"))
    assert _constraint(exc_info) == "uq_inventory_items_company_normalized_sku"

    await make_item(name="C")
    await make_item(name="D")


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"base_unit": "g", "unit": "l"}, "ck_inventory_items_unit_matches_base"),
        ({"min_stock": Decimal(10), "max_stock": Decimal(10)}, "ck_inventory_items_max_stock_above_min"),
    ],
)
async def test_item_unit_and_stock_range_checks(db_session, make_item, overrides, constraint):
    """Inventory 02 · case 17."""
    exc_info = await _fails_with(db_session, lambda: make_item(**overrides))
    assert _constraint(exc_info) == constraint


async def test_package_checks(db_session, make_item, make_package):
    """Inventory 02 · case 18."""
    item = await make_item()
    exc_info = await _fails_with(db_session, lambda: make_package(item, factor="0"))
    assert _constraint(exc_info) == "ck_inventory_item_packages_factor_positive"

    await make_package(item, name="Lata")
    exc_info = await _fails_with(db_session, lambda: make_package(item, name="LATA"))
    assert _constraint(exc_info) == "uq_inventory_item_packages_item_normalized_name"


async def test_movement_needs_exactly_unit_or_package_and_non_zero_quantity(
    db_session, make_item, make_package, add_movement
):
    """Inventory 02 · case 19."""
    item = await make_item()
    package = await make_package(item)

    exc_info = await _fails_with(db_session, lambda: add_movement(item, package_id=package.id))
    assert _constraint(exc_info) == "ck_stock_movements_unit_or_package"
    exc_info = await _fails_with(db_session, lambda: add_movement(item, input_unit=None))
    assert _constraint(exc_info) == "ck_stock_movements_unit_or_package"
    exc_info = await _fails_with(db_session, lambda: add_movement(item, quantity="0"))
    assert _constraint(exc_info) == "ck_stock_movements_quantity_not_zero"


@pytest.mark.parametrize(
    ("statement", "message"),
    [
        ("UPDATE stock_movements SET quantity = 1 WHERE id = :id", "UPDATE on stock_movements is not allowed"),
        ("DELETE FROM stock_movements WHERE id = :id", "DELETE on stock_movements is not allowed"),
        # CASCADE: the lot allocations reference the ledger (Inventory 17); the trigger still refuses
        ("TRUNCATE stock_movements CASCADE", "TRUNCATE on stock_movements is not allowed"),
    ],
)
async def test_ledger_is_append_only(db_session, make_item, add_movement, statement, message):
    """Inventory 02 · cases 20 to 22."""
    item = await make_item()
    movement = await add_movement(item)
    params = {"id": movement.id} if ":id" in statement else {}

    exc_info = await _fails_with(
        db_session, lambda: db_session.execute(text(statement), params), ProgrammingError
    )

    assert message in str(exc_info.value)


async def test_deleting_the_item_cascades_to_packages_and_ledger(db_session, make_item, make_package, add_movement):
    """Inventory 02 · case 23: the only DELETE the ledger accepts."""
    item = await make_item()
    package = await make_package(item)
    original = await add_movement(
        item, input_unit=None, package_id=package.id, applied_factor=Decimal(1200), quantity="12000"
    )
    await add_movement(item, movement_type="reversal", reversal_of_id=original.id, quantity="-12000")

    await db_session.execute(delete(InventoryItem).where(InventoryItem.id == item.id))

    for model in (InventoryItemPackage, StockMovement):
        remaining = await db_session.scalar(
            select(func.count()).select_from(model).where(model.item_id == item.id)
        )
        assert remaining == 0


async def test_package_used_by_the_ledger_cannot_be_deleted(db_session, make_item, make_package, add_movement):
    """Inventory 02 · case 24."""
    item = await make_item()
    package = await make_package(item)
    await add_movement(item, input_unit=None, package_id=package.id, applied_factor=Decimal(1200), quantity="1200")

    exc_info = await _fails_with(
        db_session,
        lambda: db_session.execute(delete(InventoryItemPackage).where(InventoryItemPackage.id == package.id)),
    )

    assert _constraint(exc_info) == "fk_stock_movements_package_id_inventory_item_packages"


async def test_entry_number_grows_in_insert_order(db_session, make_item, add_movement):
    """Inventory 02 · case 25."""
    item = await make_item()
    first = await add_movement(item)
    second = await add_movement(item, movement_type="purchase")
    await db_session.refresh(first, ["entry_number"])
    await db_session.refresh(second, ["entry_number"])

    assert first.entry_number < second.entry_number


async def test_category_with_items_cannot_be_deleted(db_session, make_item, category_a):
    """Inventory 02 · case 26."""
    await make_item()

    exc_info = await _fails_with(
        db_session,
        lambda: db_session.execute(delete(InventoryCategory).where(InventoryCategory.id == category_a.id)),
    )

    assert _constraint(exc_info) == "fk_inventory_items_category_id_inventory_categories"


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"kind": "other"}, "ck_inventory_items_kind_valid"),
        ({"correction_factor": Decimal("0.99")}, "ck_inventory_items_correction_factor_min"),
    ],
)
async def test_item_kind_and_correction_factor_checks(db_session, make_item, overrides, constraint):
    """Inventory 11 · case 14."""
    exc_info = await _fails_with(db_session, lambda: make_item(**overrides))
    assert _constraint(exc_info) == constraint


async def test_item_kind_and_correction_factor_defaults(db_session, make_item):
    """Inventory 11 · case 15: the database fills both columns."""
    item = await make_item()
    await db_session.refresh(item, ["kind", "correction_factor"])

    assert (item.kind, item.correction_factor) == ("raw", Decimal("1.00"))


async def test_a_semi_prepared_item_is_never_resale(db_session, make_item):
    """Inventory 24 · case 14."""
    exc_info = await _fails_with(db_session, lambda: make_item(name="Molho", kind="semi_prepared", is_resale=True))

    assert _constraint(exc_info) == "ck_inventory_items_resale_only_raw"
