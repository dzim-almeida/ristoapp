"""Ad hoc executions and their life cycle (Stock-Count 04 §10, cases 01 to 30)."""

import json
import re
import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, insert, select

from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.public import normalize_name
from src.modules.stock_count.database.model import (
    StockCountEvent,
    StockCountExecution,
        StockCountItem,
    StockCountMeasurement,
    StockCountRound,
)
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, cancelled, completed, error, today
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


@pytest.fixture
async def shelf(make_item, make_category):
    """Bebidas: Água, Suco; Secos: Arroz, Feijão, Milho; an inactive Velho (Secos)."""
    drinks = await make_category(name="Bebidas")
    dry = await make_category(name="Secos Gerais")
    return {
        "suco": await make_item(name="Suco", category=drinks, base_unit="ml", unit="l"),
        "agua": await make_item(name="Água", category=drinks, base_unit="ml", unit="l"),
        "milho": await make_item(name="Milho", category=dry),
        "arroz": await make_item(name="Arroz", category=dry),
        "feijao": await make_item(name="Feijão", category=dry),
        "velho": await make_item(name="Velho", category=dry, is_active=False),
        "drinks": drinks,
        "dry": dry,
    }


async def create(client, headers, payload) -> dict:
    response = await client.post(EXECUTIONS_URL, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def item_names(db_session, execution_id) -> list[str]:
    stmt = (
        select(StockCountItem.item_name)
        .where(StockCountItem.execution_id == uuid.UUID(str(execution_id)))
        .order_by(StockCountItem.position)
    )
    return list(await db_session.scalars(stmt))


async def rounds_of(db_session, execution_id) -> list[StockCountRound]:
    stmt = (
        select(StockCountRound)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(StockCountItem.execution_id == uuid.UUID(str(execution_id)))
        .order_by(StockCountItem.position)
    )
    return list(await db_session.scalars(stmt))


async def events_of(db_session, execution_id) -> list[StockCountEvent]:
    stmt = (
        select(StockCountEvent)
        .where(StockCountEvent.execution_id == uuid.UUID(str(execution_id)))
        .order_by(StockCountEvent.created_at, StockCountEvent.id)
    )
    return list(await db_session.scalars(stmt))


async def test_all_eligible_items(client, as_admin, shelf, db_session):
    """Case 01."""
    preview = (await client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "all"}, headers=as_admin)).json()["data"]
    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "all"})

    assert (data["status"], data["scope"], data["code"]) == ("draft", "all", "CT-0001")
    assert await item_names(db_session, data["id"]) == ["Água", "Suco", "Arroz", "Feijão", "Milho"]
    assert data["progress"] == {"total": 5, "counted": 0, "pending": 5, "excluded": 0}
    assert (preview["item_count"], preview["skipped_inactive"], preview["too_large"]) == (5, 0, False)


@pytest.fixture
async def shelf_groups(shelf, make_item_group, db_session):
    """The inventory groups of the shelf: Frios (Suco, Água) and Despensa (Arroz, Feijão, the inactive Velho); Milho stays
    in the default group."""
    cold, pantry = await make_item_group(name="Frios"), await make_item_group(name="Despensa")
    for name in ("suco", "agua"):
        shelf[name].group_id = cold.id
    for name in ("arroz", "feijao", "velho"):
        shelf[name].group_id = pantry.id
    await db_session.flush()
    return {"cold": cold, "pantry": pantry}


async def test_by_item_groups(client, as_admin, shelf, shelf_groups, db_session):
    """Case 02 (Stock-Count 52): the count of one item group."""
    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": [str(shelf_groups["cold"].id)]})

    assert await item_names(db_session, data["id"]) == ["Água", "Suco"]
    assert [(g["name"], g["total"]) for g in data["groups"]] == [("Frios", 2)]


async def test_by_two_item_groups(client, as_admin, shelf, shelf_groups, db_session):
    """Case 03: a card per group, by group name (Stock-Count 38); the inactive item without a balance stays out."""
    ids = [str(shelf_groups["cold"].id), str(shelf_groups["pantry"].id)]

    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": ids})

    assert await item_names(db_session, data["id"]) == ["Água", "Suco", "Arroz", "Feijão"]
    assert [(g["name"], g["position"], g["total"]) for g in data["groups"]] == [("Despensa", 0, 2), ("Frios", 1, 2)]
    preview = (await client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "item_groups", "item_group_ids": ids}, headers=as_admin)).json()["data"]
    assert (preview["item_count"], [group["name"] for group in preview["groups"]]) == (4, ["Despensa", "Frios"])


