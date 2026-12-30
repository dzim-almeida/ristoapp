"""Public contract of the inventory module, used by the recipes module (Inventory 12 §6)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryCategory, InventoryItem, StockMovement
from src.modules.inventory.public import (
    BaseUnit,
    InventoryContractError,
    ItemKind,
    SemiPreparedNameTakenError,
    SemiPreparedRequest,
    StockLevel,
    Unit,
    create_semi_prepared,
    get_stock_items,
    rename_semi_prepared,
    search_item_ids,
    set_semi_prepared_status,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def no_commit(db_session, monkeypatch):
    """The contract never commits: the caller's use case owns the transaction."""

    async def refuse() -> None:
        raise AssertionError("the inventory contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


def _request(name: str = "Molho Pomodoro", **fields) -> SemiPreparedRequest:
    values = {
        "name": name,
        "unit": Unit.KG,
        "min_stock": Decimal(2),
        "max_stock": Decimal(10),
        "initial_quantity": Decimal(0),
        "unit_cost": None,
        "category_name": "Bases",  # the sub-recipe's category (Tech-spec 20)
    }
    return SemiPreparedRequest(**(values | fields))


async def _category(db_session, company) -> InventoryCategory | None:
    return await db_session.scalar(
        select(InventoryCategory).where(
            InventoryCategory.company_id == company.id, InventoryCategory.name == "Bases"
        )
    )


async def _lines(db_session, item_id) -> list[StockMovement]:
    rows = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == item_id).order_by(StockMovement.entry_number)
    )
    return list(rows)


async def test_get_stock_items_returns_only_the_company_items(
    db_session, ctx, company_b, make_item, make_category, add_balance
):
    """Inventory 12 · case 01."""
    with_stock = await make_item(name="Tomate Pelati", correction_factor=Decimal("1.15"))
    await add_balance(with_stock, 2000, Decimal("0.0125"))
    empty = await make_item(name="Manjericão", kind="semi_prepared", min_stock=Decimal(0))
    other = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Tomate Pelati")

    items = await get_stock_items(db_session, ctx, [with_stock.id, empty.id, other.id, uuid.uuid4()])

    assert set(items) == {with_stock.id, empty.id}
    tomato = items[with_stock.id]
    assert (tomato.name, tomato.kind, tomato.unit, tomato.base_unit, tomato.is_active) == (
        "Tomate Pelati",
        ItemKind.RAW,
        Unit.KG,
        BaseUnit.G,
        True,
    )
    assert (tomato.balance, tomato.average_cost, tomato.correction_factor) == (
        Decimal(2000),
        Decimal("0.0125"),
        Decimal("1.15"),
    )
    assert tomato.stock_level is StockLevel.CRITICAL
    basil = items[empty.id]
    assert (basil.kind, basil.balance, basil.average_cost, basil.correction_factor) == (
        ItemKind.SEMI_PREPARED,
        Decimal(0),
        None,
        Decimal("1.00"),
    )


async def test_get_stock_items_without_ids_returns_nothing(db_session, ctx):
    assert await get_stock_items(db_session, ctx, []) == {}


async def test_create_semi_prepared_without_initial_stock(db_session, ctx, company_a, audit_rows, no_commit):
    """Inventory 12 · case 02."""
    info = await create_semi_prepared(db_session, ctx, _request())

    item = await db_session.get(InventoryItem, info.id)
    category = await _category(db_session, company_a)
    assert category is not None and category.is_active
    assert (item.kind, item.base_unit, item.unit, item.min_stock, item.max_stock, item.correction_factor) == (
        "semi_prepared",
        "g",
        "kg",
        Decimal(2000),
        Decimal(10000),
        Decimal("1.00"),
    )
    assert (item.category_id, item.sku, item.description, item.normalized_name) == (
        category.id,
        None,
        None,
        "molho pomodoro",
    )
    assert (info.kind, info.balance, info.average_cost, info.stock_level) == (
        ItemKind.SEMI_PREPARED,
        Decimal(0),
        None,
        StockLevel.OUT_OF_STOCK,
    )
    # now() ties inside the test transaction: compare without order
    # Inventory 47: the system group is created and the item's category ("Bases", Tech-spec 20) linked to it
    assert sorted((row.entity_type, row.action, row.entity_name) for row in await audit_rows(company_a)) == [
        ("category", "create", "Bases"),
        ("group", "create", "Produção"),
        ("group", "update", "Produção"),
        ("item", "create", "Molho Pomodoro"),
    ]
    assert await _lines(db_session, item.id) == []
    assert db_session.in_transaction()


async def test_create_semi_prepared_with_initial_stock(db_session, ctx, no_commit):
    """Inventory 12 · case 03: 5 kg at the theoretical cost of R$ 0.01236/g."""
    info = await create_semi_prepared(
        db_session, ctx, _request(initial_quantity=Decimal(5), unit_cost=Decimal("0.01236"))
    )

    [line] = await _lines(db_session, info.id)
    assert (line.movement_type, line.input_quantity, line.input_unit, line.quantity) == (
        "initial_balance",
        Decimal("5.000"),
        "kg",
        Decimal(5000),
    )
    assert (line.total_value, line.average_cost_after, line.package_id) == (Decimal("61.80"), Decimal("0.01236"), None)
    assert (info.balance, info.average_cost, info.stock_level) == (
        Decimal(5000),
        Decimal("0.01236"),
        StockLevel.IDEAL,
    )


