"""Complete count by the item groups that count in the CMV (Stock-Count 35 §4 and §6; §10, cases 01 to 12).

"Group" here is the inventory item group (Inventory 50), not the stock count group.
"""

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import InventoryGroup
from src.modules.stock_count.database.model import StockCountExecution, StockCountItem
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, today
from tests.modules.stock_count.routine_helpers import ROUTINES_URL, create, routine_body

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"
NO_CMV_MESSAGE = (
    'Nenhum grupo conta no CMV. Marque "Conta no CMV" em ao menos um grupo de insumos para fazer a contagem completa.'
)


async def set_cmv(db_session, company, flag: bool, *groups) -> None:
    """Mark or unmark the given groups of the company, or all of them without arguments."""
    stmt = update(InventoryGroup).where(InventoryGroup.company_id == company.id)
    if groups:
        stmt = stmt.where(InventoryGroup.id.in_([group.id for group in groups]))
    await db_session.execute(stmt.values(counts_in_cmv=flag).execution_options(synchronize_session=False))
    await db_session.flush()


async def frozen_names(db_session, execution: dict) -> list[str]:
    stmt = (
        select(StockCountItem.item_name)
        .where(StockCountItem.execution_id == execution["id"])
        .order_by(StockCountItem.position)
    )
    return list(await db_session.scalars(stmt))


async def complete_count(client, headers, **extra):
    return await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "start": True, **extra}, headers=headers)


async def preview_all(client, headers):
    return await client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "all"}, headers=headers)


async def start_routine(client, headers, routine: dict):
    return await client.post(
        f"{ROUTINES_URL}/{routine['id']}/occurrences", json={"scheduled_for": today().isoformat()}, headers=headers
    )


@pytest.fixture
async def pantry(make_item_group, make_item, make_category, add_balance, db_session, company_a):
    """Group "Secos" (marked) with Arroz and Feijão; group "Limpeza" (unmarked) with Detergente."""
    secos = await make_item_group(name="Secos")
    limpeza = await make_item_group(name="Limpeza")
    grains = await make_category(name="Grãos")
    cleaning = await make_category(name="Produtos de limpeza")
    rice = await make_item(name="Arroz", group=secos, category=grains)
    beans = await make_item(name="Feijão", group=secos, category=grains)
    soap = await make_item(name="Detergente", group=limpeza, category=cleaning)
    await set_cmv(db_session, company_a, False, limpeza)
    return {"secos": secos, "limpeza": limpeza, "grains": grains, "cleaning": cleaning,
            "rice": rice, "beans": beans, "soap": soap}  # fmt: skip