async def test_the_old_scopes_are_refused(client, as_admin, shelf, make_group):
    """Case 03 (Stock-Count 52): count groups and categories are no longer a way to open a count."""
    group = await make_group("Antigo")
    bodies = [
        {"name": "Contagem de teste", "scope": "categories", "category_ids": [str(shelf["drinks"].id)]},
        {"name": "Contagem de teste", "scope": "groups", "group_ids": [str(group.id)]},
    ]
    for body in bodies:
        response = await client.post(EXECUTIONS_URL, json=body, headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR"), body


async def test_by_items_in_the_given_order(client, as_admin, shelf, db_session):
    """Case 04."""
    ids = [str(shelf[name].id) for name in ("milho", "agua", "milho", "arroz")]

    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "items", "item_ids": ids})

    assert await item_names(db_session, data["id"]) == ["Milho", "Água", "Arroz"]


async def test_empty_and_too_large(client, as_admin, shelf, db_session, company_a, admin_a, category_a, group_a):
    """Case 05."""
    empty = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(shelf["velho"].id)]}, headers=as_admin)
    await db_session.execute(
        insert(InventoryItem),
        [
            {
                "company_id": company_a.id, "created_by": admin_a[0].id, "category_id": category_a.id, "group_id": group_a.id,
                "name": f"Item {n:04d}", "normalized_name": normalize_name(f"Item {n:04d}"),
                "base_unit": "g", "unit": "kg", "min_stock": Decimal(0), "max_stock": Decimal(1),
            }  # fmt: skip
            for n in range(1000)
        ],
    )
    large = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all"}, headers=as_admin)

    assert (empty.status_code, error(empty)["code"]) == (422, "SELECTION_EMPTY")
    assert (large.status_code, error(large)["code"]) == (422, "SELECTION_TOO_LARGE")


async def test_unknown_or_foreign_selection(client, as_admin, shelf, make_item, make_item_group, company_b):
    """Case 06."""
    their_item = await make_item(company=company_b, name="Deles")
    their_group = await make_item_group(company_b, name="Deles")

    bodies = [
        {"name": "Contagem de teste", "scope": "items", "item_ids": [str(their_item.id)]},
        {"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": [str(their_group.id)]},
        {"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": [str(uuid.uuid4())]},
    ]
    for body in bodies:
        response = await client.post(EXECUTIONS_URL, json=body, headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (422, "SELECTION_INVALID"), body


async def test_the_selection_must_match_the_scope(client, as_admin, group_a):
    """Case 07."""
    response = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "item_group_ids": [str(group_a.id)]}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_preview_writes_nothing(client, as_admin, shelf, db_session):
    """Case 08."""
    before = await db_session.scalar(select(func.count()).select_from(StockCountExecution))

    preview = (await client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "all"}, headers=as_admin)).json()["data"]

    assert await db_session.scalar(select(func.count()).select_from(StockCountExecution)) == before
    created = await create(client, as_admin, {"name": "Contagem de teste", "scope": "all"})
    assert preview["item_count"] == created["progress"]["total"]


async def test_a_stockist_creates_for_himself(client, as_stockist, stockist_a, shelf):
    """Case 09."""
    data = await create(client, as_stockist, {"name": "Contagem de teste", "scope": "all"})

    assert data["responsible"] == {"id": str(stockist_a[0].id), "name": "Estoquista A"}
    assert data["modality"] == "blind"


async def test_a_stockist_cannot_choose(client, as_stockist, admin_a, shelf):
    """Case 10."""
    opened = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "modality": "open"}, headers=as_stockist)
    other = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "responsible_id": str(admin_a[0].id)}, headers=as_stockist)

    assert (opened.status_code, error(opened)["code"]) == (403, "EXECUTION_ACTION_FORBIDDEN")
    assert (other.status_code, error(other)["code"]) == (403, "EXECUTION_ACTION_FORBIDDEN")