async def test_semi_prepared_category_is_reused_and_reactivated(db_session, ctx, company_a, audit_rows, no_commit):
    """Inventory 12 · case 04."""
    first = await create_semi_prepared(db_session, ctx, _request())
    second = await create_semi_prepared(db_session, ctx, _request("Massa fresca"))
    category = await _category(db_session, company_a)
    category.is_active = False
    await db_session.flush()

    third = await create_semi_prepared(db_session, ctx, _request("Caldo de legumes"))

    items = [await db_session.get(InventoryItem, info.id) for info in (first, second, third)]
    assert {item.category_id for item in items} == {category.id}
    await db_session.refresh(category)
    assert category.is_active
    category_audit = [row.action for row in await audit_rows(company_a) if row.entity_type == "category"]
    assert sorted(category_audit) == ["create", "reactivate"]


@pytest.mark.parametrize(
    ("existing", "is_active", "inactive"),
    [
        ("Molho Pomodoro", True, False),
        ("Molho Pomodoro", False, True),
        ("molho  pomodoro", True, False),
    ],
)
async def test_create_semi_prepared_with_a_taken_name(db_session, ctx, make_item, existing, is_active, inactive):
    """Inventory 12 · case 05."""
    await make_item(name=existing, is_active=is_active)

    with pytest.raises(SemiPreparedNameTakenError) as raised:
        await create_semi_prepared(db_session, ctx, _request("Molho Pomodoro"))

    assert raised.value.inactive is inactive


@pytest.mark.parametrize(("unit", "base"), [(Unit.L, "ml"), (Unit.UN, "un")])
async def test_create_semi_prepared_in_liters_and_units(db_session, ctx, unit, base):
    """Inventory 12 · case 06."""
    info = await create_semi_prepared(db_session, ctx, _request(unit=unit))

    assert info.base_unit == BaseUnit(base)


@pytest.mark.parametrize(
    "fields",
    [
        {"unit": Unit.G},
        {"unit": Unit.ML},
        {"min_stock": Decimal(10), "max_stock": Decimal(10)},
        {"min_stock": Decimal(-1)},
        # Inventory 68 · case 03: a limit alone is checked too
        {"min_stock": Decimal(-1), "max_stock": None},
        {"min_stock": None, "max_stock": Decimal(0)},
        {"initial_quantity": Decimal(-1)},
        {"initial_quantity": Decimal(1), "unit_cost": None},
        {"initial_quantity": Decimal(1), "unit_cost": Decimal("-0.01")},
    ],
)
async def test_create_semi_prepared_refuses_an_invalid_request(db_session, ctx, fields):
    """Inventory 12 · case 06 (unit g) and §6.3 step 1."""
    with pytest.raises(InventoryContractError):
        await create_semi_prepared(db_session, ctx, _request(**fields))


async def test_create_semi_prepared_without_limits(client, as_admin, db_session, ctx, no_commit):
    """Inventory 68 · case 01."""
    info = await create_semi_prepared(db_session, ctx, _request(min_stock=None, max_stock=None))

    item = await db_session.get(InventoryItem, info.id)
    assert (item.min_stock, item.max_stock) == (None, None)
    assert (info.min_stock, info.max_stock) == (None, None)
    summary = await client.get("/api/v1/inventory/items/summary", headers=as_admin)
    assert summary.json()["data"]["pending_limits"] == 1


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"min_stock": Decimal("1.5"), "max_stock": None}, (Decimal(1500), None)),
        ({"min_stock": None, "max_stock": Decimal("4.25")}, (None, Decimal(4250))),
    ],
)
async def test_create_semi_prepared_with_one_limit(db_session, ctx, fields, expected):
    """Inventory 68 · case 02: the informed one in the base unit, the other to be defined."""
    info = await create_semi_prepared(db_session, ctx, _request(**fields))

    item = await db_session.get(InventoryItem, info.id)
    assert (item.min_stock, item.max_stock) == expected


async def test_limits_left_for_later_are_defined_in_the_stock(client, as_admin, db_session, ctx):
    """Inventory 68 · case 05."""
    info = await create_semi_prepared(db_session, ctx, _request(min_stock=None, max_stock=None))

    response = await client.patch(
        f"/api/v1/inventory/items/{info.id}", json={"min_stock": "2.000", "max_stock": "9.000"}, headers=as_admin
    )

    assert response.status_code == 200, response.text
    item = await db_session.get(InventoryItem, info.id)
    await db_session.refresh(item)
    assert (item.min_stock, item.max_stock) == (Decimal(2000), Decimal(9000))