async def test_preview_counts_only_the_cmv_items(client, as_admin, pantry):
    """Case 01."""
    response = await preview_all(client, as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["item_count"] == 2


async def test_creating_freezes_the_cmv_items_in_category_and_name_order(client, as_admin, pantry, db_session):
    """Case 02."""
    response = await complete_count(client, as_admin)

    assert response.status_code == 201, response.text
    assert await frozen_names(db_session, response.json()["data"]) == ["Arroz", "Feijão"]


async def test_an_inactive_item_with_balance_in_a_marked_group_enters(
    client, as_admin, pantry, make_item, add_balance, db_session
):
    """Case 03."""
    stopped = await make_item(name="Fubá", group=pantry["secos"], category=pantry["grains"], is_active=False)
    await add_balance(stopped, 1000)

    response = await complete_count(client, as_admin)

    assert await frozen_names(db_session, response.json()["data"]) == ["Arroz", "Feijão", "Fubá"]


async def test_an_inactive_item_with_balance_in_an_unmarked_group_stays_out(
    client, as_admin, pantry, make_item, add_balance, db_session
):
    """Case 04."""
    stopped = await make_item(name="Sabão", group=pantry["limpeza"], category=pantry["cleaning"], is_active=False)
    await add_balance(stopped, 1000)

    response = await complete_count(client, as_admin)

    assert await frozen_names(db_session, response.json()["data"]) == ["Arroz", "Feijão"]


async def test_an_inactive_item_without_balance_in_a_marked_group_stays_out(
    client, as_admin, pantry, make_item, db_session
):
    """Case 05."""
    await make_item(name="Lentilha", group=pantry["secos"], category=pantry["grains"], is_active=False)

    response = await complete_count(client, as_admin)

    assert await frozen_names(db_session, response.json()["data"]) == ["Arroz", "Feijão"]


async def test_with_every_group_marked_the_composition_is_the_same_as_before(
    client, as_admin, pantry, make_item, add_balance, db_session, company_a
):
    """Case 06 (L1: nothing changes until the admin unmarks a group)."""
    await set_cmv(db_session, company_a, True)
    stopped = await make_item(name="Sabão", group=pantry["limpeza"], category=pantry["cleaning"], is_active=False)
    await add_balance(stopped, 1000)

    preview = (await preview_all(client, as_admin)).json()["data"]
    response = await complete_count(client, as_admin)

    assert preview["item_count"] == 4
    assert await frozen_names(db_session, response.json()["data"]) == ["Arroz", "Feijão", "Detergente", "Sabão"]


async def test_the_all_items_routine_holds_the_same_items(client, as_admin, admin_a, pantry, db_session):
    """Case 07."""
    routine = await create(client, as_admin, routine_body([], admin_a, all_items=True))

    started = await start_routine(client, as_admin, routine)

    assert started.status_code == 201, started.text
    assert await frozen_names(db_session, started.json()["data"]) == ["Arroz", "Feijão"]


async def test_no_marked_group_refuses_the_complete_count_and_writes_nothing(
    client, as_admin, pantry, db_session, company_a
):
    """Case 08 (L3)."""
    await set_cmv(db_session, company_a, False)

    preview = await preview_all(client, as_admin)
    created = await complete_count(client, as_admin)
    draft = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all"}, headers=as_admin)

    for response in (preview, created, draft):
        assert response.status_code == 422
        assert error(response)["code"] == "COUNT_NO_CMV_GROUPS"
        assert error(response)["message"] == NO_CMV_MESSAGE
    assert await db_session.scalar(select(func.count()).select_from(StockCountExecution)) == 0


async def test_no_marked_group_refuses_the_routine_occurrence_and_writes_nothing(
    client, as_admin, admin_a, pantry, db_session, company_a
):
    """Case 09."""
    routine = await create(client, as_admin, routine_body([], admin_a, all_items=True))
    await set_cmv(db_session, company_a, False)

    started = await start_routine(client, as_admin, routine)

    assert started.status_code == 422
    assert error(started)["code"] == "COUNT_NO_CMV_GROUPS"
    assert await db_session.scalar(select(func.count()).select_from(StockCountExecution)) == 0


async def test_the_routine_preview_shows_zero_without_a_marked_group(
    client, as_admin, pantry, db_session, company_a
):
    """Case 10 (D4)."""
    await set_cmv(db_session, company_a, False)

    response = await client.post(
        f"{ROUTINES_URL}/preview", json={"frequency": "daily", "all_items": True}, headers=as_admin
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["unique_item_count"] == 0


async def test_an_open_count_keeps_its_items_when_a_group_is_unmarked(
    client, as_admin, pantry, make_item_group, make_item, db_session, company_a
):
    """Case 11 (frozen composition, decision 23; L5)."""
    graos = await make_item_group(name="Grãos")
    await make_item(name="Lentilha", group=graos, category=pantry["grains"])
    execution = (await complete_count(client, as_admin)).json()["data"]
    assert await frozen_names(db_session, execution) == ["Arroz", "Feijão", "Lentilha"]

    await set_cmv(db_session, company_a, False, graos)  # the admin unmarks "Grãos"

    assert await frozen_names(db_session, execution) == ["Arroz", "Feijão", "Lentilha"]
    listed = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", params={"page_size": 100}, headers=as_admin)
    assert [row["item"]["name"] for row in listed.json()["data"]] == ["Arroz", "Feijão", "Lentilha"]
    assert (await preview_all(client, as_admin)).json()["data"]["item_count"] == 2  # a new count is already smaller


async def test_another_company_does_not_enter_the_complete_count(
    client, as_admin, as_admin_b, pantry, make_item_group, make_item, make_category, company_b, db_session
):
    """Case 12 (tenant isolation)."""
    group_b = await make_item_group(company_b, name="Secos B")
    category_b = await make_category(company_b, name="Grãos B")
    await make_item(company_b, group=group_b, category=category_b, name="Arroz B")

    mine = await complete_count(client, as_admin)
    theirs = await complete_count(client, as_admin_b)

    assert await frozen_names(db_session, mine.json()["data"]) == ["Arroz", "Feijão"]
    assert await frozen_names(db_session, theirs.json()["data"]) == ["Arroz B"]
