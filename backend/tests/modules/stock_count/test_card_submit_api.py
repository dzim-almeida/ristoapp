"""Submitting a card (Stock-Count 50 §10, cases 17 to 27). The count stays in progress: the cut is the
finalization of the admin (Stock-Count 51)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution, StockCountRound
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, unit
from tests.modules.stock_count.test_card_access_api import (  # noqa: F401
    cards,
    drinks,
    item_url,
    items_of,
    measure,
    pantry,
)

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def submit_url(execution: dict, card_id: str) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/cards/{card_id}/submit"


async def measure_card_a(client, headers, cards):
    for name in ("Arroz", "Feijão"):
        response = await measure(client, headers, cards["execution"], cards["rows"][name])
        assert response.status_code == 200, response.text


async def rounds_of(db_session, item: dict) -> list[str]:
    stmt = (
        select(StockCountRound.status)
        .where(StockCountRound.count_item_id == uuid.UUID(item["id"]))
        .execution_options(populate_existing=True)
    )
    return list(await db_session.scalars(stmt))


async def events_of(db_session, execution: dict, event_type: str) -> list[StockCountEvent]:
    stmt = select(StockCountEvent).where(
        StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == event_type
    )
    return list(await db_session.scalars(stmt))


async def test_the_cook_submits_his_card(client, as_cook, cards, db_session):
    """Case 17."""
    await measure_card_a(client, as_cook, cards)

    response = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    assert response.status_code == 200, response.text
    card = next(card for card in response.json()["data"]["cards"] if card["id"] == cards["a"])
    assert card["submitted_at"] is not None
    assert card["submitted_by_name"] == "Cozinheiro A"
    assert [await rounds_of(db_session, cards["rows"][name]) for name in ("Arroz", "Feijão", "Suco")] == [
        ["submitted"],
        ["submitted"],
        ["open"],
    ]


async def test_the_count_stays_in_progress_without_a_cut(client, as_cook, cards, db_session):
    """Case 18."""
    await measure_card_a(client, as_cook, cards)

    await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    execution = await db_session.get(
        StockCountExecution, uuid.UUID(cards["execution"]["id"]), populate_existing=True
    )
    assert (execution.status, execution.submitted_at, execution.cut_at) == ("in_progress", None, None)


async def test_a_pending_item_refuses_the_submission_and_writes_nothing(client, as_cook, cards, db_session):
    """Case 19."""
    measured = await measure(client, as_cook, cards["execution"], cards["rows"]["Arroz"])
    assert measured.status_code == 200

    response = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (422, "ITEMS_PENDING")
    assert [d["message"] for d in error(response)["details"]] == ["Feijão"]
    assert await rounds_of(db_session, cards["rows"]["Arroz"]) == ["open"]
    assert await events_of(db_session, cards["execution"], "submitted") == []


async def test_an_excluded_item_is_not_pending_and_a_card_of_excluded_items_closes_no_round(
    client, as_admin, card_of, admin_a, cards, db_session
):
    """Case 20: only the admin excludes, so he takes both cards (the second one has a single item)."""
    await card_of(cards["execution"], "Secos", admin_a)
    await card_of(cards["execution"], "Bebidas", admin_a)
    arroz = await measure(client, as_admin, cards["execution"], cards["rows"]["Arroz"])
    assert arroz.status_code == 200
    excluded = await client.post(
        f"{item_url(cards['execution'], cards['rows']['Feijão'])}/exclude",
        json={"version": cards["rows"]["Feijão"]["version"], "reason": "Fora do estoque hoje"},
        headers=as_admin,
    )
    assert excluded.status_code == 200, excluded.text

    by_admin = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_admin)

    assert by_admin.status_code == 200, by_admin.text
    assert await rounds_of(db_session, cards["rows"]["Arroz"]) == ["submitted"]

    gone = await client.post(
        f"{item_url(cards['execution'], cards['rows']['Suco'])}/exclude",
        json={"version": cards["rows"]["Suco"]["version"], "reason": "Fora do estoque hoje"},
        headers=as_admin,
    )
    assert gone.status_code == 200, gone.text
    by_admin_b = await client.post(submit_url(cards["execution"], cards["b"]), headers=as_admin)

    assert by_admin_b.status_code == 200, by_admin_b.text
    card = next(card for card in by_admin_b.json()["data"]["groups"] if card["id"] == cards["b"])
    assert card["submitted_by_name"] == "Admin A"
    assert await rounds_of(db_session, cards["rows"]["Suco"]) == ["open"]  # no counted item: nothing to close


async def test_submitting_again_is_idempotent(client, as_cook, cards, db_session):
    """Case 21."""
    await measure_card_a(client, as_cook, cards)
    first = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    again = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    assert again.status_code == 200, again.text
    stamp = lambda response: next(c for c in response.json()["data"]["cards"] if c["id"] == cards["a"])["submitted_at"]  # noqa: E731
    assert stamp(first) == stamp(again)
    assert len(await events_of(db_session, cards["execution"], "submitted")) == 1


async def test_another_stockist_does_not_submit_the_card_of_the_cook(client, as_stockist, cards):
    """Case 22."""
    response = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_stockist)

    assert (response.status_code, error(response)["code"]) == (403, "CARD_NOT_YOURS")


async def test_the_admin_submits_the_card_in_place_of_the_cook(client, as_cook, as_admin, cards):
    """Case 23."""
    await measure_card_a(client, as_cook, cards)

    response = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_admin)

    assert response.status_code == 200, response.text
    card = next(card for card in response.json()["data"]["groups"] if card["id"] == cards["a"])
    assert card["submitted_by_name"] == "Admin A"


async def test_after_the_submission_the_card_is_read_only(client, as_cook, cards):
    """Case 24."""
    await measure_card_a(client, as_cook, cards)
    await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)
    row = (await items_of(client, as_cook, cards["execution"]))[0]

    again = await measure(client, as_cook, cards["execution"], row, "7")
    detail = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}", headers=as_cook)

    assert (again.status_code, error(again)["code"]) == (409, "ITEM_NOT_EDITABLE")
    # True for a recount and for a reopened card (Stock-Count 71)
    assert error(again)["message"] == "Este item já foi enviado e não pode ser alterado agora."
    assert detail.json()["data"]["cards"][0]["submitted_by_name"] == "Cozinheiro A"


async def test_a_card_of_another_count_or_company_and_a_count_that_is_not_in_progress(
    client, as_admin, as_admin_b, make_item, company_b, admin_b, pantry, cards, db_session  # noqa: F811
):
    """Case 25."""
    other, _ = await start_count(client, as_admin, [pantry["soap"]])
    item_b = await make_item(name="Molho B", company=company_b, created_by=admin_b[0].id)
    execution_b, _ = await start_count(client, as_admin_b, [item_b])
    unknown = await client.post(submit_url(cards["execution"], str(uuid.uuid4())), headers=as_admin)
    of_another_count = await client.post(submit_url(other, cards["a"]), headers=as_admin)
    of_another_company = await client.post(submit_url(execution_b, cards["a"]), headers=as_admin_b)
    cancelled = await client.post(
        f"{EXECUTIONS_URL}/{cards['execution']['id']}/cancel", json={"reason": "Motivo do cancelamento"}, headers=as_admin
    )
    assert cancelled.status_code == 200, cancelled.text
    not_in_progress = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_admin)

    assert [(r.status_code, error(r)["code"]) for r in (unknown, of_another_count, of_another_company)] == [
        (404, "CARD_NOT_FOUND")
    ] * 3
    assert (not_in_progress.status_code, error(not_in_progress)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_a_movement_between_the_measuring_and_the_submission_marks_the_item(
    client, as_cook, as_admin, cards, pantry, add_movement  # noqa: F811
):
    """Case 26."""
    await measure_card_a(client, as_cook, cards)
    await add_movement(
        pantry["rice"], movement_type="stock_adjustment", reason="Contagem", quantity="500", input_unit="g"
    )

    await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    rows = {row["item"]["name"]: row for row in await items_of(client, as_admin, cards["execution"])}
    assert (rows["Arroz"]["moved_during_count"], rows["Feijão"]["moved_during_count"]) == (True, False)


async def test_the_trail_records_the_card_in_a_submitted_event(client, as_cook, as_admin, cards):
    """Case 27."""
    await measure_card_a(client, as_cook, cards)
    await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)

    response = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}/events", headers=as_admin)

    submitted = [event for event in response.json()["data"] if event["event_type"] == "submitted"]
    assert [event["details"]["card"] for event in submitted] == ["Secos"]
    assert submitted[0]["actor_name"] == "Cozinheiro A"
