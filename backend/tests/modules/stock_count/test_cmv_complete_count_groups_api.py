"""The complete count by the item groups that count in the CMV, divided by group (Stock-Count 38 §4 and §6;
§10, cases 01 to 08). "Group" is the inventory item group; the frozen group of the execution is its own row."""

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.modules.stock_count.database.model import StockCountExecutionGroup
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, start_count, today
from tests.modules.stock_count.routine_helpers import ROUTINES_URL, create, routine_body
from tests.modules.stock_count.test_cmv_complete_count_api import (
    complete_count,
    pantry,  # noqa: F401
    preview_all,
    set_cmv,
    start_routine,
)

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


async def detail_of(client, headers, execution: dict) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def cards(data: dict) -> list[tuple[str, int]]:
    return [(group["name"], group["total"]) for group in sorted(data["groups"], key=lambda group: group["position"])]


@pytest.fixture
async def drinks(pantry, make_item_group, make_item, make_category):  # noqa: F811
    """A second marked group, "Bebidas", with one item, besides Secos (Arroz and Feijão)."""
    group = await make_item_group(name="Bebidas")
    category = await make_category(name="Líquidos")
    return await make_item(name="Suco", group=group, category=category)


async def test_a_complete_count_freezes_one_group_per_item_group_that_counts_in_the_cmv(client, as_admin, drinks):
    """Case 01: by name, the unmarked group (Limpeza) has no card."""
    created = (await complete_count(client, as_admin)).json()["data"]

    data = await detail_of(client, as_admin, created)

    assert cards(data) == [("Bebidas", 1), ("Secos", 2)]


async def test_the_frozen_group_keeps_the_item_group_and_no_count_group(client, as_admin, drinks, db_session):
    """Case 01: the source is the inventory group; the count group stays empty."""
    created = (await complete_count(client, as_admin)).json()["data"]

    rows = list(await db_session.scalars(select(StockCountExecutionGroup).where(StockCountExecutionGroup.execution_id == uuid.UUID(created["id"]))))

    assert {row.group_name for row in rows} == {"Bebidas", "Secos"}
    assert all(row.group_id is None and row.inventory_group_id is not None for row in rows)


async def test_the_items_of_a_card_are_the_items_of_its_group(client, as_admin, drinks):
    """Case 02."""
    created = (await complete_count(client, as_admin)).json()["data"]
    data = await detail_of(client, as_admin, created)
    secos = next(group for group in data["groups"] if group["name"] == "Secos")

    listed = await client.get(f"{EXECUTIONS_URL}/{created['id']}/items", params={"group_id": secos["id"]}, headers=as_admin)

    assert [row["item"]["name"] for row in listed.json()["data"]] == ["Arroz", "Feijão"]


async def test_the_preview_of_the_complete_count_lists_the_groups(client, as_admin, drinks):
    """Case 03."""
    preview = (await preview_all(client, as_admin)).json()["data"]

    assert [(group["name"], group["item_count"]) for group in preview["groups"]] == [("Bebidas", 1), ("Secos", 2)]
    assert preview["item_count"] == 3


async def test_the_all_items_routine_divides_by_the_same_groups(client, as_admin, admin_a, drinks):
    """Case 04."""
    routine = await create(client, as_admin, routine_body([], admin_a, all_items=True))

    started = await start_routine(client, as_admin, routine)

    assert cards(await detail_of(client, as_admin, started.json()["data"])) == [("Bebidas", 1), ("Secos", 2)]
    assert routine["id"] and ROUTINES_URL and today()


async def test_the_system_group_and_groups_without_countable_items(client, as_admin, drinks, make_item_group, make_item, make_category):
    """Case 05: Produção (system) is a card; a marked group with only an inactive item without balance is not."""
    production = await make_item_group(name="Produção", is_system=True)
    empty = await make_item_group(name="Vazio")
    category = await make_category(name="Produzidos")
    await make_item(name="Molho", group=production, category=category)
    await make_item(name="Lentilha", group=empty, category=category, is_active=False)

    created = (await complete_count(client, as_admin)).json()["data"]

    assert [name for name, _ in cards(await detail_of(client, as_admin, created))] == ["Bebidas", "Produção", "Secos"]


async def test_a_partial_count_by_items_stays_a_single_list(client, as_admin, drinks):
    """Case 06: only the complete count is divided by the item groups."""
    execution, _ = await start_count(client, as_admin, [drinks])

    assert (await detail_of(client, as_admin, execution))["groups"] == []


async def test_another_company_has_its_own_cards(client, as_admin, as_admin_b, drinks, make_item_group, make_item, make_category, company_b):
    """Case 07 (tenant isolation)."""
    group_b = await make_item_group(company_b, name="Secos B")
    category_b = await make_category(company_b, name="Seca B")
    await make_item(company_b, group=group_b, category=category_b, name="Arroz B")

    mine = (await complete_count(client, as_admin)).json()["data"]
    theirs = (await complete_count(client, as_admin_b)).json()["data"]

    assert [name for name, _ in cards(await detail_of(client, as_admin, mine))] == ["Bebidas", "Secos"]
    assert cards(await detail_of(client, as_admin_b, theirs)) == [("Secos B", 1)]


async def test_a_frozen_group_has_exactly_one_source(drinks, db_session, company_a, admin_a, make_execution):
    """Case 08: neither a count group nor an item group, or both, is refused by the database."""
    execution = await make_execution()
    for values in ({}, {"group_id": uuid.uuid4(), "inventory_group_id": uuid.uuid4()}):
        with pytest.raises(IntegrityError) as raised:
            async with db_session.begin_nested():
                db_session.add(
                    StockCountExecutionGroup(
                        company_id=company_a.id, execution_id=execution.id, group_name="X", position=0, **values
                    )
                )
                await db_session.flush()
        assert "one_source" in str(raised.value)
