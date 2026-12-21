"""Routines of all items (Stock-Count 25 §10)."""

import pytest
from sqlalchemy import event, func, select

from src.modules.stock_count.database.model import StockCountExecution, StockCountItem, StockCountRoutineGroup
from src.modules.stock_count.services import composition
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, today
from tests.modules.stock_count.routine_helpers import ROUTINES_URL, create, routine_body

pytestmark = pytest.mark.anyio


def all_body(responsible, **extra) -> dict:
    return routine_body([], responsible, all_items=True) | extra


async def start(client, headers, routine: dict):
    return await client.post(
        f"{ROUTINES_URL}/{routine['id']}/occurrences", json={"scheduled_for": today().isoformat()}, headers=headers
    )


async def names(db_session, execution: dict) -> list[str]:
    stmt = select(StockCountItem.item_name).where(StockCountItem.execution_id == execution["id"]).order_by(StockCountItem.position)
    return list(await db_session.scalars(stmt))


@pytest.fixture
async def pantry(make_item, add_balance):
    items = [await make_item(name=name) for name in ("Arroz", "Feijão")]
    stopped = await make_item(name="Parado com saldo", is_active=False)
    await add_balance(stopped, 1000)
    gone = await make_item(name="Parado sem saldo", is_active=False)
    await add_balance(gone, 1000)
    return {"items": items, "stopped": stopped, "gone": gone}


@pytest.fixture
async def emptied(pantry, add_movement):
    await add_movement(pantry["gone"], movement_type="stock_adjustment", reason="Contagem", quantity="-1000")
    return pantry


async def test_creating(client, as_admin, admin_a, make_group):
    """Case 01."""
    group = await make_group("Secos")

    data = await create(client, as_admin, all_body(admin_a))
    without_key = await client.post(
        ROUTINES_URL, json={k: v for k, v in all_body(admin_a, name="Outra").items() if k != "group_ids"}, headers=as_admin
    )
    both = await client.post(ROUTINES_URL, json=all_body(admin_a, name="Ambas", group_ids=[str(group.id)]), headers=as_admin)
    neither = await client.post(ROUTINES_URL, json=routine_body([], admin_a, name="Nenhuma"), headers=as_admin)

    assert (data["all_items"], data["groups"]) == (True, [])
    assert without_key.status_code == 201
    assert [(r.status_code, error(r)["code"]) for r in (both, neither)] == [(422, "VALIDATION_ERROR")] * 2


async def test_starting(client, as_admin, admin_a, emptied, make_item, make_category, db_session):
    """Case 02: computed at the start; an item registered after the routine enters by itself."""
    routine = await create(client, as_admin, all_body(admin_a))
    assert routine["unique_item_count"] == 3
    await make_item(name="Açaí")

    started = await start(client, as_admin, routine)

    assert started.status_code == 201, started.text
    execution = started.json()["data"]
    assert await names(db_session, execution) == ["Açaí", "Arroz", "Feijão", "Parado com saldo"]
    listed = await client.get(f"{STOCK_COUNT_URL}/executions/{execution['id']}/items", headers=as_admin)
    # Stock-Count 38: the complete count is divided by the item groups; every item here is in "Mercearia"
    assert all([group["name"] for group in row["groups"]] == ["Mercearia"] for row in listed.json()["data"])


async def test_too_many_items(client, as_admin, admin_a, pantry, db_session, monkeypatch):
    """Case 03."""
    monkeypatch.setattr(composition, "EXECUTION_ITEMS_MAX", 3)
    routine = await create(client, as_admin, all_body(admin_a))

    response = await start(client, as_admin, routine)

    assert (response.status_code, error(response)["code"]) == (422, "COUNT_TOO_MANY_ITEMS")
    assert await db_session.scalar(select(func.count()).select_from(StockCountExecution)) == 0


async def test_exactly_the_limit(client, as_admin, admin_a, emptied, monkeypatch):
    monkeypatch.setattr(composition, "EXECUTION_ITEMS_MAX", 3)
    routine = await create(client, as_admin, all_body(admin_a))

    assert (await start(client, as_admin, routine)).status_code == 201


async def test_changing(client, as_admin, admin_a, make_group, db_session):
    """Case 04."""
    group = await make_group("Secos")
    routine = await create(client, as_admin, routine_body([group], admin_a))
    url = f"{ROUTINES_URL}/{routine['id']}"

    to_all = await client.patch(url, json={"all_items": True}, headers=as_admin)
    links = await db_session.scalar(select(func.count()).select_from(StockCountRoutineGroup))
    other_field = await client.patch(url, json={"name": "Completa"}, headers=as_admin)
    refused = [
        await client.patch(url, json=body, headers=as_admin)
        for body in (
            {"group_ids": [str(group.id)]},
            {"all_items": False},
            {"all_items": False, "group_ids": []},
            {"all_items": True, "group_ids": [str(group.id)]},
            {"group_ids": []},
            {"all_items": None},
        )
    ]
    back = await client.patch(url, json={"all_items": False, "group_ids": [str(group.id)]}, headers=as_admin)

    assert (to_all.status_code, to_all.json()["data"]["all_items"], to_all.json()["data"]["groups"]) == (200, True, [])
    assert links == 0
    assert other_field.json()["data"]["all_items"] is True
    assert [(r.status_code, error(r)["code"]) for r in refused] == [(422, "VALIDATION_ERROR")] * 6
    assert (back.json()["data"]["all_items"], [g["name"] for g in back.json()["data"]["groups"]]) == (False, ["Secos"])


