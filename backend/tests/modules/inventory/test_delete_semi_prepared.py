"""delete_semi_prepared, the deletion of the item of a sub-recipe nobody used (Inventory 69 §10)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import (
    InventoryGroupCategory,
    InventoryItem,
    StockLot,
    StockMovement,
)
from src.modules.inventory.public import (
    InventoryContractError,
    SemiPreparedInUseError,
    SemiPreparedRequest,
    Unit,
    create_semi_prepared,
    delete_semi_prepared,
)
from src.modules.stock_count.database.model import StockCountItem
from tests.modules.stock_count.conftest import make_execution, make_group  # noqa: F401

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a):
    from src.modules.auth.public import CompanyRole, SecurityContext

    user = admin_a[0]
    return SecurityContext(user_id=user.id, company_id=company_a.id, role=CompanyRole.ADMIN, name=user.name)


@pytest.fixture
async def sauce(make_item) -> InventoryItem:
    return await make_item(name="Molho Pomodoro", kind="semi_prepared")


async def _count(session, model, column, value) -> int:
    return await session.scalar(select(func.count()).select_from(model).where(column == value))


async def _exists(session, item) -> bool:
    return await _count(session, InventoryItem, InventoryItem.id, item.id) == 1


async def _refused(session, ctx, item) -> None:
    with pytest.raises(SemiPreparedInUseError):
        await delete_semi_prepared(session, ctx, item.id)
    # The session is still usable and nothing went away
    assert await _exists(session, item)


async def test_a_lot_keeps_the_item(db_session, ctx, sauce, make_lot):
    """Inventory 69 · case 03: the database deletes lots in cascade, so the ledger type refuses."""
    await make_lot(sauce, code="OP-2026-900", quantity=4000)

    await _refused(db_session, ctx, sauce)

    assert await _count(db_session, StockLot, StockLot.item_id, sauce.id) == 1
    [movement] = (await db_session.scalars(select(StockMovement).where(StockMovement.item_id == sauce.id))).all()
    assert movement.balance_after == Decimal(4000)


async def test_without_any_line(db_session, ctx, sauce, company_a, audit_rows):
    """Inventory 69 · case 01."""
    await delete_semi_prepared(db_session, ctx, sauce.id)

    assert not await _exists(db_session, sauce)
    [entry] = [row for row in await audit_rows(company_a) if row.entity_type == "item"]
    assert (entry.action, entry.entity_type, entry.entity_name) == ("delete", "item", "Molho Pomodoro")
    assert entry.changes["name"] == {"from": "Molho Pomodoro", "to": None}


@pytest.mark.parametrize("reversed_balance", [False, True])
async def test_only_an_initial_balance(
    db_session, ctx, sauce, add_movement, company_a, audit_rows, reversed_balance
):
    """Inventory 69 · case 02: the balance goes with the item and stays in the snapshot."""
    first = await add_movement(sauce, quantity="4000")
    if reversed_balance:
        await add_movement(
            sauce, movement_type="reversal", reversal_of_id=first.id, quantity="-4000", input_quantity=Decimal("4000")
        )

    await delete_semi_prepared(db_session, ctx, sauce.id)

    assert not await _exists(db_session, sauce)
    assert await _count(db_session, StockMovement, StockMovement.item_id, sauce.id) == 0
    [entry] = [row for row in await audit_rows(company_a) if row.entity_type == "item"]
    kept = [line["movement_type"] for line in entry.changes["movements"]["from"]]
    assert sorted(kept) == (["initial_balance", "reversal"] if reversed_balance else ["initial_balance"])


@pytest.mark.parametrize(
    "line",
    [
        {"movement_type": "waste", "quantity": "-100", "reason": "Perda"},
        {"movement_type": "stock_adjustment", "quantity": "-100", "reason": "Ajuste"},
        {"movement_type": "label_use", "quantity": "-100"},
        {
            "movement_type": "cost_adjustment",
            "quantity": "0",
            "input_quantity": Decimal(0),
            "total_value": Decimal("40.00"),
            "unit_cost": Decimal("0.02"),
            "average_cost_after": Decimal("0.02"),
            "reason": "Custo informado",
        },
    ],
    ids=["waste", "adjustment", "label", "cost"],
)
async def test_any_other_line_keeps_the_item(db_session, ctx, sauce, add_movement, line):
    """Inventory 69 · case 04."""
    await add_movement(sauce, quantity="4000")
    await add_movement(sauce, **line)

    await _refused(db_session, ctx, sauce)

    assert await _count(db_session, StockMovement, StockMovement.item_id, sauce.id) == 2


async def test_an_item_in_a_count_group(db_session, ctx, sauce, make_group, company_a, audit_rows):  # noqa: F811
    """Inventory 69 · case 05: never counted; the foreign key of the group refuses."""
    await make_group("Molhos", items=[sauce])

    await _refused(db_session, ctx, sauce)

    assert await audit_rows(company_a) == []


async def test_an_item_counted_in_an_open_count(db_session, ctx, sauce, make_execution):  # noqa: F811
    """Inventory 69 · case 06."""
    execution = await make_execution()
    db_session.add(
        StockCountItem(
            company_id=sauce.company_id,
            execution_id=execution.id,
            item_id=sauce.id,
            position=0,
            item_name=sauce.name,
            category_name="Molhos",
            kind=sauce.kind,
            base_unit=sauce.base_unit,
            unit=sauce.unit,
        )
    )
    await db_session.flush()

    await _refused(db_session, ctx, sauce)


async def test_a_bought_item_and_another_company(db_session, ctx, make_item, company_b, make_category):
    """Inventory 69 · case 07."""
    raw = await make_item(name="Tomate")
    foreign = await make_item(
        company_b, await make_category(company_b, name="Molhos"), name="Molho B", kind="semi_prepared"
    )

    for item in (raw, foreign):
        with pytest.raises(InventoryContractError) as refused:
            await delete_semi_prepared(db_session, ctx, item.id)
        assert not isinstance(refused.value, SemiPreparedInUseError)
        assert await _exists(db_session, item)


def _request(name: str) -> SemiPreparedRequest:
    return SemiPreparedRequest(
        name=name,
        unit=Unit.KG,
        min_stock=Decimal(1),
        max_stock=Decimal(10),
        initial_quantity=Decimal(0),
        unit_cost=None,
        category_name="Molhos da Casa",
    )


async def test_the_category_leaves_the_system_group_with_its_last_item(
    db_session, ctx, company_a, audit_rows
):
    """Inventory 69 · case 08."""
    first = await create_semi_prepared(db_session, ctx, _request("Molho Um"))
    second = await create_semi_prepared(db_session, ctx, _request("Molho Dois"))
    links = select(func.count()).select_from(InventoryGroupCategory).where(
        InventoryGroupCategory.company_id == company_a.id
    )
    linked = await db_session.scalar(links)

    await delete_semi_prepared(db_session, ctx, first.id)
    assert await db_session.scalar(links) == linked

    await delete_semi_prepared(db_session, ctx, second.id)
    assert await db_session.scalar(links) == linked - 1
    # One transaction, so the same created_at: find it by what it says
    unlinked = [
        entry
        for entry in await audit_rows(company_a)
        if entry.entity_type == "group" and entry.changes.get("category", {}).get("to", "") is None
    ]
    assert [entry.changes for entry in unlinked] == [{"category": {"from": "Molhos da Casa", "to": None}}]


async def test_nothing_is_committed(db_session, ctx, sauce, add_movement, company_a, audit_rows):
    """Inventory 69 · case 09."""
    await add_movement(sauce, quantity="4000")

    async with db_session.begin_nested() as savepoint:
        await delete_semi_prepared(db_session, ctx, sauce.id)
        await savepoint.rollback()

    assert await _exists(db_session, sauce)
    assert await _count(db_session, StockMovement, StockMovement.item_id, sauce.id) == 1
    assert await audit_rows(company_a) == []