async def test_the_admin_assigns(client, as_admin, stockist_a, cook_a, shelf, db_session, company_a):
    """Case 11."""
    inactive, _ = await create_member(db_session, company_a, name="Inativo", role="stockist", is_active=False)

    ok = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "responsible_id": str(stockist_a[0].id)}, headers=as_admin)
    cook = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "responsible_id": str(cook_a[0].id)}, headers=as_admin)
    gone = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "responsible_id": str(inactive.id)}, headers=as_admin)

    assert ok.status_code == 201
    for response in (cook, gone):
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "RESPONSIBLE_INVALID", "responsible_id",
        )  # fmt: skip


async def test_create_and_start(client, as_admin, shelf, with_cost, db_session):
    """Case 12."""
    line = await with_cost(shelf["arroz"], 5000, "0.010")

    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "items", "item_ids": [str(shelf["arroz"].id)], "start": True})

    [round_] = await rounds_of(db_session, data["id"])
    assert data["status"] == "in_progress" and data["started_at"]
    assert (round_.number, round_.kind, round_.status) == (1, "initial", "open")
    assert round_.ledger_marker_start == line.entry_number
    assert round_.reference_balance == Decimal("5000") and round_.reference_average_cost == Decimal("0.01")


async def test_who_starts_a_draft(make_item, client, as_admin, as_stockist, stockist_a, shelf, db_session, company_a):
    """Case 13."""
    single = await make_item(name="Outro insumo")  # not a closing: one is open at a time (Stock-Count 29)
    other, _ = await create_member(db_session, company_a, name="Outro estoquista", role="stockist")
    as_other = bearer(other, company_a, "stockist")
    body = {"name": "Contagem de teste", "scope": "items", "item_ids": [str(single.id)], "responsible_id": str(stockist_a[0].id)}
    drafts = [await create(client, as_admin, body) for _ in range(3)]

    by_responsible = await client.post(f"{EXECUTIONS_URL}/{drafts[0]['id']}/start", headers=as_stockist)
    by_admin = await client.post(f"{EXECUTIONS_URL}/{drafts[1]['id']}/start", headers=as_admin)
    by_other = await client.post(f"{EXECUTIONS_URL}/{drafts[2]['id']}/start", headers=as_other)

    assert (by_responsible.status_code, by_admin.status_code) == (200, 200)
    assert (by_other.status_code, error(by_other)["code"]) == (403, "NOT_RESPONSIBLE")


async def test_start_is_idempotent(client, as_admin, shelf, db_session):
    """Case 14."""
    draft = await create(client, as_admin, {"name": "Contagem de teste", "scope": "all"})
    url = f"{EXECUTIONS_URL}/{draft['id']}/start"

    first = await client.post(url, headers=as_admin)
    again = await client.post(url, headers=as_admin)

    assert (first.status_code, again.status_code) == (200, 200)
    assert again.json()["data"]["id"] == draft["id"]
    assert len(await rounds_of(db_session, draft["id"])) == 5


async def test_start_of_closed_executions(client, as_admin, admin_a, make_execution):
    """Case 15."""
    done = await make_execution(**completed(admin_a))
    gone = await make_execution(**cancelled(admin_a))

    for execution in (done, gone):
        response = await client.post(f"{EXECUTIONS_URL}/{execution.id}/start", headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_the_reference_is_read_at_start(client, as_admin, shelf, with_cost, add_movement, db_session):
    """Cases 16 and 17."""
    await with_cost(shelf["arroz"], 5000, "0.010")
    draft = await create(client, as_admin, {"name": "Contagem de teste", "scope": "items", "item_ids": [str(shelf["arroz"].id)]})
    moved = await add_movement(shelf["arroz"], movement_type="stock_adjustment", reason="Quebra", quantity="-1000", input_unit="g")

    await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)

    [round_] = await rounds_of(db_session, draft["id"])
    assert round_.reference_balance == Decimal("4000")
    assert round_.ledger_marker_start == moved.entry_number


