"""Reassigning and recounting by card (Stock-Count 51 §10, cases 12 to 25)."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, cancelled, error, start_count, start_count_without_cards
from tests.modules.stock_count.test_card_access_api import drinks, item_url, items_of, measure, pantry  # noqa: F401
from tests.modules.stock_count.test_card_submit_api import events_of, submit_url
from tests.modules.stock_count.test_finalize_api import (  # noqa: F401
    all_sent,
    assign_card,
    execution_url,
    finalize,
    measure_and_send,
    send_card,
    two_cards,
)
from tests.modules.team.conftest import create_member
from tests.modules.stock_count.test_validation_api.helpers import validate

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


async def cards_of(client, headers, two) -> dict[str, dict]:
    detail = await client.get(execution_url(two["execution"]), headers=headers)
    return {card["name"]: card for card in detail.json()["data"]["groups"]}


async def fresh(client, headers, two, name: str) -> dict:
    response = await client.get(item_url(two["execution"], two["rows"][name]), headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def recount(client, headers, two, name: str, **extra):
    row = await fresh(client, headers, two, name)
    return await client.post(
        f"{item_url(two['execution'], row)}/recount",
        json={"version": row["version"], "reason": "Conferir de novo"} | extra,
        headers=headers,
    )


async def assigned_events(db_session, two) -> list[StockCountEvent]:
    return await events_of(db_session, two["execution"], "assigned")


async def test_the_admin_gives_a_card_to_someone_else(client, as_admin, two_cards, admin_a, db_session):
    """Case 12."""
    before = len(await assigned_events(db_session, two_cards))

    response = await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], admin_a)

    assert response.status_code == 200, response.text
    cards = await cards_of(client, as_admin, two_cards)
    assert (cards["Secos"]["responsible"]["name"], cards["Bebidas"]["responsible"]["name"]) == ("Admin A", "Estoquista A")
    events = await assigned_events(db_session, two_cards)
    assert len(events) == before + 1
    assert events[-1].details == {"card": "Secos", "from": "Cozinheiro A", "to": "Admin A"}


async def test_giving_the_card_to_the_same_responsible_writes_no_event(client, as_admin, two_cards, cook_a, db_session):
    """Case 13."""
    before = len(await assigned_events(db_session, two_cards))

    response = await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], cook_a)

    assert response.status_code == 200, response.text
    assert len(await assigned_events(db_session, two_cards)) == before


async def test_the_admin_assumes_a_card_and_measures_it(client, as_admin, two_cards, admin_a):
    """Case 14."""
    await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], admin_a)

    response = await measure(client, as_admin, two_cards["execution"], two_cards["rows"]["Arroz"])

    assert response.status_code == 200, response.text


async def test_the_new_responsible_must_be_an_able_member_of_the_company(
    client, as_admin, two_cards, admin_b, company_a, db_session
):
    """Case 15: a member of another company, an inactive one and an unknown id."""
    inactive = await create_member(db_session, company_a, name="Inativo", role="stockist", is_active=False)
    users = [admin_b, inactive, (type("Unknown", (), {"id": uuid.uuid4()})(),)]

    responses = [await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], user) for user in users]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(422, "CARD_RESPONSIBLE_INVALID")] * 3
    assert [error(r)["field"] for r in responses] == ["responsible_id"] * 3


async def test_a_card_already_sent_is_not_reassigned(client, as_admin, as_cook, two_cards, stockist_a):
    """Case 16."""
    await measure_and_send(client, as_cook, two_cards, "a", ["Arroz", "Feijão"])

    response = await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], stockist_a)

    assert (response.status_code, error(response)["code"]) == (409, "CARD_ALREADY_SUBMITTED")


async def test_a_closed_count_and_a_foreign_card(client, as_admin, two_cards, pantry, stockist_a):  # noqa: F811
    """Case 17."""
    other, _ = await start_count(client, as_admin, [pantry["soap"]])
    foreign = await assign_card(client, as_admin, other, two_cards["a"], stockist_a)
    cancel = await client.post(
        execution_url(two_cards["execution"], "/cancel"), json={"reason": "Motivo do cancelamento"}, headers=as_admin
    )
    assert cancel.status_code == 200, cancel.text

    closed = await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], stockist_a)

    assert (foreign.status_code, error(foreign)["code"]) == (404, "CARD_NOT_FOUND")
    assert (closed.status_code, error(closed)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_only_the_admin_reassigns_a_card(client, as_stockist, as_cook, two_cards, stockist_a):
    """Case 18."""
    responses = [
        await assign_card(client, headers, two_cards["execution"], two_cards["a"], stockist_a)
        for headers in (as_stockist, as_cook)
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(403, "FORBIDDEN_ROLE")] * 2


async def test_the_measurements_already_made_keep_their_author(client, as_admin, as_cook, two_cards, admin_a):
    """Case 19."""
    await measure(client, as_cook, two_cards["execution"], two_cards["rows"]["Arroz"])
    await assign_card(client, as_admin, two_cards["execution"], two_cards["a"], admin_a)

    row = await fresh(client, as_admin, two_cards, "Arroz")

    assert [part["created_by_name"] for part in row["measurements"]] == ["Cozinheiro A"]


async def test_a_recount_reopens_only_the_card_of_the_item(client, as_admin, all_sent):
    """Case 20."""
    await finalize(client, as_admin, all_sent)

    response = await recount(client, as_admin, all_sent, "Arroz")

    assert response.status_code == 200, response.text
    cards = await cards_of(client, as_admin, all_sent)
    assert cards["Secos"]["submitted_at"] is None and cards["Secos"]["submitted_by_name"] is None
    assert cards["Bebidas"]["submitted_at"] is not None
    detail = await client.get(execution_url(all_sent["execution"]), headers=as_admin)
    assert detail.json()["data"]["status"] == "in_progress"


async def test_a_recount_with_another_responsible_gives_only_that_card(
    client, as_admin, all_sent, stockist_a, db_session
):
    """Case 21."""
    before = len(await assigned_events(db_session, all_sent))
    await finalize(client, as_admin, all_sent)

    response = await recount(client, as_admin, all_sent, "Arroz", responsible_id=str(stockist_a[0].id))

    assert response.status_code == 200, response.text
    cards = await cards_of(client, as_admin, all_sent)
    assert cards["Secos"]["responsible"]["name"] == "Estoquista A"
    detail = (await client.get(execution_url(all_sent["execution"]), headers=as_admin)).json()["data"]
    assert detail["responsible"]["name"] == "Admin A"
    events = await assigned_events(db_session, all_sent)
    assert len(events) == before + 1
    assert events[-1].details["card"] == "Secos"


async def test_a_batch_recount_reassigns_and_reopens_each_card(client, as_admin, all_sent, admin_a, db_session):
    """Case 22."""
    before = len(await assigned_events(db_session, all_sent))
    await finalize(client, as_admin, all_sent)
    rice, juice = await fresh(client, as_admin, all_sent, "Arroz"), await fresh(client, as_admin, all_sent, "Suco")

    response = await client.post(
        execution_url(all_sent["execution"], "/recount"),
        json={
            "items": [{"item_id": rice["id"], "version": rice["version"]}, {"item_id": juice["id"], "version": juice["version"]}],
            "reason": "Conferir de novo",
            "responsible_id": str(admin_a[0].id),
        },
        headers=as_admin,
    )

    assert response.status_code == 200, response.text
    cards = await cards_of(client, as_admin, all_sent)
    assert {name: card["responsible"]["name"] for name, card in cards.items()} == {"Secos": "Admin A", "Bebidas": "Admin A"}
    assert [card["submitted_at"] for card in cards.values()] == [None, None]
    assert len(await assigned_events(db_session, all_sent)) == before + 2


async def test_a_cook_may_hold_a_recounted_card_but_not_an_execution_without_cards(
    client, as_admin, all_sent, cook_a, pantry, db_session  # noqa: F811
):
    """Case 23 (the count without cards is one of the history, Stock-Count 52)."""
    await finalize(client, as_admin, all_sent)
    with_card = await recount(client, as_admin, all_sent, "Suco", responsible_id=str(cook_a[0].id))
    execution, rows = await start_count_without_cards(client, as_admin, [pantry["soap"]], db_session)
    await measure(client, as_admin, execution, rows[0])
    await client.post(execution_url(execution, "/submit"), headers=as_admin)
    row = (await client.get(item_url(execution, rows[0]), headers=as_admin)).json()["data"]
    without_card = await client.post(
        f"{item_url(execution, row)}/recount",
        json={"version": row["version"], "reason": "Conferir de novo", "responsible_id": str(cook_a[0].id)},
        headers=as_admin,
    )

    assert with_card.status_code == 200, with_card.text
    assert (without_card.status_code, error(without_card)["code"]) == (422, "RECOUNT_RESPONSIBLE_INVALID")


async def test_assigning_the_execution_does_not_move_the_cards(client, as_admin, two_cards, stockist_a, admin_a):
    """Case 24."""
    response = await client.post(
        execution_url(two_cards["execution"], "/assign"), json={"responsible_id": str(stockist_a[0].id)}, headers=as_admin
    )

    assert response.status_code == 200, response.text
    cards = await cards_of(client, as_admin, two_cards)
    assert (cards["Secos"]["responsible"]["name"], cards["Bebidas"]["responsible"]["name"]) == (
        "Cozinheiro A",
        "Estoquista A",
    )
    assert response.json()["data"]["responsible"]["name"] == "Estoquista A"


async def test_the_whole_flow_from_the_cards_to_the_validation(client, as_admin, as_cook, as_stockist, two_cards):
    """Case 25."""
    await measure_and_send(client, as_cook, two_cards, "a", ["Arroz", "Feijão"])
    await measure_and_send(client, as_stockist, two_cards, "b", ["Suco"])
    final = await finalize(client, as_admin, two_cards)
    assert final.status_code == 200, final.text

    kept = [row["id"] for row in two_cards["rows"].values()]  # the stock was empty: every count is a surplus

    validated = await validate(client, as_admin, two_cards["execution"], kept_surpluses=kept)

    assert validated.status_code == 200, validated.text
    assert validated.json()["data"]["status"] == "completed"
