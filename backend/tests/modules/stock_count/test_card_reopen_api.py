"""Reopening a submitted card (Stock-Count 71 §10, cases 1 to 12)."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountExecutionGroup, StockCountRound
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count
from tests.modules.stock_count.test_card_access_api import (  # noqa: F401
    cards,
    drinks,
    item_url,
    items_of,
    measure,
    pantry,
)
from tests.modules.stock_count.test_card_submit_api import events_of, measure_card_a, rounds_of, submit_url

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def reopen_url(execution: dict, card_id: str) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/cards/{card_id}/reopen"


async def card_row(db_session, card_id: str) -> StockCountExecutionGroup:
    return await db_session.get(StockCountExecutionGroup, uuid.UUID(card_id), populate_existing=True)


async def round_of(db_session, item: dict) -> StockCountRound:
    stmt = (
        select(StockCountRound)
        .where(StockCountRound.count_item_id == uuid.UUID(item["id"]), StockCountRound.status.in_(["open", "submitted"]))
        .execution_options(populate_existing=True)
    )
    return (await db_session.scalars(stmt)).one()


async def submit_card_a(client, headers, cards):
    await measure_card_a(client, headers, cards)
    response = await client.post(submit_url(cards["execution"], cards["a"]), headers=headers)
    assert response.status_code == 200, response.text


async def fresh(client, headers, cards, name: str) -> dict:
    return next(row for row in await items_of(client, headers, cards["execution"]) if row["item"]["name"] == name)


async def test_the_cook_reopens_his_card_and_keeps_what_he_typed(client, as_cook, cards, db_session):
    """Case 1."""
    await submit_card_a(client, as_cook, cards)
    before = await round_of(db_session, cards["rows"]["Arroz"])
    marker = (before.marked_at, before.marker_balance, before.marker_entry)

    response = await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_cook)

    assert response.status_code == 200, response.text
    card = next(card for card in response.json()["data"]["cards"] if card["id"] == cards["a"])
    assert (card["submitted_at"], card["submitted_by_name"]) == (None, None)
    after = await round_of(db_session, cards["rows"]["Arroz"])
    assert (after.status, after.submitted_at, after.ledger_marker_end, after.moved_during_count) == ("open", None, None, False)
    assert (after.marked_at, after.marker_balance, after.marker_entry) == marker
    row = await fresh(client, as_cook, cards, "Arroz")
    assert (row["status"], len(row["measurements"])) == ("counted", 1)
    again = await measure(client, as_cook, cards["execution"], row, "7")
    assert again.status_code == 200, again.text
    assert (await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)).status_code == 200


async def test_the_responsible_stockist_reopens_his_card(client, as_stockist, cards, db_session):
    """Case 2."""
    saved = await measure(client, as_stockist, cards["execution"], cards["rows"]["Suco"])
    assert saved.status_code == 200, saved.text
    await client.post(submit_url(cards["execution"], cards["b"]), headers=as_stockist)

    response = await client.post(reopen_url(cards["execution"], cards["b"]), headers=as_stockist)

    assert response.status_code == 200, response.text
    assert await rounds_of(db_session, cards["rows"]["Suco"]) == ["open"]


async def test_the_admin_reopens_the_card_of_another(client, as_cook, as_admin, cards, db_session):
    """Case 3."""
    await submit_card_a(client, as_cook, cards)

    response = await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_admin)

    assert response.status_code == 200, response.text
    assert (await card_row(db_session, cards["a"])).submitted_at is None


async def test_who_is_not_responsible_does_not_reopen(client, as_cook, as_stockist, cards, db_session):
    """Case 4."""
    await submit_card_a(client, as_cook, cards)

    response = await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_stockist)

    assert (response.status_code, error(response)["code"]) == (403, "CARD_NOT_YOURS")
    assert (await card_row(db_session, cards["a"])).submitted_at is not None


async def test_reopening_an_open_card_writes_nothing(client, as_cook, cards, db_session):
    """Case 5."""
    await submit_card_a(client, as_cook, cards)
    url = reopen_url(cards["execution"], cards["a"])
    await client.post(url, headers=as_cook)

    again = await client.post(url, headers=as_cook)
    never_sent = await client.post(reopen_url(cards["execution"], cards["b"]), headers=as_cook)

    assert again.status_code == 200, again.text
    assert (never_sent.status_code, error(never_sent)["code"]) == (403, "CARD_NOT_YOURS")
    assert len(await events_of(db_session, cards["execution"], "card_reopened")) == 1


async def test_a_card_of_another_count_or_company_is_not_found(
    client, as_admin, as_admin_b, make_item, company_b, admin_b, pantry, cards  # noqa: F811
):
    """Case 6."""
    other, _ = await start_count(client, as_admin, [pantry["soap"]])
    item_b = await make_item(name="Molho B", company=company_b, created_by=admin_b[0].id)
    execution_b, _ = await start_count(client, as_admin_b, [item_b])

    unknown = await client.post(reopen_url(cards["execution"], str(uuid.uuid4())), headers=as_admin)
    of_another_count = await client.post(reopen_url(other, cards["a"]), headers=as_admin)
    of_another_company = await client.post(reopen_url(execution_b, cards["a"]), headers=as_admin_b)
    count_of_another_company = await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_admin_b)

    assert [(r.status_code, error(r)["code"]) for r in (unknown, of_another_count, of_another_company)] == [
        (404, "CARD_NOT_FOUND")
    ] * 3
    assert (count_of_another_company.status_code, error(count_of_another_company)["code"]) == (404, "EXECUTION_NOT_FOUND")


async def test_a_finalized_or_cancelled_count_does_not_reopen(client, as_cook, as_stockist, as_admin, cards, db_session):
    """Case 7."""
    await submit_card_a(client, as_cook, cards)
    await measure(client, as_stockist, cards["execution"], cards["rows"]["Suco"])
    await client.post(submit_url(cards["execution"], cards["b"]), headers=as_stockist)
    finalized = await client.post(f"{EXECUTIONS_URL}/{cards['execution']['id']}/submit", headers=as_admin)
    assert finalized.status_code == 200, finalized.text
    url = reopen_url(cards["execution"], cards["a"])

    by_admin = await client.post(url, headers=as_admin)
    by_cook = await client.post(url, headers=as_cook)
    await client.post(
        f"{EXECUTIONS_URL}/{cards['execution']['id']}/cancel", json={"reason": "Motivo do cancelamento"}, headers=as_admin
    )
    cancelled = await client.post(url, headers=as_admin)
    hidden_from_cook = await client.post(url, headers=as_cook)

    assert (by_admin.status_code, error(by_admin)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert (by_cook.status_code, error(by_cook)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert (cancelled.status_code, error(cancelled)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert (hidden_from_cook.status_code, error(hidden_from_cook)["code"]) == (404, "EXECUTION_NOT_FOUND")
    assert (await card_row(db_session, cards["a"])).submitted_at is not None
    assert await rounds_of(db_session, cards["rows"]["Arroz"]) == ["submitted"]


async def test_after_a_recount_only_the_items_of_the_last_submission_reopen(
    client, as_cook, as_stockist, as_admin, cards, db_session
):
    """Case 8."""
    await submit_card_a(client, as_cook, cards)
    await measure(client, as_stockist, cards["execution"], cards["rows"]["Suco"])
    await client.post(submit_url(cards["execution"], cards["b"]), headers=as_stockist)
    await client.post(f"{EXECUTIONS_URL}/{cards['execution']['id']}/submit", headers=as_admin)
    arroz = await fresh(client, as_admin, cards, "Arroz")
    recount = await client.post(
        f"{item_url(cards['execution'], arroz)}/recount",
        json={"version": arroz["version"], "reason": "Conferir de novo"},
        headers=as_admin,
    )
    assert recount.status_code == 200, recount.text
    measured = await measure(client, as_cook, cards["execution"], await fresh(client, as_cook, cards, "Arroz"), "6")
    assert measured.status_code == 200, measured.text
    resent = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)
    assert resent.status_code == 200, resent.text

    response = await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_cook)

    assert response.status_code == 200, response.text
    assert (await round_of(db_session, cards["rows"]["Arroz"])).status == "open"
    assert (await round_of(db_session, cards["rows"]["Feijão"])).status == "submitted"
    assert (await card_row(db_session, cards["b"])).submitted_at is not None


async def test_an_item_excluded_after_the_submission_stays_closed(client, as_cook, as_admin, cards, db_session):
    """Case 9."""
    await submit_card_a(client, as_cook, cards)
    feijao = await fresh(client, as_admin, cards, "Feijão")
    excluded = await client.post(
        f"{item_url(cards['execution'], feijao)}/exclude",
        json={"version": feijao["version"], "reason": "Fora do estoque hoje"},
        headers=as_admin,
    )
    assert excluded.status_code == 200, excluded.text

    await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_cook)

    assert await rounds_of(db_session, cards["rows"]["Feijão"]) == ["submitted"]
    assert await rounds_of(db_session, cards["rows"]["Arroz"]) == ["open"]


async def test_resubmitting_after_the_stock_moved_marks_the_item(
    client, as_cook, as_admin, cards, pantry, add_movement, db_session  # noqa: F811
):
    """Case 10."""
    await submit_card_a(client, as_cook, cards)
    await add_movement(pantry["rice"], movement_type="stock_adjustment", reason="Contagem", quantity="500", input_unit="g")
    await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_cook)

    await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    rows = {row["item"]["name"]: row for row in await items_of(client, as_admin, cards["execution"])}
    assert (rows["Arroz"]["moved_during_count"], rows["Feijão"]["moved_during_count"]) == (True, False)


async def test_editing_a_moved_item_after_reopening_asks_to_measure_again(
    client, as_cook, cards, pantry, add_movement  # noqa: F811
):
    """Case 11."""
    await submit_card_a(client, as_cook, cards)
    await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_cook)
    await add_movement(pantry["rice"], movement_type="stock_adjustment", reason="Contagem", quantity="500", input_unit="g")

    response = await measure(client, as_cook, cards["execution"], await fresh(client, as_cook, cards, "Arroz"), "8")

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_MOVED_WHILE_MEASURING")


async def test_the_trail_says_who_reopened_which_card(client, as_cook, as_admin, cards):
    """Case 12."""
    await submit_card_a(client, as_cook, cards)
    await client.post(reopen_url(cards["execution"], cards["a"]), headers=as_admin)

    response = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}/events", headers=as_admin)

    reopened = [event for event in response.json()["data"] if event["event_type"] == "card_reopened"]
    assert [(event["actor_name"], event["details"]) for event in reopened] == [("Admin A", {"card": "Secos"})]