async def test_assign(client, as_admin, stockist_a, shelf, db_session):
    """Case 18."""
    draft = await create(client, as_admin, {"name": "Contagem de teste", "scope": "all"})

    response = await client.post(
        f"{EXECUTIONS_URL}/{draft['id']}/assign", json={"responsible_id": str(stockist_a[0].id)}, headers=as_admin
    )

    assert response.json()["data"]["responsible"] == {"id": str(stockist_a[0].id), "name": "Estoquista A"}
    [event] = await events_of(db_session, draft["id"])
    assert (event.event_type, event.details, event.actor_name) == (
        "assigned", {"from": "Admin A", "to": "Estoquista A"}, "Admin A",
    )  # fmt: skip


async def test_assign_to_the_same(client, as_admin, admin_a, shelf, db_session):
    """Case 19."""
    draft = await create(client, as_admin, {"name": "Contagem de teste", "scope": "all"})

    response = await client.post(
        f"{EXECUTIONS_URL}/{draft['id']}/assign", json={"responsible_id": str(admin_a[0].id)}, headers=as_admin
    )

    assert response.status_code == 200
    assert await events_of(db_session, draft["id"]) == []


async def test_assign_by_a_stockist(client, as_stockist, stockist_a, make_execution):
    """Case 20."""
    execution = await make_execution()

    response = await client.post(
        f"{EXECUTIONS_URL}/{execution.id}/assign", json={"responsible_id": str(stockist_a[0].id)}, headers=as_stockist
    )

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_assign_a_completed(client, as_admin, admin_a, stockist_a, make_execution):
    """Case 21."""
    execution = await make_execution(**completed(admin_a))

    response = await client.post(
        f"{EXECUTIONS_URL}/{execution.id}/assign", json={"responsible_id": str(stockist_a[0].id)}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_cancel(client, as_admin, as_stockist, stockist_a, make_execution, db_session):
    """Case 22."""
    by_admin = await make_execution()
    by_responsible = await make_execution(responsible_id=stockist_a[0].id, responsible_name="Estoquista A")

    first = await client.post(f"{EXECUTIONS_URL}/{by_admin.id}/cancel", json={"reason": "Contagem duplicada"}, headers=as_admin)
    second = await client.post(
        f"{EXECUTIONS_URL}/{by_responsible.id}/cancel", json={"reason": "Abri sem querer hoje"}, headers=as_admin
    )

    for response, actor in ((first, "Admin A"), (second, "Admin A")):
        data = response.json()["data"]
        assert (data["status"], data["cancelled_by_name"]) == ("cancelled", actor)
        assert data["cancel_reason"] and data["cancelled_at"]
    [event] = await events_of(db_session, by_admin.id)
    assert (event.event_type, event.reason) == ("cancelled", "Contagem duplicada")


async def test_a_stockist_does_not_cancel(client, as_stockist, make_execution, stockist_a):
    """Case 23 (Stock-Count 51: only the admin cancels, even the count the stockist is responsible for)."""
    mine = await make_execution(responsible_id=stockist_a[0].id, responsible_name="Estoquista A")
    other = await make_execution()

    responses = [
        await client.post(f"{EXECUTIONS_URL}/{execution.id}/cancel", json={"reason": "Não é minha"}, headers=as_stockist)
        for execution in (mine, other)
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(403, "FORBIDDEN_ROLE")] * 2


async def test_short_reason(client, as_admin, make_execution):
    """Case 24."""
    execution = await make_execution()

    response = await client.post(f"{EXECUTIONS_URL}/{execution.id}/cancel", json={"reason": "curto"}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_cancel_is_idempotent(client, as_admin, make_execution, db_session):
    """Case 25."""
    execution = await make_execution()
    url = f"{EXECUTIONS_URL}/{execution.id}/cancel"

    await client.post(url, json={"reason": "Contagem duplicada"}, headers=as_admin)
    again = await client.post(url, json={"reason": "Contagem duplicada"}, headers=as_admin)

    assert again.status_code == 200
    assert len(await events_of(db_session, execution.id)) == 1


async def test_a_cancelled_execution_keeps_its_rows(client, as_admin, admin_a, shelf, db_session):
    """Case 26."""
    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "items", "item_ids": [str(shelf["arroz"].id)], "start": True})
    [round_] = await rounds_of(db_session, data["id"])
    db_session.add(
        StockCountMeasurement(
            company_id=round_.company_id, created_by=admin_a[0].id, round_id=round_.id, position=0,
            input_quantity=Decimal(1), input_unit="kg", applied_factor=Decimal(1000), base_quantity=Decimal(1000),
            created_by_name="Admin A",
        )  # fmt: skip
    )
    await db_session.flush()

    await client.post(f"{EXECUTIONS_URL}/{data['id']}/cancel", json={"reason": "Contagem duplicada"}, headers=as_admin)

    count = select(func.count()).select_from(StockCountMeasurement).where(StockCountMeasurement.round_id == round_.id)
    assert (len(await rounds_of(db_session, data["id"])), await db_session.scalar(count)) == (1, 1)


