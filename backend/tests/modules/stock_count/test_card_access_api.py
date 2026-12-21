"""The cook and the card: who sees and who measures what (Stock-Count 50 §10, cases 01 to 16). "Card" is the
group frozen in the execution (remodeling decision 189); here the cook holds the card of "Secos" and the stockist
the card of "Bebidas" of a complete count the admin started."""

import uuid

import pytest
from sqlalchemy import update

from src.modules.stock_count.database.model import StockCountExecution, StockCountExecutionGroup, StockCountExecutionGroupItem
from tests.modules.stock_count.conftest import (
    STOCK_COUNT_URL,
    cancelled,
    completed,
    error,
    start_count,
    start_count_without_cards,
    unit,
)
from tests.modules.stock_count.test_cmv_complete_count_api import complete_count
from tests.modules.stock_count.test_count_name_card_responsible_api import drinks  # noqa: F401
from tests.modules.stock_count.test_cmv_complete_count_api import pantry  # noqa: F401
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def item_url(execution, item) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}"


async def items_of(client, headers, execution, **params) -> list[dict]:
    response = await client.get(
        f"{EXECUTIONS_URL}/{execution['id']}/items", params={"page_size": 100} | params, headers=headers
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def measure(client, headers, execution, item, quantity: str = "5"):
    return await client.patch(
        item_url(execution, item),
        json={"version": item["version"], "measurements": [unit(quantity, item["item"]["unit"])]},
        headers=headers,
    )


@pytest.fixture
async def cards(client, as_admin, drinks, card_of, cook_a, stockist_a):  # noqa: F811
    """A started complete count with two cards: Secos (Arroz, Feijão) to the cook, Bebidas (Suco) to the stockist."""
    execution = (await complete_count(client, as_admin)).json()["data"]
    card_a = await card_of(execution, "Secos", cook_a)
    card_b = await card_of(execution, "Bebidas", stockist_a)
    rows = {row["item"]["name"]: row for row in await items_of(client, as_admin, execution)}
    return {"execution": execution, "a": card_a, "b": card_b, "rows": rows}


async def test_the_cook_lists_the_counts_with_a_card_of_his(client, as_cook, as_admin, cards, pantry):  # noqa: F811
    """Case 01: a second count, without a card of his, stays out of his list."""
    await start_count(client, as_admin, [pantry["soap"]])

    response = await client.get(EXECUTIONS_URL, headers=as_cook)

    rows = response.json()["data"]
    assert response.status_code == 200, response.text
    assert [row["id"] for row in rows] == [cards["execution"]["id"]]
    assert [card["id"] for card in rows[0]["cards"]] == [cards["a"]]


async def test_a_count_that_is_not_in_progress_or_awaiting_validation_is_hidden_from_the_cook(
    client, as_cook, as_admin, drinks, card_of, cook_a, admin_a, db_session  # noqa: F811
):
    """Case 02: draft, completed and cancelled counts with a card of his stay out of his list and detail."""
    draft = (await complete_count(client, as_admin, start=False)).json()["data"]
    await card_of(draft, "Secos", cook_a)

    async def hidden(execution) -> tuple[list, int, str]:
        listed = await client.get(EXECUTIONS_URL, headers=as_cook)
        detail = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_cook)
        return listed.json()["data"], detail.status_code, error(detail)["code"]

    assert await hidden(draft) == ([], 404, "EXECUTION_NOT_FOUND")
    started = await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)
    assert started.status_code == 200, started.text
    for columns in (completed(admin_a), cancelled(admin_a)):
        await db_session.execute(
            update(StockCountExecution).where(StockCountExecution.id == uuid.UUID(draft["id"])).values(**columns)
        )
        assert await hidden(draft) == ([], 404, "EXECUTION_NOT_FOUND")
        await db_session.execute(
            update(StockCountExecution)
            .where(StockCountExecution.id == uuid.UUID(draft["id"]))
            .values(status="in_progress", submitted_at=None, validated_at=None, validated_by=None,
                    validated_by_name=None, cancelled_at=None, cancelled_by=None, cancelled_by_name=None,
                    cancel_reason=None)
        )  # fmt: skip


async def test_a_count_without_a_card_of_the_cook_is_not_found(client, as_cook, as_admin, pantry):  # noqa: F811
    """Case 03."""
    execution = (await complete_count(client, as_admin)).json()["data"]

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_cook)
    items = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (404, "EXECUTION_NOT_FOUND")
    assert (items.status_code, error(items)["code"]) == (404, "EXECUTION_NOT_FOUND")


