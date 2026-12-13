"""The CMV of a cycle follows what its end closing required (Stock-Count 34 §6.4; §10, cases 15 to 24).

Arroz (group Secos) and Feijão (Grãos) count in the CMV; Óleo (Óleos) does not. Each item has the
same planned ledger: R$ 1,000.00 at day 0, a purchase of R$ 200.00 at day 3 and a loss of R$ 50.00
at day 5, so a cycle from day 1 to day 8 has a CMV of R$ 50.00 per item. The closings are measured at
the book (see `cycle_world.py`).
"""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from src.modules.inventory.database.model import InventoryGroup, InventoryItem
from src.modules.stock_count.database.model import StockCountClosingItem, StockCountItem
from tests.modules.stock_count.conftest import start_count
from tests.modules.stock_count.cycle_world import CMV_URL, close_at, cmv_of, measure_book, move_cut, put
from tests.modules.stock_count.test_closings_api import closing_rows
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import validate

pytestmark = pytest.mark.anyio

COST = "0.01"  # R$ per gram


async def set_cmv(db_session, company, flag: bool, *groups) -> None:
    stmt = update(InventoryGroup).where(InventoryGroup.company_id == company.id)
    if groups:
        stmt = stmt.where(InventoryGroup.id.in_([group.id for group in groups]))
    await db_session.execute(stmt.values(counts_in_cmv=flag).execution_options(synchronize_session=False))
    await db_session.flush()


async def plan_ledger(add_movement, item) -> None:
    for kind, value, n in (("initial_balance", "1000.00", 0), ("purchase", "200.00", 3), ("waste", "-50.00", 5)):
        await put(add_movement, item, kind, value, n, cost=COST)


@pytest.fixture
async def scope_world(make_item_group, make_item, make_category, add_movement, db_session, company_a):
    secos = await make_item_group(name="Secos")
    graos = await make_item_group(name="Grãos")
    oleos = await make_item_group(name="Óleos")
    category = await make_category(name="Mercearia seca")
    items = {}
    for name, group in (("Arroz", secos), ("Feijão", graos), ("Óleo", oleos)):
        items[name] = await make_item(name=name, group=group, category=category)
        await plan_ledger(add_movement, items[name])
    await set_cmv(db_session, company_a, False, oleos)
    return {"items": items, "secos": secos, "graos": graos, "oleos": oleos}


async def close_items(client, headers, db_session, items: dict, names: tuple[str, ...], n: int, *, exclude=()) -> dict:
    """A count of the items asked (a closing when it covers the CMV items), measured at the book, validated,
    its cut moved to day n."""
    execution, rows = await start_count(client, headers, [items[name] for name in names])
    await measure_book(client, headers, db_session, execution, rows, items, exclude=exclude)
    await submit(client, headers, execution)
    response = await validate(client, headers, execution)
    assert response.status_code == 200, response.text
    await move_cut(db_session, execution, n)
    return response.json()["data"]