async def test_rename_semi_prepared(db_session, ctx, company_a, make_item, audit_rows, no_commit):
    """Inventory 12 · case 07."""
    info = await create_semi_prepared(db_session, ctx, _request())
    await make_item(name="Tomate Pelati")
    raw = await make_item(name="Cebola")

    await rename_semi_prepared(db_session, ctx, info.id, "Molho Pomodoro Rústico")

    item = await db_session.get(InventoryItem, info.id)
    assert (item.name, item.normalized_name) == ("Molho Pomodoro Rústico", "molho pomodoro rustico")
    update = [row for row in await audit_rows(company_a) if row.action == "update" and row.entity_type == "item"]
    assert [(row.entity_name, row.changes) for row in update] == [
        ("Molho Pomodoro Rústico", {"name": {"from": "Molho Pomodoro", "to": "Molho Pomodoro Rústico"}})
    ]
    with pytest.raises(SemiPreparedNameTakenError):
        await rename_semi_prepared(db_session, ctx, info.id, "Tomate Pelati")
    with pytest.raises(InventoryContractError):
        await rename_semi_prepared(db_session, ctx, raw.id, "Cebola roxa")


async def test_rename_semi_prepared_to_the_same_name_does_nothing(db_session, ctx, company_a, audit_rows):
    info = await create_semi_prepared(db_session, ctx, _request())

    await rename_semi_prepared(db_session, ctx, info.id, "Molho Pomodoro")

    assert [row.action for row in await audit_rows(company_a) if row.entity_type == "item"] == ["create"]


async def test_set_semi_prepared_status(db_session, ctx, company_a, audit_rows, no_commit):
    """Inventory 12 · case 08."""
    info = await create_semi_prepared(db_session, ctx, _request())

    await set_semi_prepared_status(db_session, ctx, info.id, is_active=False)
    await set_semi_prepared_status(db_session, ctx, info.id, is_active=False)
    item = await db_session.get(InventoryItem, info.id)
    assert item.is_active is False
    await set_semi_prepared_status(db_session, ctx, info.id, is_active=True)

    assert item.is_active is True
    item_audit = [
        (row.action, row.changes) for row in await audit_rows(company_a) if row.action != "create" and row.entity_type == "item"
    ]
    assert sorted(item_audit, key=lambda entry: entry[0]) == [
        ("deactivate", {"is_active": {"from": True, "to": False}}),
        ("reactivate", {"is_active": {"from": False, "to": True}}),
    ]


async def test_contract_refuses_an_item_of_another_company(
    db_session, ctx, company_b, make_item, make_category
):
    """Inventory 12 · case 09."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"), kind="semi_prepared")

    with pytest.raises(InventoryContractError):
        await rename_semi_prepared(db_session, ctx, other.id, "Outro nome")
    with pytest.raises(InventoryContractError):
        await set_semi_prepared_status(db_session, ctx, other.id, is_active=False)
    with pytest.raises(InventoryContractError):
        await set_semi_prepared_status(db_session, ctx, uuid.uuid4(), is_active=False)


async def test_set_status_refuses_a_raw_item(db_session, ctx, make_item):
    raw = await make_item(name="Cebola")

    with pytest.raises(InventoryContractError):
        await set_semi_prepared_status(db_session, ctx, raw.id, is_active=False)


async def test_create_semi_prepared_with_zero_cost(db_session, ctx):
    """Inventory 12 · case 10."""
    info = await create_semi_prepared(db_session, ctx, _request(initial_quantity=Decimal(5), unit_cost=Decimal(0)))

    [line] = await _lines(db_session, info.id)
    assert (line.total_value, line.average_cost_after) == (Decimal("0.00"), Decimal(0))
    assert info.average_cost == Decimal(0)


# --- search_item_ids (Revision 1) -------------------------------------------------------------


@pytest.mark.parametrize("search", ["tomate", "TOMATE"])
async def test_search_item_ids_by_normalized_name(
    db_session, ctx, company_b, make_item, make_category, search
):
    """Inventory 12 · case 19."""
    pelati = await make_item(name="Tomate Pelati")
    cherry = await make_item(name="Tomate Cereja", is_active=False)
    await make_item(name="Cebola")
    await make_item(company_b, await make_category(company_b, name="Secos B"), name="Tomate Seco")

    assert await search_item_ids(db_session, ctx, search) == {pelati.id, cherry.id}


async def test_search_item_ids_edge_cases(db_session, ctx, make_item, monkeypatch):
    """Inventory 12 · case 20."""
    await make_item(name="Tomate Pelati")
    await make_item(name="Tomate Cereja")

    assert await search_item_ids(db_session, ctx, "%") == set()
    assert len(await search_item_ids(db_session, ctx, "tomate", limit=1)) == 1

    async def no_query(*args, **kwargs):
        raise AssertionError("an empty search must not query the database")

    monkeypatch.setattr(db_session, "execute", no_query)
    monkeypatch.setattr(db_session, "scalars", no_query)
    assert await search_item_ids(db_session, ctx, "   ") == set()