async def test_the_cook_lists_only_the_items_of_his_card(client, as_cook, cards):
    """Case 04."""
    mine = await items_of(client, as_cook, cards["execution"])
    foreign = await client.get(
        f"{EXECUTIONS_URL}/{cards['execution']['id']}/items", params={"group_id": cards["b"]}, headers=as_cook
    )
    own = await items_of(client, as_cook, cards["execution"], group_id=cards["a"])

    assert sorted(row["item"]["name"] for row in mine) == ["Arroz", "Feijão"]
    assert sorted(row["item"]["name"] for row in own) == ["Arroz", "Feijão"]
    assert (foreign.status_code, error(foreign)["code"]) == (403, "CARD_NOT_YOURS")


async def test_the_cook_reads_only_an_item_of_his_card(client, as_cook, cards):
    """Case 05."""
    own = await client.get(item_url(cards["execution"], cards["rows"]["Arroz"]), headers=as_cook)
    foreign = await client.get(item_url(cards["execution"], cards["rows"]["Suco"]), headers=as_cook)

    assert own.status_code == 200
    assert (foreign.status_code, error(foreign)["code"]) == (403, "CARD_NOT_YOURS")


async def test_the_cook_measures_only_the_items_of_his_card(client, as_cook, cards):
    """Case 06."""
    own = await measure(client, as_cook, cards["execution"], cards["rows"]["Arroz"])
    foreign = await measure(client, as_cook, cards["execution"], cards["rows"]["Suco"])

    assert (own.status_code, own.json()["data"]["status"]) == (200, "counted")
    assert (foreign.status_code, error(foreign)["code"]) == (403, "CARD_NOT_YOURS")


async def test_the_cook_reads_and_undoes_labels_only_in_his_card(
    client, as_cook, as_admin, pantry, make_item, make_lot, drinks, card_of, cook_a, stockist_a  # noqa: F811
):
    """Case 07."""
    mine = await make_item(name="Molho A", kind="semi_prepared", group=pantry["secos"], category=pantry["grains"])
    theirs = await make_item(name="Molho B", kind="semi_prepared", group_id=drinks.group_id)
    lot_a = await make_lot(mine, code="OP-2026-001", quantity=5000, portions=(10, "500"), cost="0.0128")
    lot_b = await make_lot(theirs, code="OP-2026-002", quantity=5000, portions=(10, "500"), cost="0.0128")
    execution = (await complete_count(client, as_admin)).json()["data"]
    await card_of(execution, "Secos", cook_a)
    await card_of(execution, "Bebidas", stockist_a)
    rows = {row["item"]["name"]: row for row in await items_of(client, as_admin, execution)}
    labels = f"{EXECUTIONS_URL}/{execution['id']}/labels"

    own = await client.post(labels, json={"lot_id": str(lot_a.id), "portion_number": 1}, headers=as_cook)
    foreign = await client.post(labels, json={"lot_id": str(lot_b.id), "portion_number": 1}, headers=as_cook)
    listed = await client.get(f"{item_url(execution, rows['Molho A'])}/labels", headers=as_cook)
    foreign_listed = await client.get(f"{item_url(execution, rows['Molho B'])}/labels", headers=as_cook)
    [read] = [label for label in listed.json()["data"] if label["read_at"] is not None]
    undone = await client.delete(f"{item_url(execution, rows['Molho A'])}/labels/{read['portion_id']}", headers=as_cook)
    foreign_undone = await client.delete(
        f"{item_url(execution, rows['Molho B'])}/labels/{uuid.uuid4()}", headers=as_cook
    )

    assert (own.status_code, undone.status_code) == (201, 204)
    assert [r.status_code for r in (foreign, foreign_listed, foreign_undone)] == [403, 403, 403]
    assert {error(r)["code"] for r in (foreign, foreign_listed, foreign_undone)} == {"CARD_NOT_YOURS"}


async def test_the_other_routes_stay_closed_to_the_cook(client, as_cook, cards):
    """Case 08."""
    execution = cards["execution"]
    base = f"{EXECUTIONS_URL}/{execution['id']}"
    item = cards["rows"]["Arroz"]
    calls = [
        client.get(f"{item_url(execution, item)}/lots", headers=as_cook),
        client.get(f"{base}/events", headers=as_cook),
        client.get(f"{base}/result", headers=as_cook),
        client.get(f"{base}/pendings", headers=as_cook),
        client.get(f"{base}/report", headers=as_cook),
        client.post(EXECUTIONS_URL, json={"name": "Nova", "scope": "all"}, headers=as_cook),
        client.post(f"{base}/start", headers=as_cook),
        client.post(f"{base}/cancel", json={"reason": "Motivo do cancelamento"}, headers=as_cook),
        client.post(f"{base}/submit", headers=as_cook),
    ]

    responses = [await call for call in calls]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(403, "FORBIDDEN_ROLE")] * len(calls)


async def test_the_stockist_measures_only_the_card_that_is_his(client, as_stockist, cards):
    """Case 09."""
    foreign = await measure(client, as_stockist, cards["execution"], cards["rows"]["Arroz"])
    own = await measure(client, as_stockist, cards["execution"], cards["rows"]["Suco"])

    assert (foreign.status_code, error(foreign)["code"]) == (403, "CARD_NOT_YOURS")
    assert own.status_code == 200, own.text