async def detail_of(client, headers, closing: dict) -> dict:
    response = await client.get(f"{CMV_URL}/cycles/{closing['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def two_closings(client, as_admin, db_session, items) -> list[dict]:
    return [await close_at(client, as_admin, db_session, items, 1), await close_at(client, as_admin, db_session, items, 8)]


async def test_the_cycle_holds_only_the_items_the_closing_required(client, as_admin, db_session, scope_world):
    """Case 15."""
    first, second = await two_closings(client, as_admin, db_session, scope_world["items"])

    data = await cmv_of(client, as_admin, 1, 8)
    detail = await detail_of(client, as_admin, second)

    assert (data["total"], data["cycles"][0]["total"]) == ("100.00", "100.00")
    assert [(row["name"], row["cmv"]) for row in detail["items"]] == [("Arroz", "50.00"), ("Feijão", "50.00")]


async def test_the_parts_add_up_only_the_required_items(client, as_admin, db_session, scope_world):
    """Case 16."""
    await two_closings(client, as_admin, db_session, scope_world["items"])

    [cycle] = (await cmv_of(client, as_admin, 1, 8))["cycles"]

    assert Decimal(cycle["parts"]["losses"]) == Decimal("100.00")
    assert Decimal(cycle["parts"]["raw_counted"]) == 0
    assert (cycle["opening_value"], cycle["entries_value"], cycle["closing_value"]) == ("2000.00", "400.00", "2300.00")


async def test_unmarking_the_group_after_the_closing_changes_no_closed_cycle(
    client, as_admin, db_session, scope_world, company_a
):
    """Case 17 (L5)."""
    await two_closings(client, as_admin, db_session, scope_world["items"])
    before = await cmv_of(client, as_admin, 1, 8)

    await set_cmv(db_session, company_a, False, scope_world["secos"])

    assert await cmv_of(client, as_admin, 1, 8) == before


async def test_moving_an_item_to_another_group_changes_no_closed_cycle_and_the_next_closing_follows(
    client, as_admin, db_session, scope_world
):
    """Case 18 (L5)."""
    items = scope_world["items"]
    await two_closings(client, as_admin, db_session, items)
    before = await cmv_of(client, as_admin, 1, 8)

    await db_session.execute(
        update(InventoryItem).where(InventoryItem.id == items["Feijão"].id).values(group_id=scope_world["oleos"].id)
    )
    third = await close_at(client, as_admin, db_session, items, 15)

    assert (await cmv_of(client, as_admin, 1, 8)) == before
    assert set(await closing_rows(db_session, third)) == {str(items["Arroz"].id)}


async def test_an_item_the_end_closing_requires_and_the_start_did_not_enters_the_cycle(
    client, as_admin, db_session, scope_world, company_a
):
    """Case 19: the opening comes from the ledger at the start cut."""
    items = scope_world["items"]
    first = await close_at(client, as_admin, db_session, items, 1)
    await set_cmv(db_session, company_a, True, scope_world["oleos"])
    second = await close_at(client, as_admin, db_session, items, 8)

    detail = await detail_of(client, as_admin, second)

    assert first["id"] != second["id"]
    assert (await cmv_of(client, as_admin, 1, 8))["total"] == "150.00"
    oil = next(row for row in detail["items"] if row["name"] == "Óleo")
    assert (oil["opening_value"], oil["cmv"]) == ("1000.00", "50.00")


async def test_an_item_the_start_closing_required_and_the_end_did_not_leaves_the_cycle(
    client, as_admin, db_session, scope_world, company_a
):
    """Case 20."""
    items = scope_world["items"]
    await set_cmv(db_session, company_a, True, scope_world["oleos"])
    await close_at(client, as_admin, db_session, items, 1)
    await set_cmv(db_session, company_a, False, scope_world["oleos"])
    second = await close_at(client, as_admin, db_session, items, 8)

    detail = await detail_of(client, as_admin, second)

    assert (await cmv_of(client, as_admin, 1, 8))["total"] == "100.00"
    assert [row["name"] for row in detail["items"]] == ["Arroz", "Feijão"]


async def test_closings_written_before_the_option_keep_their_cycle_with_every_item(
    client, as_admin, db_session, scope_world, company_a
):
    """Case 21 (D3): rows for every countable item, as the closings of before the option have."""
    items = scope_world["items"]
    everything = ("Arroz", "Feijão", "Óleo")
    first = await close_items(client, as_admin, db_session, items, everything, 1)
    second = await close_items(client, as_admin, db_session, items, everything, 8)
    assert (await cmv_of(client, as_admin, 1, 8))["total"] == "100.00"  # Óleo counted, but not required

    for closing in (first, second):
        count_item = await db_session.scalar(
            select(StockCountItem).where(
                StockCountItem.execution_id == uuid.UUID(closing["id"]), StockCountItem.item_id == items["Óleo"].id
            )
        )
        db_session.add(
            StockCountClosingItem(
                company_id=company_a.id, closing_execution_id=uuid.UUID(closing["id"]), count_item_id=count_item.id,
                item_id=items["Óleo"].id, measured_by_execution_id=uuid.UUID(closing["id"]),
            )  # fmt: skip
        )
    await db_session.flush()

    assert (await cmv_of(client, as_admin, 1, 8))["total"] == "150.00"
    assert {row["name"] for row in (await detail_of(client, as_admin, second))["items"]} == {"Arroz", "Feijão", "Óleo"}


async def test_a_revision_of_an_item_outside_the_scope_does_not_show(
    client, as_admin, db_session, scope_world, add_movement
):
    """Case 22 (Q2A): a line written after the validation changes Arroz, not Óleo."""
    items = scope_world["items"]
    await two_closings(client, as_admin, db_session, items)
    await put(add_movement, items["Arroz"], "waste", "-30.00", 6, 13, cost=COST)
    await put(add_movement, items["Óleo"], "waste", "-30.00", 6, 13, cost=COST)

    [cycle] = (await cmv_of(client, as_admin, 1, 8))["cycles"]

    changed = [row for row in cycle["revisions"] if row["kind"] == "changed_since_validation"]
    assert [row["item"]["name"] for row in changed] == ["Arroz"]
    assert cycle["total"] == "130.00"  # Arroz 80 + Feijão 50; Óleo's R$ 80 stays out


async def test_an_incomplete_cycle_counts_the_missing_cmv_item(client, as_admin, db_session, scope_world):
    """Case 23."""
    items = scope_world["items"]
    await close_at(client, as_admin, db_session, items, 1)
    await close_at(client, as_admin, db_session, items, 8, exclude=("Feijão",))

    data = await cmv_of(client, as_admin, 1, 8)

    assert data["cycles"] == []
    assert [row["missing_items"] for row in data["incomplete"]] == [1]


async def test_the_cycle_of_another_company_does_not_enter_the_cmv(
    client, as_admin, as_admin_b, db_session, scope_world, add_movement, make_item_group, make_item, make_category, company_b
):
    """Case 24 (tenant isolation)."""
    group_b = await make_item_group(company_b, name="Secos B")
    category_b = await make_category(company_b, name="Seca B")
    rice_b = await make_item(company_b, group=group_b, category=category_b, name="Arroz B")
    await plan_ledger(add_movement, rice_b)
    await two_closings(client, as_admin, db_session, scope_world["items"])
    await close_at(client, as_admin_b, db_session, {"Arroz B": rice_b}, 1)
    await close_at(client, as_admin_b, db_session, {"Arroz B": rice_b}, 8)

    mine = await cmv_of(client, as_admin, 1, 8)
    theirs = await cmv_of(client, as_admin_b, 1, 8)

    assert (mine["total"], theirs["total"]) == ("100.00", "50.00")