async def test_list_and_detail(client, as_admin, admin_a, emptied, make_group, db_engine):
    """Case 05."""
    group = await make_group("Secos", items=emptied["items"][:1])
    await create(client, as_admin, all_body(admin_a, name="A completa"))
    await create(client, as_admin, routine_body([group], admin_a, name="B grupos"))
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        rows = (await client.get(ROUTINES_URL, headers=as_admin)).json()["data"]
        few = len(statements)
        await create(client, as_admin, all_body(admin_a, name="C completa"))
        statements.clear()
        await client.get(ROUTINES_URL, headers=as_admin)
        many = len(statements)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)
    detail = (await client.get(f"{ROUTINES_URL}/{rows[0]['id']}", headers=as_admin)).json()["data"]

    assert [(row["all_items"], row["unique_item_count"]) for row in rows] == [(True, 3), (False, 1)]
    assert (detail["all_items"], detail["unique_item_count"]) == (True, 3)
    assert few == many


async def test_preview(client, as_admin, emptied, monkeypatch):
    """Case 06."""
    from src.modules.stock_count.services import routines

    body = {"frequency": "daily", "all_items": True}
    fits = (await client.post(f"{ROUTINES_URL}/preview", json=body, headers=as_admin)).json()["data"]
    monkeypatch.setattr(routines, "EXECUTION_ITEMS_MAX", 2)
    large = (await client.post(f"{ROUTINES_URL}/preview", json=body, headers=as_admin)).json()["data"]

    assert (fits["unique_item_count"], fits["group_count"], fits["too_large"]) == (3, 0, False)
    assert large["too_large"] is True


async def test_search_and_group_filter(client, as_admin, admin_a, emptied, make_group):
    """Case 07."""
    group = await make_group("Secos", items=emptied["items"][1:])
    await create(client, as_admin, all_body(admin_a, name="Completa"))

    by_item = (await client.get(ROUTINES_URL, params={"search": "arroz"}, headers=as_admin)).json()["data"]
    nothing = (await client.get(ROUTINES_URL, params={"search": "inexistente"}, headers=as_admin)).json()["data"]
    by_group = (await client.get(ROUTINES_URL, params={"group_id": str(group.id)}, headers=as_admin)).json()["data"]

    assert [row["name"] for row in by_item] == ["Completa"]
    assert (nothing, by_group) == ([], [])


async def test_an_ad_hoc_count_of_all(client, as_admin, emptied, db_session):
    """Case 08 (D1)."""
    response = await client.post(f"{STOCK_COUNT_URL}/executions", json={"name": "Contagem de teste", "scope": "all", "start": True}, headers=as_admin)

    assert await names(db_session, response.json()["data"]) == ["Arroz", "Feijão", "Parado com saldo"]


async def test_roles_and_isolation(client, as_admin, as_admin_b, as_stockist, admin_a, admin_b, emptied, make_item, make_category, company_b, db_session):
    """Case 09."""
    category_b = await make_category(company_b, name="Secos B")
    item_b = await make_item(name="Da empresa B", company=company_b, category=category_b)
    routine = await create(client, as_admin, all_body(admin_a))
    routine_b = await create(client, as_admin_b, all_body(admin_b))

    by_stockist = await client.post(ROUTINES_URL, json=all_body(admin_a, name="Outra"), headers=as_stockist)
    other = await client.get(f"{ROUTINES_URL}/{routine['id']}", headers=as_admin_b)
    execution_b = (await start(client, as_admin_b, routine_b)).json()["data"]

    assert (by_stockist.status_code, other.status_code) == (403, 404)
    assert await names(db_session, execution_b) == [item_b.name]


async def test_no_items(client, as_admin, admin_a, make_item_group):
    """Case 10. A group that counts in the CMV exists but holds no item: without any group the
    refusal is COUNT_NO_CMV_GROUPS (Stock-Count 35)."""
    await make_item_group(name="Vazio")
    routine = await create(client, as_admin, all_body(admin_a))

    response = await start(client, as_admin, routine)

    assert (response.status_code, error(response)["code"]) == (422, "SELECTION_EMPTY")


async def test_a_started_count_of_items_is_unchanged(client, as_admin, emptied):
    """A selection of items still refuses nothing new."""
    execution, items = await start_count(client, as_admin, emptied["items"])
    assert len(items) == 2 and execution["scope"] == "items"