async def test_the_admin_who_does_not_hold_the_card_does_not_measure_it(client, as_admin, cards):
    """Case 10."""
    response = await measure(client, as_admin, cards["execution"], cards["rows"]["Arroz"])

    assert (response.status_code, error(response)["code"]) == (403, "CARD_NOT_YOURS")


async def test_the_stockist_sees_both_cards_with_their_responsibles(client, as_stockist, cards):
    """Case 11."""
    detail = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}", headers=as_stockist)
    rows = await items_of(client, as_stockist, cards["execution"])

    responsibles = {card["name"]: card["responsible"]["name"] for card in detail.json()["data"]["groups"]}
    assert responsibles == {"Secos": "Cozinheiro A", "Bebidas": "Estoquista A"}
    assert sorted(row["item"]["name"] for row in rows) == ["Arroz", "Feijão", "Suco"]


async def test_a_count_without_cards_follows_the_responsible_of_the_execution(
    client, as_admin, as_stockist, as_cook, pantry, db_session  # noqa: F811
):
    """Case 12: today's rule, for the counts of the history, which have no card; the cook is never the responsible
    of an execution."""
    execution, [row, *_] = await start_count_without_cards(client, as_admin, [pantry["rice"]], db_session)

    by_stockist = await measure(client, as_stockist, execution, row)
    by_cook = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_cook)
    by_admin = await measure(client, as_admin, execution, row)

    assert (by_stockist.status_code, error(by_stockist)["code"]) == (403, "NOT_RESPONSIBLE")
    assert by_cook.status_code == 404
    assert by_admin.status_code == 200, by_admin.text


async def test_an_item_in_two_cards_belongs_to_the_first(
    client, as_admin, as_stockist, card_of, pantry, drinks, db_session, stockist_a, company_a  # noqa: F811
):
    """Case 13: an old count with a shared item (two cards hold it): the item belongs to the first card. The shared
    row is written straight in the database, as the history has it (an item is in one item group only today)."""
    execution, listed = await start_count(client, as_admin, [pantry["rice"], pantry["beans"], drinks])
    rows = {row["item"]["name"]: row for row in listed}
    cards_ = {card["name"]: card for card in execution["groups"]}
    assert list(cards_) == ["Bebidas", "Secos"]  # the first card is the one of the drinks
    db_session.add(
        StockCountExecutionGroupItem(
            company_id=company_a.id,
            execution_group_id=uuid.UUID(cards_["Bebidas"]["id"]),
            count_item_id=uuid.UUID(rows["Arroz"]["id"]),
            position=1,
        )
    )
    await card_of(execution, "Bebidas", stockist_a)

    by_admin = await measure(client, as_admin, execution, rows["Arroz"])
    by_stockist = await measure(client, as_stockist, execution, rows["Arroz"])

    assert (by_admin.status_code, error(by_admin)["code"]) == (403, "CARD_NOT_YOURS")
    assert by_stockist.status_code == 200, by_stockist.text


async def test_the_cook_of_another_company_reaches_nothing(client, as_admin, cards, company_b, db_session):
    """Case 14."""
    cook_b = await create_member(db_session, company_b, name="Cozinheiro B", role="cook")
    as_cook_b = bearer(cook_b[0], company_b, "cook")

    listed = await client.get(EXECUTIONS_URL, headers=as_cook_b)
    detail = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}", headers=as_cook_b)
    items = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}/items", headers=as_cook_b)

    assert listed.json()["data"] == []
    assert (detail.status_code, items.status_code) == (404, 404)


async def test_an_open_count_shows_the_expected_balance_only_to_those_who_may(
    client, as_admin, as_stockist, as_cook, drinks, card_of, cook_a, stockist_a  # noqa: F811
):
    """Case 15."""
    execution = (await complete_count(client, as_admin, modality="open")).json()["data"]
    await card_of(execution, "Secos", cook_a)
    await card_of(execution, "Bebidas", stockist_a)

    for_cook = await items_of(client, as_cook, execution)
    for_stockist = [row for row in await items_of(client, as_stockist, execution) if row["item"]["name"] == "Suco"]

    assert for_cook and all("expected" not in row for row in for_cook)
    assert for_stockist and all("expected" in row for row in for_stockist)


async def test_the_routes_outside_the_counts_stay_closed_to_the_cook(client, as_cook):
    """Case 16 (the routes of groups and routines left with Stock-Count 53)."""
    responses = [
        await client.get(f"{STOCK_COUNT_URL}/overview", headers=as_cook),
        await client.get(f"{STOCK_COUNT_URL}/responsibles", headers=as_cook),
        await client.get(f"{STOCK_COUNT_URL}/cmv", headers=as_cook),
    ]

    assert [r.status_code for r in responses] == [403, 403, 403]
