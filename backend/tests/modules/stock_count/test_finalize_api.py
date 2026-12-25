"""The finalization of the admin, the cut and the cancel (Stock-Count 51 §10, cases 01 to 11). The base is a
complete count with two cards: "Secos" (Arroz, Feijão) to the cook and "Bebidas" (Suco) to the stockist, both given
through the card assign route."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, start_count_without_cards
from tests.modules.stock_count.test_card_access_api import drinks, item_url, items_of, measure, pantry  # noqa: F401
from tests.modules.stock_count.test_card_submit_api import events_of, submit_url
from tests.modules.stock_count.test_cmv_complete_count_api import complete_count

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def execution_url(execution: dict, suffix: str = "") -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}{suffix}"


async def card_ids(client, headers, execution) -> dict[str, str]:
    detail = await client.get(execution_url(execution), headers=headers)
    return {card["name"]: card["id"] for card in detail.json()["data"]["groups"]}


async def assign_card(client, headers, execution, card_id: str, user):
    return await client.post(
        execution_url(execution, f"/cards/{card_id}/assign"), json={"responsible_id": str(user[0].id)}, headers=headers
    )


@pytest.fixture
async def two_cards(client, as_admin, drinks, cook_a, stockist_a):  # noqa: F811
    """Started complete count; Secos to the cook and Bebidas to the stockist, through the API."""
    execution = (await complete_count(client, as_admin)).json()["data"]
    ids = await card_ids(client, as_admin, execution)
    for name, user in (("Secos", cook_a), ("Bebidas", stockist_a)):
        assigned = await assign_card(client, as_admin, execution, ids[name], user)
        assert assigned.status_code == 200, assigned.text
    rows = {row["item"]["name"]: row for row in await items_of(client, as_admin, execution)}
    return {"execution": execution, "a": ids["Secos"], "b": ids["Bebidas"], "rows": rows}


async def send_card(client, headers, two, card: str):
    response = await client.post(submit_url(two["execution"], two[card]), headers=headers)
    assert response.status_code == 200, response.text


async def measure_and_send(client, headers, two, card: str, names: list[str]):
    for name in names:
        response = await measure(client, headers, two["execution"], two["rows"][name])
        assert response.status_code == 200, response.text
    await send_card(client, headers, two, card)


@pytest.fixture
async def all_sent(client, as_cook, as_stockist, two_cards):
    await measure_and_send(client, as_cook, two_cards, "a", ["Arroz", "Feijão"])
    await measure_and_send(client, as_stockist, two_cards, "b", ["Suco"])
    return two_cards


async def finalize(client, headers, two):
    return await client.post(execution_url(two["execution"], "/submit"), headers=headers)


async def row_of(db_session, execution: dict) -> StockCountExecution:
    return await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)


async def test_the_admin_finalizes_with_every_card_sent(client, as_admin, all_sent, db_session):
    """Case 01."""
    response = await finalize(client, as_admin, all_sent)

    data = response.json()["data"]
    assert response.status_code == 200, response.text
    assert data["status"] == "awaiting_validation"
    assert data["submitted_at"] is not None and data["submitted_at"] == data["cut_at"]


async def test_a_card_not_sent_refuses_the_finalization_and_writes_nothing(
    client, as_admin, as_cook, two_cards, db_session
):
    """Case 02."""
    await measure_and_send(client, as_cook, two_cards, "a", ["Arroz", "Feijão"])

    response = await finalize(client, as_admin, two_cards)

    assert (response.status_code, error(response)["code"]) == (409, "COUNT_NOT_ALL_CARDS_SENT")
    assert [d["message"] for d in error(response)["details"]] == ["Bebidas"]
    row = await row_of(db_session, two_cards["execution"])
    assert (row.status, row.submitted_at, row.cut_at) == ("in_progress", None, None)


async def test_only_the_admin_finalizes(client, as_stockist, as_cook, all_sent):
    """Case 03."""
    responses = [await finalize(client, headers, all_sent) for headers in (as_stockist, as_cook)]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(403, "FORBIDDEN_ROLE")] * 2


async def test_finalizing_again_writes_nothing(client, as_admin, all_sent, db_session):
    """Case 04."""
    first = await finalize(client, as_admin, all_sent)
    events_before = await events_of(db_session, all_sent["execution"], "submitted")

    again = await finalize(client, as_admin, all_sent)

    assert again.status_code == 200, again.text
    assert again.json()["data"]["cut_at"] == first.json()["data"]["cut_at"]
    assert len(await events_of(db_session, all_sent["execution"], "submitted")) == len(events_before) == 3


async def test_a_count_without_cards_is_finalized_by_the_admin(client, as_admin, pantry, db_session):  # noqa: F811
    """Case 05 (a count of the history, with no card: Stock-Count 52)."""
    execution, rows = await start_count_without_cards(client, as_admin, [pantry["rice"], pantry["beans"]], db_session)
    await measure(client, as_admin, execution, rows[0])

    pending = await client.post(execution_url(execution, "/submit"), headers=as_admin)
    await measure(client, as_admin, execution, rows[1])
    done = await client.post(execution_url(execution, "/submit"), headers=as_admin)

    assert (pending.status_code, error(pending)["code"]) == (422, "ITEMS_PENDING")
    assert (done.status_code, done.json()["data"]["status"]) == (200, "awaiting_validation")


async def test_sending_a_card_does_not_write_the_cut(client, as_cook, two_cards, db_session):
    """Case 06."""
    await measure_and_send(client, as_cook, two_cards, "a", ["Arroz", "Feijão"])

    row = await row_of(db_session, two_cards["execution"])

    assert (row.status, row.submitted_at, row.cut_at) == ("in_progress", None, None)


async def test_a_recount_after_the_finalization_keeps_the_first_cut(
    client, as_admin, as_cook, all_sent, db_session
):
    """Case 07."""
    first = (await finalize(client, as_admin, all_sent)).json()["data"]
    row = (await client.get(item_url(all_sent["execution"], all_sent["rows"]["Arroz"]), headers=as_admin)).json()["data"]
    recount = await client.post(
        f"{item_url(all_sent['execution'], row)}/recount",
        json={"version": row["version"], "reason": "Conferir de novo"},
        headers=as_admin,
    )
    assert recount.status_code == 200, recount.text
    again = await measure(client, as_cook, all_sent["execution"], recount.json()["data"], "6")
    assert again.status_code == 200, again.text
    await send_card(client, as_cook, all_sent, "a")

    second = await finalize(client, as_admin, all_sent)

    assert second.status_code == 200, second.text
    assert second.json()["data"]["cut_at"] == first["cut_at"]
    assert second.json()["data"]["submitted_at"] != first["submitted_at"]


async def test_the_finalization_event_counts_the_cards(client, as_admin, all_sent, db_session):
    """Case 08."""
    await finalize(client, as_admin, all_sent)

    events = await events_of(db_session, all_sent["execution"], "submitted")

    finalization = [event for event in events if "card" not in event.details]
    assert [event.details["cards"] for event in finalization] == [2]


async def test_the_finalization_waits_for_the_last_card(client, as_admin, as_stockist, as_cook, two_cards):
    """Case 09: the finalization and the submission of a card lock the same execution, so they end in one
    order only: before the last card is sent it answers 409, after it the count goes to validation."""
    await measure_and_send(client, as_cook, two_cards, "a", ["Arroz", "Feijão"])
    before = await finalize(client, as_admin, two_cards)
    await measure_and_send(client, as_stockist, two_cards, "b", ["Suco"])
    after = await finalize(client, as_admin, two_cards)

    assert (before.status_code, error(before)["code"]) == (409, "COUNT_NOT_ALL_CARDS_SENT")
    assert (after.status_code, after.json()["data"]["status"]) == (200, "awaiting_validation")


async def test_only_the_admin_cancels(client, as_admin, as_stockist, pantry, stockist_a):  # noqa: F811
    """Case 10."""
    mine, _ = await start_count(client, as_stockist, [pantry["rice"]])
    other, _ = await start_count(client, as_admin, [pantry["beans"]], responsible_id=str(stockist_a[0].id))
    body = {"reason": "Motivo do cancelamento"}

    by_stockist = [
        await client.post(execution_url(execution, "/cancel"), json=body, headers=as_stockist) for execution in (mine, other)
    ]
    by_admin = await client.post(execution_url(mine, "/cancel"), json=body, headers=as_admin)

    assert [(r.status_code, error(r)["code"]) for r in by_stockist] == [(403, "FORBIDDEN_ROLE")] * 2
    assert by_admin.status_code == 200, by_admin.text


async def test_another_company_finalizes_and_cancels_nothing(client, as_admin_b, all_sent):
    """Case 11."""
    responses = [
        await finalize(client, as_admin_b, all_sent),
        await client.post(
            execution_url(all_sent["execution"], "/cancel"), json={"reason": "Motivo do cancelamento"}, headers=as_admin_b
        ),
    ]

    assert [r.status_code for r in responses] == [404, 404]