async def test_list_filters(client, as_admin, stockist_a, shelf, db_session):
    """Case 27."""
    mine = await create(client, as_admin, {"name": "Contagem de teste", "scope": "items", "item_ids": [str(shelf["arroz"].id)], "start": True})
    theirs = await create(
        client, as_admin, {"name": "Contagem de teste", "scope": "items", "item_ids": [str(shelf["suco"].id)], "responsible_id": str(stockist_a[0].id)}
    )

    async def codes(**params) -> list[str]:
        response = await client.get(EXECUTIONS_URL, params=params, headers=as_admin)
        return [row["code"] for row in response.json()["data"]]

    assert await codes(status="in_progress") == [mine["code"]]
    assert await codes(responsible_id=str(stockist_a[0].id)) == [theirs["code"]]
    assert await codes(search="suco") == [theirs["code"]]
    assert await codes(search=theirs["code"]) == [theirs["code"]]
    assert set(await codes(date_from=today().isoformat(), date_to=today().isoformat())) == {mine["code"], theirs["code"]}
    assert await codes(date_from=(today() + timedelta(days=1)).isoformat()) == []
    [row] = [r for r in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"] if r["id"] == mine["id"]]
    assert row["progress"] == {"total": 1, "counted": 0, "pending": 1, "excluded": 0}


async def test_another_company_s_execution(client, as_admin_b, make_execution):
    """Case 28."""
    execution = await make_execution()

    response = await client.get(f"{EXECUTIONS_URL}/{execution.id}", headers=as_admin_b)

    assert (response.status_code, error(response)["code"]) == (404, "EXECUTION_NOT_FOUND")


def _keys(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in _keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in _keys(child)}
    return set()


async def test_no_stock_values_nor_codes_of_routines_and_groups(client, as_admin, shelf, shelf_groups, with_cost):
    """Case 29."""
    await with_cost(shelf["arroz"], 5000, "0.010")
    data = await create(client, as_admin, {"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": [str(shelf_groups["pantry"].id)], "start": True})
    listed = (await client.get(EXECUTIONS_URL, headers=as_admin)).json()
    detail = (await client.get(f"{EXECUTIONS_URL}/{data['id']}", headers=as_admin)).json()

    keys = _keys(listed) | _keys(detail)
    forbidden = {"company_id", "balance", "reference_balance", "expected", "average_cost", "cost", "difference"}
    assert not keys & forbidden
    assert all("code" not in group_out for group_out in detail["data"]["groups"])
    text = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "", json.dumps(detail))  # a random id may hold "5000"
    assert "5000" not in text


async def test_the_cook_is_kept_out(client, as_cook, make_execution):
    """Case 30."""
    execution = await make_execution()
    calls = [
        client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "all"}, headers=as_cook),
        client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all"}, headers=as_cook),
        client.post(f"{EXECUTIONS_URL}/{execution.id}/start", headers=as_cook),
        client.post(f"{EXECUTIONS_URL}/{execution.id}/cancel", json={"reason": "Motivo qualquer"}, headers=as_cook),
    ]
    for call in calls:
        response = await call
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")

    # The cook reads only the counts in which he has a card (Stock-Count 50): this one has none of his
    listed = await client.get(EXECUTIONS_URL, headers=as_cook)
    detail = await client.get(f"{EXECUTIONS_URL}/{execution.id}", headers=as_cook)
    assert (listed.status_code, listed.json()["data"]) == (200, [])
    assert (detail.status_code, error(detail)["code"]) == (404, "EXECUTION_NOT_FOUND")
